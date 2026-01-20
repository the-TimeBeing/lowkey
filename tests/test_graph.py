"""Unit tests for audio graph"""
import pytest
import numpy as np
import tempfile
import os

from src.graph.graph import AudioGraph, Connection
from src.audio.nodes import (
    InputNode, OutputNode, GainNode, 
    DistortionNode, LowPassNode, PitchShiftNode
)


# Node registry for testing
NODE_REGISTRY = {
    "input": InputNode,
    "output": OutputNode,
    "gain": GainNode,
    "distortion": DistortionNode,
    "lowpass": LowPassNode,
    "pitch_shift": PitchShiftNode,
}


class TestAudioGraph:
    """Tests for AudioGraph"""
    
    def test_add_node(self):
        graph = AudioGraph()
        node = GainNode()
        
        node_id = graph.add_node(node)
        
        assert node_id == node.id
        assert graph.get_node(node_id) is node
    
    def test_add_singleton_twice_raises(self):
        graph = AudioGraph()
        
        graph.add_node(InputNode())
        
        with pytest.raises(ValueError):
            graph.add_node(InputNode())
    
    def test_remove_node(self):
        graph = AudioGraph()
        node = GainNode()
        node_id = graph.add_node(node)
        
        result = graph.remove_node(node_id)
        
        assert result is True
        assert graph.get_node(node_id) is None
    
    def test_remove_nonexistent_node(self):
        graph = AudioGraph()
        
        result = graph.remove_node("nonexistent-id")
        
        assert result is False
    
    def test_get_all_nodes(self):
        graph = AudioGraph()
        node1 = GainNode()
        node2 = GainNode()
        
        graph.add_node(node1)
        graph.add_node(node2)
        
        nodes = graph.get_all_nodes()
        
        assert len(nodes) == 2
        assert node1 in nodes
        assert node2 in nodes


class TestGraphConnections:
    """Tests for graph connections"""
    
    def test_connect_nodes(self):
        graph = AudioGraph()
        node1 = GainNode()
        node2 = GainNode()
        
        graph.add_node(node1)
        graph.add_node(node2)
        
        result = graph.connect(node1.id, node2.id)
        
        assert result is True
        connections = graph.get_connections()
        assert len(connections) == 1
        assert connections[0].source_node_id == node1.id
        assert connections[0].target_node_id == node2.id
    
    def test_connect_invalid_nodes(self):
        graph = AudioGraph()
        node1 = GainNode()
        graph.add_node(node1)
        
        result = graph.connect(node1.id, "nonexistent")
        
        assert result is False
    
    def test_connect_same_input_twice_fails(self):
        graph = AudioGraph()
        node1 = GainNode()
        node2 = GainNode()
        node3 = GainNode()
        
        graph.add_node(node1)
        graph.add_node(node2)
        graph.add_node(node3)
        
        graph.connect(node1.id, node3.id)
        result = graph.connect(node2.id, node3.id)  # Same input port
        
        assert result is False
    
    def test_disconnect_nodes(self):
        graph = AudioGraph()
        node1 = GainNode()
        node2 = GainNode()
        
        graph.add_node(node1)
        graph.add_node(node2)
        graph.connect(node1.id, node2.id)
        
        result = graph.disconnect(node1.id, node2.id)
        
        assert result is True
        assert len(graph.get_connections()) == 0
    
    def test_cycle_detection(self):
        graph = AudioGraph()
        node1 = GainNode()
        node2 = GainNode()
        node3 = GainNode()
        
        graph.add_node(node1)
        graph.add_node(node2)
        graph.add_node(node3)
        
        graph.connect(node1.id, node2.id)
        graph.connect(node2.id, node3.id)
        
        # This would create a cycle: node3 -> node1 -> node2 -> node3
        result = graph.connect(node3.id, node1.id)
        
        assert result is False
    
    def test_self_connection_prevented(self):
        graph = AudioGraph()
        node = GainNode()
        graph.add_node(node)
        
        result = graph.connect(node.id, node.id)
        
        assert result is False
    
    def test_remove_node_removes_connections(self):
        graph = AudioGraph()
        node1 = GainNode()
        node2 = GainNode()
        node3 = GainNode()
        
        graph.add_node(node1)
        graph.add_node(node2)
        graph.add_node(node3)
        
        graph.connect(node1.id, node2.id)
        graph.connect(node2.id, node3.id)
        
        graph.remove_node(node2.id)
        
        assert len(graph.get_connections()) == 0


