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
        Sum input signals with optional normalization.
        
        For multi-input operation:
        - Sums all connected inputs
        - Applies normalization if enabled
        
        Falls back to single input passthrough if only one input.
        """
        normalize = self.get_parameter("normalize")
        
        # Handle separate inputs
        if isinstance(input_buffer, list):
            if len(input_buffer) == 0:
                return np.zeros_like(input_buffer[0]) if input_buffer else np.array([], dtype=np.float32)
            
            # Sum all inputs
            output = np.zeros_like(input_buffer[0])
            for buf in input_buffer:
                output += buf
        else:
            # Single buffer (legacy or single input)
            output = input_buffer.astype(np.float32)
        
        if normalize:
            # Prevent clipping on sum by normalizing
            max_val = np.max(np.abs(output))
            if max_val > 1.0:
                output = output / max_val
        
        return output
