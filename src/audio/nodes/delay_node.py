"""Delay node - short time-delay with feedback and mix"""
from typing import List
import numpy as np

from .base import AudioNode, NodeParameter, ParameterType


class DelayNode(AudioNode):
    """
    Delay node - millisecond-scale delay with feedback and dry/wet mix.
    
    Uses a circular buffer for efficient memory usage.
    Parameters:
        time (ms): delay time in milliseconds
        feedback (0-1): amount of delayed signal fed back into input
        mix (0-1): dry/wet mix (0=dry, 1=wet)
    """
    
    node_type = "delay"
    display_name = "Delay"
    num_inputs = 1
    num_outputs = 1
    singleton = False
    
    def __init__(self):
        super().__init__()
        self._buffer = None
        self._write_pos = 0
        self._buffer_size = 0
        self._sample_rate = 0
    
    @classmethod
    def get_parameter_definitions(cls) -> List[NodeParameter]:
        return [
            NodeParameter(
                name="time_ms",
                param_type=ParameterType.FLOAT,
                default=250.0,
                min_value=1.0,
                max_value=2000.0,
                unit="ms"
            ),
            NodeParameter(
                name="feedback",
                param_type=ParameterType.FLOAT,
                default=0.5,
                min_value=0.0,
                max_value=0.99,
                unit=""
            ),
            NodeParameter(
                name="mix",
                param_type=ParameterType.FLOAT,
                default=0.5,
                min_value=0.0,
                max_value=1.0,
                unit=""
            ),
        ]
    
    def _initialize_buffer(self, sample_rate: int, time_ms: float) -> None:
        """Initialize or resize the circular buffer based on delay time."""
        buffer_size = int(np.ceil(sample_rate * time_ms / 1000.0))
        buffer_size = max(1, min(buffer_size, sample_rate * 10))  # Cap at 10 seconds
        
        # Reallocate buffer if size changed
        if self._buffer is None or buffer_size != self._buffer_size:
            self._buffer = np.zeros(buffer_size, dtype=np.float32)
            self._write_pos = 0
            self._buffer_size = buffer_size
            self._sample_rate = sample_rate
    
    def process(self, input_buffer: np.ndarray, sample_rate: int) -> np.ndarray:
        """
        Apply delay with feedback and mix.
        """
        time_ms = self.get_parameter("time_ms")
        feedback = self.get_parameter("feedback")
        mix = self.get_parameter("mix")
        
        # Initialize buffer if needed
        self._initialize_buffer(sample_rate, time_ms)
        
        output = np.empty_like(input_buffer, dtype=np.float32)
        delay_samples = int(np.ceil(sample_rate * time_ms / 1000.0))
        delay_samples = max(1, min(delay_samples, self._buffer_size - 1))
        
        # Process sample by sample for clean feedback
        for i, x in enumerate(input_buffer):
            # Read from buffer at delay distance
            read_pos = (self._write_pos - delay_samples) % self._buffer_size
            delayed = self._buffer[read_pos]
            
            # Compute delayed signal with feedback
            # feedback multiplies the delayed signal before feeding back
            input_with_feedback = float(x) + delayed * feedback
            
            # Write to buffer
            self._buffer[self._write_pos] = input_with_feedback
            self._write_pos = (self._write_pos + 1) % self._buffer_size
            
            # Mix dry and wet
            output[i] = (1.0 - mix) * float(x) + mix * delayed
        
        return output.astype(np.float32)
