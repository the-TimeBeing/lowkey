"""Spectral tilt node - shapes frequency response with tilt filter"""
from typing import List
import numpy as np
from scipy import signal

from .base import AudioNode, NodeParameter, ParameterType


class SpectralTiltNode(AudioNode):
    """
    Spectral Tilt node - applies frequency response tilting.
    
    Creates a shelving filter that boosts or cuts frequencies above
    a center point, creating a "tilt" in the frequency response.
    Useful for creating warmer or brighter timbres.
    """
    
    node_type = "spectral_tilt"
    display_name = "Spectral Tilt"
    num_inputs = 1
    num_outputs = 1
    singleton = False
    
    @classmethod
    def get_parameter_definitions(cls) -> List[NodeParameter]:
        return [
            NodeParameter(
                name="tilt_amount",
                param_type=ParameterType.FLOAT,
                default=0.0,
                min_value=-24.0,
                max_value=24.0,
                unit="dB"
            ),
            NodeParameter(
                name="center_freq",
                param_type=ParameterType.FLOAT,
                default=1000.0,
                min_value=100.0,
                max_value=8000.0,
                unit="Hz"
            ),
        ]
    
    def __init__(self):
        super().__init__()
        self._filter_state = None
        self._last_tilt = None
        self._last_freq = None
        self._last_sample_rate = None
    
    def process(self, input_buffer: np.ndarray, sample_rate: int) -> np.ndarray:
        """
        Apply spectral tilt filtering to the audio buffer.
        
        Uses a first-order shelving filter to tilt the frequency response.
        """
        tilt_amount = self.get_parameter("tilt_amount")
        center_freq = self.get_parameter("center_freq")
        
        # If tilt is 0, pass through unchanged
        if abs(tilt_amount) < 0.1:
            return input_buffer.copy()
        
        # Check if filter needs to be updated
        if (self._last_tilt != tilt_amount or 
            self._last_freq != center_freq or 
            self._last_sample_rate != sample_rate):
            
            # Design first-order shelving filter
            # Convert dB to linear gain
            gain_linear = 10 ** (tilt_amount / 20.0)
            
            # Design filter coefficients
            # For a first-order shelving filter
            wc = 2 * np.pi * center_freq / sample_rate
            
            if tilt_amount > 0:
                # Boost high frequencies
                a0 = 1 + gain_linear
                a1 = (1 - gain_linear) / (1 + gain_linear)
                b0 = (1 + gain_linear) / 2
                b1 = (1 - gain_linear) / 2
            else:
                # Cut high frequencies  
                a0 = 1 + 1/gain_linear
                a1 = (1 - 1/gain_linear) / (1 + 1/gain_linear)
                b0 = (1 + 1/gain_linear) / 2
                b1 = (1 - 1/gain_linear) / 2
            
            # Normalize coefficients
            b = np.array([b0, b1]) / a0
            a = np.array([1.0, a1]) / a0
            
            # Store filter coefficients
            self._b = b
            self._a = a
            self._filter_state = None  # Reset filter state
            
            # Update cached parameters
            self._last_tilt = tilt_amount
            self._last_freq = center_freq
            self._last_sample_rate = sample_rate
        
        # Apply filter
        output, self._filter_state = signal.lfilter(self._b, self._a, input_buffer, zi=self._filter_state)
        
        return output