"""Audio processing graph - manages nodes and their connections"""
from dataclasses import dataclass
from typing import Dict, List, Optional, Set, Tuple, Any
import json
import numpy as np

from src.audio.nodes.base import AudioNode


@dataclass
class Connection:
    """Represents a connection between two nodes"""
    source_node_id: str
    source_output: int  # Output port index (typically 0)
    target_node_id: str
    target_input: int   # Input port index
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "source_node_id": self.source_node_id,
            "source_output": self.source_output,
            "target_node_id": self.target_node_id,
            "target_input": self.target_input
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Connection':
        return cls(
            source_node_id=data["source_node_id"],
            source_output=data["source_output"],
            target_node_id=data["target_node_id"],
            target_input=data["target_input"]
        )


class AudioGraph:
    """
    Manages the audio processing graph.
    
    Handles node storage, connections, topological sorting,
    and audio processing order.
    """
    
    def __init__(self):
        self._nodes: Dict[str, AudioNode] = {}
        self._connections: List[Connection] = []
        self._processing_order: List[str] = []
        self._order_dirty: bool = True
        self._input_node_id: Optional[str] = None
        self._output_node_id: Optional[str] = None
    
    def add_node(self, node: AudioNode) -> str:
        """
        Add a node to the graph.
        
        Returns:
            The node's ID
            
        Raises:
            ValueError: If singleton node already exists
        """
        if node.singleton:
            # Check if we already have a node of this type
            for existing in self._nodes.values():
                if existing.node_type == node.node_type:
                    raise ValueError(f"Only one {node.display_name} allowed in the graph")
        
        self._nodes[node.id] = node
        self._order_dirty = True
        
        # Track input/output nodes
        if node.node_type == "input":
            self._input_node_id = node.id
        elif node.node_type == "output":
            self._output_node_id = node.id
        
        return node.id
    
    def remove_node(self, node_id: str) -> bool:
        """Remove a node and all its connections"""
        if node_id not in self._nodes:
            return False
        
        # Remove connections involving this node
        self._connections = [
            c for c in self._connections
            if c.source_node_id != node_id and c.target_node_id != node_id
        ]
        
        # Clear special node refs
        if node_id == self._input_node_id:
            self._input_node_id = None
        elif node_id == self._output_node_id:
            self._output_node_id = None
        
        del self._nodes[node_id]
        self._order_dirty = True
        return True
    
    def get_node(self, node_id: str) -> Optional[AudioNode]:
        """Get a node by ID"""
        return self._nodes.get(node_id)
    
    def get_all_nodes(self) -> List[AudioNode]:
        """Get all nodes in the graph"""
        return list(self._nodes.values())
    
    def get_input_node(self) -> Optional[AudioNode]:
        """Get the input node if it exists"""
        return self._nodes.get(self._input_node_id) if self._input_node_id else None
    
    def get_output_node(self) -> Optional[AudioNode]:
        """Get the output node if it exists"""
        return self._nodes.get(self._output_node_id) if self._output_node_id else None
    
    def connect(self, source_id: str, target_id: str, 
                source_output: int = 0, target_input: int = 0) -> bool:
        """
        Create a connection between two nodes.
        
        Args:
            source_id: Source node ID
            target_id: Target node ID
            source_output: Output port index on source
            target_input: Input port index on target
            
        Returns:
            True if connection was created
        """
        source = self._nodes.get(source_id)
        target = self._nodes.get(target_id)
        
        if not source or not target:
            return False
        
        # Validate port indices
        if source_output >= source.num_outputs or source_output < 0:
            return False
        if target_input >= target.num_inputs or target_input < 0:
            return False
        
        # Check if input is already connected
        for conn in self._connections:
            if conn.target_node_id == target_id and conn.target_input == target_input:
                return False  # Input already has a connection
        
        # Check for cycles
        if self._would_create_cycle(source_id, target_id):
            return False
        
        connection = Connection(source_id, source_output, target_id, target_input)
        self._connections.append(connection)
        self._order_dirty = True
        return True
    
    def disconnect(self, source_id: str, target_id: str,
                   source_output: int = 0, target_input: int = 0) -> bool:
        """Remove a specific connection"""
        for i, conn in enumerate(self._connections):
            if (conn.source_node_id == source_id and 
                conn.target_node_id == target_id and
                conn.source_output == source_output and
                conn.target_input == target_input):
                self._connections.pop(i)
                self._order_dirty = True
                return True
        return False
    
    def get_connections(self) -> List[Connection]:
        """Get all connections"""
        return self._connections.copy()
    
    def get_node_inputs(self, node_id: str) -> List[Tuple[str, int]]:
        """Get list of (source_node_id, output_port) feeding into this node"""
        inputs = []
        for conn in self._connections:
            if conn.target_node_id == node_id:
                inputs.append((conn.source_node_id, conn.source_output))
        return inputs
    
    def get_node_outputs(self, node_id: str) -> List[Tuple[str, int]]:
        """Get list of (target_node_id, input_port) this node feeds into"""
        outputs = []
        for conn in self._connections:
            if conn.source_node_id == node_id:
                outputs.append((conn.target_node_id, conn.target_input))
        return outputs
    
    def _would_create_cycle(self, source_id: str, target_id: str) -> bool:
        """Check if adding a connection would create a cycle"""
        if source_id == target_id:
            return True
        
        # DFS from target to see if we can reach source
        visited: Set[str] = set()
        stack = [target_id]
        
        while stack:
            current = stack.pop()
            if current == source_id:
                return True
            if current in visited:
                continue
            visited.add(current)
            
            # Add all nodes that current connects to
            for conn in self._connections:
                if conn.source_node_id == current:
                    stack.append(conn.target_node_id)
        
        return False
    
    def get_processing_order(self) -> List[str]:
        """
        Get topologically sorted node IDs for processing.
        
        Returns nodes in order such that each node's inputs
        are processed before the node itself.
        """
        if not self._order_dirty:
            return self._processing_order
        
        # Kahn's algorithm for topological sort
        in_degree: Dict[str, int] = {node_id: 0 for node_id in self._nodes}
        
        for conn in self._connections:
            in_degree[conn.target_node_id] += 1
        
        # Start with nodes that have no incoming edges
        queue = [node_id for node_id, degree in in_degree.items() if degree == 0]
        result = []
        
        while queue:
            node_id = queue.pop(0)
            result.append(node_id)
            
            # Reduce in-degree for connected nodes
            for conn in self._connections:
                if conn.source_node_id == node_id:
                    in_degree[conn.target_node_id] -= 1
                    if in_degree[conn.target_node_id] == 0:
                        queue.append(conn.target_node_id)
        
        self._processing_order = result
        self._order_dirty = False
        return result
    
    def process(self, input_buffer: np.ndarray, sample_rate: int) -> np.ndarray:
        """
        Process audio through the entire graph.
        
        Args:
            input_buffer: Input audio from the input node
            sample_rate: Sample rate in Hz
            
        Returns:
            Processed output buffer
        """
        order = self.get_processing_order()
        
        # Buffer storage for each node's output
        node_outputs: Dict[str, np.ndarray] = {}
        
        for node_id in order:
            node = self._nodes[node_id]
            
            # Gather inputs for this node
            if node.num_inputs == 0:
                # Input node - use the raw input
                node_input = input_buffer
            else:
                # Mix inputs (sum them if multiple, use zeros if none connected)
                inputs = self.get_node_inputs(node_id)
                if inputs:
                    # Sum all connected inputs
                    mixed = np.zeros_like(input_buffer)
                    for src_id, _ in inputs:
                        if src_id in node_outputs:
                            mixed = mixed + node_outputs[src_id]
                    node_input = mixed
                else:
                    node_input = np.zeros_like(input_buffer)
            
            # Process through the node
            output = node.process(node_input, sample_rate)
            node_outputs[node_id] = output
        
        # Return output node's result, or silence if no output node
        if self._output_node_id and self._output_node_id in node_outputs:
            return node_outputs[self._output_node_id]
        
        return np.zeros_like(input_buffer)
    
    def is_valid(self) -> Tuple[bool, str]:
        """
        Check if the graph is valid for processing.
        
        Returns:
            (is_valid, error_message)
        """
        if not self._input_node_id:
            return False, "No input node in graph"
        if not self._output_node_id:
            return False, "No output node in graph"
        
        # Check if there's a path from input to output
        visited: Set[str] = set()
        stack = [self._input_node_id]
        
        while stack:
            current = stack.pop()
            if current == self._output_node_id:
                return True, ""
            if current in visited:
                continue
            visited.add(current)
            
            for conn in self._connections:
                if conn.source_node_id == current:
                    stack.append(conn.target_node_id)
        
        return False, "No path from input to output"
    
    def clear(self) -> None:
        """Remove all nodes and connections"""
        self._nodes.clear()
        self._connections.clear()
        self._processing_order.clear()
        self._order_dirty = True
        self._input_node_id = None
        self._output_node_id = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize graph to dictionary"""
        return {
            "nodes": [node.to_dict() for node in self._nodes.values()],
            "connections": [conn.to_dict() for conn in self._connections]
        }
    
    def save(self, filepath: str) -> None:
        """Save graph to JSON file"""
        with open(filepath, 'w') as f:
            json.dump(self.to_dict(), f, indent=2)
    
    @classmethod
    def load(cls, filepath: str, node_registry: Dict[str, type]) -> 'AudioGraph':
        """
        Load graph from JSON file.
        
        Args:
            filepath: Path to JSON file
            node_registry: Dict mapping node_type to node class
        """
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        graph = cls()
        
        # Recreate nodes
        for node_data in data.get("nodes", []):
            node_type = node_data.get("type")
            if node_type in node_registry:
                node = node_registry[node_type].from_dict(node_data)
                graph._nodes[node.id] = node
                
                if node_type == "input":
                    graph._input_node_id = node.id
                elif node_type == "output":
                    graph._output_node_id = node.id
        
        # Recreate connections
        for conn_data in data.get("connections", []):
            conn = Connection.from_dict(conn_data)
            # Validate the connection still makes sense
            if conn.source_node_id in graph._nodes and conn.target_node_id in graph._nodes:
                graph._connections.append(conn)
        
        graph._order_dirty = True
        return graph
