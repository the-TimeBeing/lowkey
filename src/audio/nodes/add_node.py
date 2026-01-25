"""Add (Mix) node - combines multiple audio inputs"""
from typing import List
import numpy as np

from .base import AudioNode, NodeParameter, ParameterType


class AddNode(AudioNode):
    """
    Add (Mix) node - sums multiple audio signals.
    
    In a graph context, this node receives audio from 2 inputs
    and outputs their sum with optional normalization.
    """
    
    node_type = "add"
    display_name = "Mix / Add"
    num_inputs = 2  # Two audio inputs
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
        Sum the input. 
        
        Note: In a multi-input graph context, the graph engine will handle
        routing multiple audio sources to this node's inputs.
        This process method receives the already-mixed signal from the graph.
        For proper 2-input mixing, the graph should call this with the sum of both inputs.
        
        For now, this acts as a pass-through with normalization applied.
        """
        normalize = self.get_parameter("normalize")
        
        output = input_buffer.astype(np.float32)
        
        if normalize:
            # Prevent clipping on sum by normalizing
            max_val = np.max(np.abs(output))
            if max_val > 1.0:
                output = output / max_val
        
        return output
