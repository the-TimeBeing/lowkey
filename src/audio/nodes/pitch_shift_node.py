"""Pitch shift node - changes pitch without affecting tempo"""
from typing import List
import numpy as np

from .base import AudioNode, NodeParameter, ParameterType


class PitchShiftNode(AudioNode):
    """
    Pitch shift node - shifts pitch up or down by semitones.
    
    Uses a simple time-domain resampling approach for stable pitch shifting.
    This maintains audio quality and avoids artifacts.
    """
    
    node_type = "pitch_shift"
    display_name = "Pitch Shift"
    num_inputs = 1
    num_outputs = 1
    singleton = False
    
    def __init__(self):
        super().__init__()
        # Circular buffer for stable pitch shifting
        self._buffer_size = 8192
        self._buffer = np.zeros(self._buffer_size, dtype=np.float32)
        self._write_pos = 0
        self._read_pos = 0.0
        self._last_semitones = 0.0
    
    @classmethod
    def get_parameter_definitions(cls) -> List[NodeParameter]:
        return [
            NodeParameter(
                name="semitones",
                param_type=ParameterType.FLOAT,
                default=0.0,
                min_value=-24.0,
                max_value=24.0,
                unit="st"
            ),
            NodeParameter(
                name="mix",
                param_type=ParameterType.FLOAT,
                default=1.0,
                min_value=0.0,
                max_value=1.0,
                unit=""
            ),
        ]
    
    def process(self, input_buffer: np.ndarray, sample_rate: int) -> np.ndarray:
        """
        Apply pitch shifting to the audio buffer.
        
        Uses a granular approach: maintains a circular buffer, reads at a 
        shifted rate to change pitch, then stretches/compresses back to 
        original duration via simple interpolation.
        """
        semitones = self.get_parameter("semitones")
        mix = self.get_parameter("mix")
        
        # No shift needed
        if abs(semitones) < 0.01:
            return input_buffer.copy()
        
        # Calculate pitch ratio
        ratio = 2 ** (semitones / 12.0)
        
        # Write input to circular buffer
        num_samples = len(input_buffer)
        output = np.zeros(num_samples, dtype=np.float32)
        
        for i in range(num_samples):
            # Write incoming sample
            self._buffer[self._write_pos] = input_buffer[i]
            self._write_pos = (self._write_pos + 1) % self._buffer_size
            
            # Read at pitch-shifted rate
            read_idx_int = int(self._read_pos) % self._buffer_size
            read_idx_next = (read_idx_int + 1) % self._buffer_size
            frac = self._read_pos - int(self._read_pos)
            
            # Linear interpolation between samples
            sample = (1.0 - frac) * self._buffer[read_idx_int] + frac * self._buffer[read_idx_next]
            output[i] = sample
            
            # Advance read position at pitch-shifted rate
            self._read_pos += ratio
            
            # Keep read position within buffer, but ensure we don't overtake write
            if self._read_pos >= self._buffer_size:
                self._read_pos -= self._buffer_size
            
            # Prevent read from getting too close to write position
            distance = (self._write_pos - self._read_pos) % self._buffer_size
            if distance < 100:  # Minimum 100 samples of delay
                # Skip ahead gradually
                self._read_pos = (self._write_pos - 1000) % self._buffer_size
        
        # Apply dry/wet mix
        return ((1.0 - mix) * input_buffer + mix * output).astype(np.float32)
    
    def _pitch_shift_granular(self, input_buffer: np.ndarray, ratio: float, 
                               sample_rate: int) -> np.ndarray:
        """
        Simple granular pitch shifting.
        
        This uses overlapping grains with resampling to shift pitch.
        """
        num_samples = len(input_buffer)
        output = np.zeros(num_samples, dtype=np.float32)
        
        # Write input to circular buffer
        for i, sample in enumerate(input_buffer):
            self._buffer[self._write_pos] = sample
            self._write_pos = (self._write_pos + 1) % self._buffer_size
        
        # Calculate delay between write and read positions
        # Maintain a consistent delay for smoother operation
        target_delay = self._buffer_size // 4  # 25% buffer delay
        
        # Read from buffer at shifted rate
        for i in range(num_samples):
            # Check if read position is catching up to write position
            current_delay = (self._write_pos - self._read_pos) % self._buffer_size
            
            # Gently adjust read position if delay is wrong (no abrupt jumps)
            if current_delay < target_delay * 0.5:
                # Read too fast, slow down slightly
                ratio = ratio * 0.98
            elif current_delay > target_delay * 1.5:
                # Read too slow, speed up slightly
                ratio = ratio * 1.02
            
            # Calculate read position with pitch shift
            read_idx = int(self._read_pos) % self._buffer_size
            read_idx_next = (read_idx + 1) % self._buffer_size
            frac = self._read_pos - int(self._read_pos)
            
            # Linear interpolation
            sample = (1.0 - frac) * self._buffer[read_idx] + frac * self._buffer[read_idx_next]
            output[i] = sample
            
            # Advance read position at shifted rate
            self._read_pos += ratio
            
            # Keep read position within buffer
            if self._read_pos >= self._buffer_size:
                self._read_pos -= self._buffer_size
        
        return output
