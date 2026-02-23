"""Bit depth reduction node - lo-fi voice effects"""
from typing import List
import numpy as np

from .base import AudioNode, NodeParameter, ParameterType


class BitDepthReductionNode(AudioNode):
    """
    Bit Depth Reduction node - creates lo-fi, retro audio effects.
    
    Reduces the bit depth of the audio signal, creating quantization
    noise and a more "digital" sound. Useful for retro gaming aesthetics,
    lo-fi effects, or creative distortion.
    """
    
    node_type = "bit_depth_reduction"
    display_name = "Bit Depth Reduction"
    num_inputs = 1
    num_outputs = 1
    singleton = False
    
    @classmethod
    def get_parameter_definitions(cls) -> List[NodeParameter]:
        return [
            NodeParameter(
                name="bits",
                param_type=ParameterType.INT,
                default=8,
                min_value=1,
                max_value=16,
                unit="bits"
            ),
        ]
    
    def process(self, input_buffer: np.ndarray, sample_rate: int) -> np.ndarray:
        """
        Apply bit depth reduction to the audio buffer.
        
        Quantizes the signal to the specified number of bits,
        creating quantization noise and a more digital sound.
        """
        bits = self.get_parameter("bits")
        
        if bits >= 16:
            # No reduction needed for 16+ bits
            return input_buffer.copy()
        
        # Calculate quantization levels
        levels = 2 ** bits
        
        # Normalize to [-1, 1] range for quantization
        # Add small epsilon to avoid division by zero
        max_val = np.max(np.abs(input_buffer)) + 1e-8
        
        # Quantize
        normalized = input_buffer / max_val
        quantized = np.round(normalized * (levels / 2)) / (levels / 2)
        
        # Scale back to original range
        output = quantized * max_val
        
        return output