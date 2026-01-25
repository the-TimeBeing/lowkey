"""Add (Mix) node - combines multiple audio inputs"""
from typing import List
import numpy as np

from .base import AudioNode, NodeParameter, ParameterType


class AddNode(AudioNode):
    """
    Add (Mix) node - sums audio inputs.
    
    In a graph context, this node can be routed multiple audio inputs
    and outputs their sum.
    """
    
    node_type = "add"
    display_name = "Mix / Add"
    num_inputs = 2  # Should support flexible inputs in graph
    num_outputs = 1
    singleton = False
    
    @classmethod
    def get_parameter_definitions(cls) -> List[NodeParameter]:
        return [
            NodeParameter(
                name="normalize",
                param_type=ParameterType.BOOL,
                default=True,
                unit=""
            ),
        ]
    
    def process(self, input_buffer: np.ndarray, sample_rate: int) -> np.ndarray:
        """
        Sum the input. In a simple single-channel case, just pass through.
        In a multi-input graph context, the graph engine will sum inputs before calling.
        """
        normalize = self.get_parameter("normalize")
        
        # Simple pass-through for now; graph engine handles multi-input mixing
        output = input_buffer.astype(np.float32)
        
        if normalize:
            # Prevent clipping on sum
            max_val = np.max(np.abs(output))
            if max_val > 1.0:
                output = output / max_val
        
        return output
