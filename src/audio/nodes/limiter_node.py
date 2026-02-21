"""Standalone limiter node - peak limiting without compression"""
from typing import List
import numpy as np

from .base import AudioNode, NodeParameter, ParameterType


class LimiterNode(AudioNode):
    """
    Standalone Limiter node - prevents signal peaks from exceeding a threshold.
    
    Unlike a compressor, a limiter provides hard limiting with very fast
    attack times and high ratios, designed specifically to prevent clipping
    and maintain consistent levels.
    """
    
    node_type = "limiter"
    display_name = "Limiter"
    num_inputs = 1
    num_outputs = 1
    singleton = False
    
    @classmethod
    def get_parameter_definitions(cls) -> List[NodeParameter]:
        return [
            NodeParameter(
                name="ceiling",
                param_type=ParameterType.FLOAT,
                default=-0.1,
                min_value=-20.0,
                max_value=0.0,
                unit="dBFS"
            ),
            NodeParameter(
                name="release",
                param_type=ParameterType.FLOAT,
                default=100.0,
                min_value=1.0,
                max_value=1000.0,
                unit="ms"
            ),
        ]
    
    def __init__(self):
        super().__init__()
        self._envelope = 0.0
    
    def process(self, input_buffer: np.ndarray, sample_rate: int) -> np.ndarray:
        """
        Apply limiting to prevent peaks above the ceiling.
        
        Uses a simple envelope follower with fast attack and
        configurable release time.
        """
        ceiling_db = self.get_parameter("ceiling")
        release_ms = self.get_parameter("release")
        
        # Convert ceiling to linear
        ceiling_linear = 10 ** (ceiling_db / 20.0)
        
        # Calculate release coefficient
        release_samples = (release_ms / 1000.0) * sample_rate
        release_coeff = 1.0 - (1.0 / release_samples)
        
        output = input_buffer.copy()
        
        # Apply limiting sample by sample
        for i in range(len(output)):
            # Get current sample
            current = abs(output[i])
            
            # Update envelope (attack is instantaneous, release is gradual)
            if current > self._envelope:
                self._envelope = current  # Instant attack
            else:
                self._envelope = self._envelope * release_coeff + current * (1.0 - release_coeff)
            
            # Calculate gain reduction if envelope exceeds ceiling
            if self._envelope > ceiling_linear:
                gain_reduction = ceiling_linear / self._envelope
                output[i] *= gain_reduction
        
        return output