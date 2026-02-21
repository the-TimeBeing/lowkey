"""Sample rate reduction node - creates lo-fi, aliasing effects"""
from typing import List
import numpy as np

from .base import AudioNode, NodeParameter, ParameterType


class SampleRateReductionNode(AudioNode):
    """
    Sample Rate Reduction node - creates lo-fi, aliasing effects.
    
    Reduces the effective sample rate of the audio signal by resampling
    to a lower rate and back. This creates aliasing artifacts and a
    characteristic "bitcrushed" or "downsampled" sound.
    """
    
    node_type = "sample_rate_reduction"
    display_name = "Sample Rate Reduction"
    num_inputs = 1
    num_outputs = 1
    singleton = False
    
    @classmethod
    def get_parameter_definitions(cls) -> List[NodeParameter]:
        return [
            NodeParameter(
                name="target_rate",
                param_type=ParameterType.FLOAT,
                default=8000.0,
                min_value=1000.0,
                max_value=44100.0,
                unit="Hz"
            ),
        ]
    
    def __init__(self):
        super().__init__()
        self._buffer: np.ndarray = np.array([], dtype=np.float32)
    
    def process(self, input_buffer: np.ndarray, sample_rate: int) -> np.ndarray:
        """
        Apply sample rate reduction to the audio buffer.
        
        Downsamples the signal to the target rate, then upsamples back
        to the original rate, creating aliasing artifacts.
        """
        target_rate = self.get_parameter("target_rate")
        
        if target_rate >= sample_rate:
            # No reduction needed
            return input_buffer.copy()
        
        # Calculate downsampling factor
        downsample_factor = int(sample_rate / target_rate)
        if downsample_factor < 2:
            downsample_factor = 2  # Minimum factor
        
        # Downsample by taking every Nth sample
        downsampled = input_buffer[::downsample_factor]
        
        # Upsample back to original length using simple interpolation
        # This creates the aliasing artifacts
        upsampled = np.repeat(downsampled, downsample_factor)
        
        # Trim or pad to match input length
        if len(upsampled) > len(input_buffer):
            output = upsampled[:len(input_buffer)]
        else:
            # Pad with zeros if needed
            output = np.pad(upsampled, (0, len(input_buffer) - len(upsampled)), 'constant')
        
        return output