class TestGraphProcessing:
    """Tests for audio processing through the graph"""
    
    def test_processing_order(self):
        graph = AudioGraph()
        input_node = InputNode()
        gain_node = GainNode()
        output_node = OutputNode()
        
        graph.add_node(input_node)
        graph.add_node(gain_node)
        graph.add_node(output_node)
        
        graph.connect(input_node.id, gain_node.id)
        graph.connect(gain_node.id, output_node.id)
        
        order = graph.get_processing_order()
        
        # Input should come before gain, gain before output
        assert order.index(input_node.id) < order.index(gain_node.id)
        assert order.index(gain_node.id) < order.index(output_node.id)
    
    def test_simple_processing_chain(self):
        graph = AudioGraph()
        
        input_node = InputNode()
        input_node.set_parameter("source", "microphone")
        
        gain_node = GainNode()
        gain_node.set_parameter("gain_db", 0.0)  # Unity gain
        
        output_node = OutputNode()
        output_node.set_parameter("master_volume", 1.0)
        
        graph.add_node(input_node)
        graph.add_node(gain_node)
        graph.add_node(output_node)
        
        graph.connect(input_node.id, gain_node.id)
        graph.connect(gain_node.id, output_node.id)
        
        input_buffer = np.array([0.5, -0.5, 0.3, -0.3], dtype=np.float32)
        output = graph.process(input_buffer, 44100)
        
        np.testing.assert_array_almost_equal(output, input_buffer)
    
    def test_processing_with_gain(self):
        graph = AudioGraph()
        
        input_node = InputNode()
        input_node.set_parameter("source", "microphone")
        
        gain_node = GainNode()
        gain_node.set_parameter("gain_db", 6.0)  # ~2x gain
        
        output_node = OutputNode()
        output_node.set_parameter("master_volume", 1.0)
        
        graph.add_node(input_node)
        graph.add_node(gain_node)
        graph.add_node(output_node)
        
        graph.connect(input_node.id, gain_node.id)
        graph.connect(gain_node.id, output_node.id)
        
        input_buffer = np.array([0.25, -0.25], dtype=np.float32)
        output = graph.process(input_buffer, 44100)
        
        # Should be roughly doubled
        expected_gain = 10 ** (6.0 / 20.0)
        expected = np.clip(input_buffer * expected_gain, -1, 1)
        np.testing.assert_array_almost_equal(output, expected)


class TestGraphValidation:
    """Tests for graph validation"""
    
    def test_valid_graph(self):
        graph = AudioGraph()
        
        input_node = InputNode()
        output_node = OutputNode()
        
        graph.add_node(input_node)
        graph.add_node(output_node)
        graph.connect(input_node.id, output_node.id)
        
        is_valid, error = graph.is_valid()
        
        assert is_valid is True
        assert error == ""
    
    def test_no_input_node(self):
        graph = AudioGraph()
        graph.add_node(OutputNode())
        
        is_valid, error = graph.is_valid()
        
        assert is_valid is False
        assert "input" in error.lower()
    
    def test_no_output_node(self):
        graph = AudioGraph()
        graph.add_node(InputNode())
        
        is_valid, error = graph.is_valid()
        
        assert is_valid is False
        assert "output" in error.lower()
    
    def test_disconnected_graph(self):
        graph = AudioGraph()
        graph.add_node(InputNode())
        graph.add_node(OutputNode())
        # Not connected
        
        is_valid, error = graph.is_valid()
        
        assert is_valid is False
        assert "path" in error.lower()


class TestGraphSerialization:
    """Tests for graph save/load"""
    
    def test_graph_to_dict(self):
        graph = AudioGraph()
        
        input_node = InputNode()
        gain_node = GainNode()
        gain_node.set_parameter("gain_db", -6.0)
        
        graph.add_node(input_node)
        graph.add_node(gain_node)
        graph.connect(input_node.id, gain_node.id)
        
        data = graph.to_dict()
        
        assert "nodes" in data
        assert "connections" in data
        assert len(data["nodes"]) == 2
        assert len(data["connections"]) == 1
    
    def test_graph_save_and_load(self):
        # Create original graph
        graph = AudioGraph()
        
        input_node = InputNode()
        gain_node = GainNode()
        gain_node.set_parameter("gain_db", -12.0)
        output_node = OutputNode()
        
        graph.add_node(input_node)
        graph.add_node(gain_node)
        graph.add_node(output_node)
        graph.connect(input_node.id, gain_node.id)
        graph.connect(gain_node.id, output_node.id)
        
        # Save to temp file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            filepath = f.name
        
        try:
            graph.save(filepath)
            
            # Load into new graph
            loaded_graph = AudioGraph.load(filepath, NODE_REGISTRY)
            
            # Verify nodes
            assert len(loaded_graph.get_all_nodes()) == 3
            
            # Verify gain parameter was preserved
            for node in loaded_graph.get_all_nodes():
                if node.node_type == "gain":
                    assert node.get_parameter("gain_db") == -12.0
            
            # Verify connections
            assert len(loaded_graph.get_connections()) == 2
            
            # Verify it's valid
            is_valid, _ = loaded_graph.is_valid()
            assert is_valid is True
            
        finally:
            os.unlink(filepath)
    
    def test_clear_graph(self):
        graph = AudioGraph()
        graph.add_node(InputNode())
        graph.add_node(GainNode())
        
        graph.clear()
        
        assert len(graph.get_all_nodes()) == 0
        assert len(graph.get_connections()) == 0


class TestConnection:
    """Tests for Connection class"""
    
    def test_connection_to_dict(self):
        conn = Connection("src-123", 0, "dst-456", 0)
        
        data = conn.to_dict()
        
        assert data["source_node_id"] == "src-123"
        assert data["target_node_id"] == "dst-456"
    
    def test_connection_from_dict(self):
        data = {
            "source_node_id": "src-abc",
            "source_output": 0,
            "target_node_id": "dst-xyz",
            "target_input": 0
        }
        
        conn = Connection.from_dict(data)
        
        assert conn.source_node_id == "src-abc"
        assert conn.target_node_id == "dst-xyz"
