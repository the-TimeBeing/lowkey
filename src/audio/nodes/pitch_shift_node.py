"""Pitch shift node - changes pitch without affecting tempo"""
from typing import List
import numpy as np

from .base import AudioNode, NodeParameter, ParameterType


class PitchShiftNode(AudioNode):
    """
    Pitch shift node - shifts pitch up or down by semitones.
    
    Uses a simple granular synthesis approach for real-time pitch shifting.
    This is not studio quality but is clearly audible and fun for voice.
    """
    
    node_type = "pitch_shift"
    display_name = "Pitch Shift"
    num_inputs = 1
    num_outputs = 1
    singleton = False
    
    def __init__(self):
        super().__init__()
        # Circular buffer for granular synthesis
        self._buffer_size = 4096
        self._buffer = np.zeros(self._buffer_size, dtype=np.float32)
        self._write_pos = 0
        self._read_pos = 0.0
        self._grain_size = 1024
        self._overlap = 4
        self._window = np.hanning(self._grain_size)
    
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
        
        Uses a simple delay-line based pitch shifter with crossfading.
        """
        semitones = self.get_parameter("semitones")
        mix = self.get_parameter("mix")
        
        # No shift needed
        if abs(semitones) < 0.01:
            return input_buffer.copy()
        
        # Calculate pitch ratio
        # semitones to ratio: 2^(semitones/12)
        ratio = 2 ** (semitones / 12.0)
        
        # Simple resampling-based pitch shift with crossfade
        output = self._pitch_shift_granular(input_buffer, ratio, sample_rate)
        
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
        
        # Read from buffer at shifted rate
        for i in range(num_samples):
            # Calculate read position with pitch shift
            read_idx = int(self._read_pos) % self._buffer_size
            read_idx_next = (read_idx + 1) % self._buffer_size
            frac = self._read_pos - int(self._read_pos)
            
            # Linear interpolation
            sample = (1.0 - frac) * self._buffer[read_idx] + frac * self._buffer[read_idx_next]
            output[i] = sample
            
            # Advance read position at shifted rate
            self._read_pos += ratio
            
            # Keep read position from getting too far from write position
            # This prevents the delay from growing indefinitely
            delay = self._write_pos - self._read_pos
            if delay < 0:
                delay += self._buffer_size
            
            max_delay = self._buffer_size // 2
            if delay > max_delay:
                # Reset read position closer to write position with crossfade
                self._read_pos = self._write_pos - max_delay // 2
                if self._read_pos < 0:
                    self._read_pos += self._buffer_size
        
        return output
