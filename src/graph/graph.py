"""Audio processing graph - manages nodes and their connections"""
from dataclasses import dataclass
from typing import Dict, List, Optional, Set, Tuple, Any, Union
import json
import numpy as np

from src.audio.nodes.base import AudioNode
from src.audio.control.base import ControlNode


@dataclass
class Connection:
    """Represents a connection between two nodes"""
    source_node_id: str
    source_output: int  # Output port index (typically 0)
    target_node_id: str
    target_input: int   # Input port index, or -1 for parameter modulation
    target_parameter: Optional[str] = None  # Parameter name for modulation connections
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "source_node_id": self.source_node_id,
            "source_output": self.source_output,
            "target_node_id": self.target_node_id,
            "target_input": self.target_input,
            "target_parameter": self.target_parameter
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Connection':
        return cls(
            source_node_id=data["source_node_id"],
            source_output=data["source_output"],
            target_node_id=data["target_node_id"],
            target_input=data["target_input"],
            target_parameter=data.get("target_parameter")
        )


class AudioGraph:
    """
    Manages the audio processing graph.
    
    Handles node storage, connections, topological sorting,
    and audio processing order.
    """
    
    def __init__(self):
        self._nodes: Dict[str, Union[AudioNode, ControlNode]] = {}
        self._connections: List[Connection] = []
        self._processing_order: List[str] = []
        self._order_dirty: bool = True
        self._input_node_id: Optional[str] = None
        self._output_node_id: Optional[str] = None
        
        # Visualization data storage
        self._visualization_buffers: Dict[str, np.ndarray] = {}
        self._visualization_enabled = False
    
    def enable_visualization(self, buffer_size: int = 64):
        """Enable visualization data collection"""
        self._visualization_enabled = True
        # Initialize buffers for all audio nodes
        for node_id, node in self._nodes.items():
            if isinstance(node, AudioNode):
                self._visualization_buffers[node_id] = np.zeros(buffer_size, dtype=np.float32)
    
    def disable_visualization(self):
        """Disable visualization data collection"""
        self._visualization_enabled = False
        self._visualization_buffers.clear()
    
    def get_visualization_data(self, node_id: str) -> Optional[np.ndarray]:
        """Get visualization data for a node"""
        return self._visualization_buffers.get(node_id)
    
    def add_node(self, node: Union[AudioNode, ControlNode]) -> str:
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
        
        # Track input/output nodes (only for audio nodes)
        if hasattr(node, 'node_type') and node.node_type == "input":
            self._input_node_id = node.id
        elif hasattr(node, 'node_type') and node.node_type == "output":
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
    
    def get_node(self, node_id: str) -> Optional[Union[AudioNode, ControlNode]]:
        """Get a node by ID"""
        return self._nodes.get(node_id)
    
    def get_all_nodes(self) -> List[Union[AudioNode, ControlNode]]:
        """Get all nodes in the graph"""
        return list(self._nodes.values())
    
    def get_input_node(self) -> Optional[AudioNode]:
        """Get the input node if it exists"""
        return self._nodes.get(self._input_node_id) if self._input_node_id else None
    
    def get_output_node(self) -> Optional[AudioNode]:
        """Get the output node if it exists"""
        return self._nodes.get(self._output_node_id) if self._output_node_id else None
    
    def connect(self, source_id: str, target_id: str, 
                source_output: int = 0, target_input: int = 0,
                target_parameter: Optional[str] = None) -> bool:
        """
        Create a connection between two nodes.
        
        Args:
            source_id: Source node ID
            target_id: Target node ID
            source_output: Output port index on source
            target_input: Input port index on target, or -1 for parameter modulation
            target_parameter: Parameter name for modulation connections
            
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
        
        # For parameter connections, validate the parameter exists
        if target_parameter is not None:
            if not hasattr(target, 'get_parameter_definitions'):
                return False
            param_names = [p.name for p in target.get_parameter_definitions()]
            if target_parameter not in param_names:
                return False
        elif target_input >= target.num_inputs or target_input < 0:
            return False
        
        # Check if input/parameter is already connected
        for conn in self._connections:
            if conn.target_node_id == target_id:
                if target_parameter is not None:
                    if conn.target_parameter == target_parameter:
                        return False  # Parameter already modulated
                elif conn.target_input == target_input:
                    return False  # Input already has a connection
        
        # Check for cycles (skip for parameter connections as they don't create audio cycles)
        if target_parameter is None and self._would_create_cycle(source_id, target_id):
            return False
        
        connection = Connection(source_id, source_output, target_id, target_input, target_parameter)
        self._connections.append(connection)
        self._order_dirty = True
        return True
    
    def disconnect(self, source_id: str, target_id: str,
                   source_output: int = 0, target_input: int = 0,
                   target_parameter: Optional[str] = None) -> bool:
        """Remove a specific connection"""
        for i, conn in enumerate(self._connections):
            if (conn.source_node_id == source_id and 
                conn.target_node_id == target_id and
                conn.source_output == source_output and
                conn.target_input == target_input and
                conn.target_parameter == target_parameter):
                self._connections.pop(i)
                self._order_dirty = True
                return True
        return False
    
    def get_connections(self) -> List[Connection]:
        """Get all connections"""
        return self._connections.copy()
    
    def get_node_inputs(self, node_id: str) -> List[Tuple[str, int]]:
        """Get list of (source_node_id, output_port) feeding into this node (audio connections only)"""
        inputs = []
        for conn in self._connections:
            if conn.target_node_id == node_id and conn.target_parameter is None:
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
        control_values: Dict[str, float] = {}
        
        # First pass: process control nodes
        num_frames = len(input_buffer)
        for node_id in order:
            node = self._nodes[node_id]
            if isinstance(node, ControlNode):
                # Process control node
                control_value = node.process(sample_rate, num_frames)
                control_values[node_id] = control_value
        
        # Apply control modulations to audio node parameters
        for conn in self._connections:
            if conn.target_parameter is not None:
                # This is a parameter modulation connection
                source_node = self._nodes.get(conn.source_node_id)
                target_node = self._nodes.get(conn.target_node_id)
                
                if (isinstance(source_node, ControlNode) and 
                    isinstance(target_node, AudioNode) and 
                    conn.source_node_id in control_values):
                    
                    # Convert control value to modulation range (-1 to 1)
                    control_val = control_values[conn.source_node_id]
                    modulation_val = (control_val * 2.0) - 1.0  # Convert 0-1 to -1-1
                    target_node.set_modulation(conn.target_parameter, modulation_val)
        
        # Second pass: process audio nodes
        for node_id in order:
            node = self._nodes[node_id]
            if isinstance(node, AudioNode):
                # Gather inputs for this node
                if node.num_inputs == 0:
                    # Input node - use the raw input
                    node_input = input_buffer
                else:
                    # Check if this node needs separate inputs (for modulation)
                    needs_separate_inputs = (
                        node.node_type in ['multiply', 'add'] and 
                        node.num_inputs > 1
                    )
                    
                    inputs = self.get_node_inputs(node_id)
                    if inputs:
                        if needs_separate_inputs and len(inputs) == node.num_inputs:
                            # Pass separate input buffers for nodes that need them
                            input_buffers = []
                            for src_id, _ in inputs:
                                if src_id in node_outputs:
                                    input_buffers.append(node_outputs[src_id])
                                else:
                                    # Pad with zeros if input not ready
                                    input_buffers.append(np.zeros_like(input_buffer))
                            node_input = input_buffers
                        else:
                            # Mix all connected inputs (legacy behavior)
                            mixed = np.zeros_like(input_buffer)
                            for src_id, _ in inputs:
                                if src_id in node_outputs:
                                    mixed = mixed + node_outputs[src_id]
                            node_input = mixed
                    else:
                        # No inputs connected
                        if needs_separate_inputs:
                            node_input = [np.zeros_like(input_buffer)] * node.num_inputs
                        else:
                            node_input = np.zeros_like(input_buffer)
                
                # Process through the node
                output = node.process(node_input, sample_rate)
                node_outputs[node_id] = output
                
                # Collect visualization data if enabled
                if self._visualization_enabled and node_id in self._visualization_buffers:
                    buffer = self._visualization_buffers[node_id]
                    # Take a subsample of the output for visualization
                    if len(output) >= len(buffer):
                        # Downsample to fit buffer
                        step = len(output) // len(buffer)
                        subsampled = output[::step][:len(buffer)]
                        self._visualization_buffers[node_id] = subsampled
                    else:
                        # Pad if output is shorter than buffer
                        self._visualization_buffers[node_id][:len(output)] = output
                        self._visualization_buffers[node_id][len(output):] = 0.0
        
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
