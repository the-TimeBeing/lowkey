"""Gain node - volume control"""
from typing import List
import numpy as np

from .base import AudioNode, NodeParameter, ParameterType


class GainNode(AudioNode):
    """
    Gain node - basic volume control with mute.
    
    This node adjusts the amplitude of the audio signal.
    Gain is specified in decibels (dB).
    """
    
    node_type = "gain"
    display_name = "Gain"
    num_inputs = 1
    num_outputs = 1
    singleton = False
    
    @classmethod
    def get_parameter_definitions(cls) -> List[NodeParameter]:
        return [
            NodeParameter(
                name="gain_db",
                param_type=ParameterType.FLOAT,
                default=0.0,
                min_value=-60.0,
                max_value=24.0,
                unit="dB"
            ),
            NodeParameter(
                name="mute",
                param_type=ParameterType.BOOL,
                default=False
            ),
        ]
    
    def process(self, input_buffer: np.ndarray, sample_rate: int) -> np.ndarray:
        """
        Apply gain to the audio buffer.
        
        Converts dB to linear gain and multiplies the signal.
        """
        if self.get_parameter("mute"):
            return np.zeros_like(input_buffer)
        
        gain_db = self.get_parameter("gain_db")
        
        # Convert dB to linear gain: gain = 10^(dB/20)
        linear_gain = 10 ** (gain_db / 20.0)
        
        return (input_buffer * linear_gain).astype(np.float32)
