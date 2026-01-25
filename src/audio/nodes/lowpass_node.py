"""Low-pass filter node - frequency shaping"""
from typing import List
import numpy as np
from scipy import signal as scipy_signal

from .base import AudioNode, NodeParameter, ParameterType


class LowPassNode(AudioNode):
    """
    Low-pass filter node - removes high frequencies.
    
    Uses a biquad filter implementation for efficient real-time processing.
    """
    
    node_type = "lowpass"
    display_name = "Low-Pass Filter"
    num_inputs = 1
    num_outputs = 1
    singleton = False
    
    def __init__(self):
        super().__init__()
        # Filter state for continuous processing across buffers
        self._filter_state = None
        self._last_cutoff = None
        self._last_resonance = None
        self._last_sample_rate = None
        self._sos = None  # Second-order sections
    
    @classmethod
    def get_parameter_definitions(cls) -> List[NodeParameter]:
        return [
            NodeParameter(
                name="cutoff",
                param_type=ParameterType.FLOAT,
                default=2000.0,
                min_value=20.0,
                max_value=20000.0,
                unit="Hz"
            ),
            NodeParameter(
                name="resonance",
                param_type=ParameterType.FLOAT,
                default=0.707,  # Butterworth Q
                min_value=0.1,
                max_value=10.0,
                unit="Q"
            ),
        ]
    
    def _update_filter(self, cutoff: float, resonance: float, sample_rate: int) -> None:
        """Recalculate filter coefficients if parameters changed."""
        if (cutoff == self._last_cutoff and 
            resonance == self._last_resonance and 
            sample_rate == self._last_sample_rate):
            return
        
        # Ensure cutoff is below Nyquist
        nyquist = sample_rate / 2
        cutoff = min(cutoff, nyquist * 0.99)
        
        # Design 2nd order lowpass filter
        try:
            self._sos = scipy_signal.butter(
                2,  # 2nd order
                cutoff,
                btype='low',
                fs=sample_rate,
                output='sos'
            )
            
            # Adjust Q by modifying the filter (simplified approach)
            # Higher Q = more resonance near cutoff
            if resonance != 0.707:
                # Redesign with resonance adjustment
                # Using a resonant lowpass design
                w0 = 2 * np.pi * cutoff / sample_rate
                alpha = np.sin(w0) / (2 * resonance)
                
                b0 = (1 - np.cos(w0)) / 2
                b1 = 1 - np.cos(w0)
                b2 = (1 - np.cos(w0)) / 2
                a0 = 1 + alpha
                a1 = -2 * np.cos(w0)
                a2 = 1 - alpha
                
                # Normalize coefficients
                self._sos = np.array([[b0/a0, b1/a0, b2/a0, 1, a1/a0, a2/a0]])
            
            # Reset filter state
            self._filter_state = scipy_signal.sosfilt_zi(self._sos)
            
        except Exception:
            # Fallback to simple butterworth
            self._sos = scipy_signal.butter(2, cutoff, btype='low', fs=sample_rate, output='sos')
            self._filter_state = scipy_signal.sosfilt_zi(self._sos)
        
        self._last_cutoff = cutoff
        self._last_resonance = resonance
        self._last_sample_rate = sample_rate
    
    def process(self, input_buffer: np.ndarray, sample_rate: int) -> np.ndarray:
        """
        Apply low-pass filter to the audio buffer.
        """
        cutoff = self.get_parameter("cutoff")
        resonance = self.get_parameter("resonance")
        
        # Update filter if needed
        self._update_filter(cutoff, resonance, sample_rate)
        
        if self._sos is None:
            return input_buffer.copy()
        
        # Initialize state if needed
        if self._filter_state is None:
            self._filter_state = scipy_signal.sosfilt_zi(self._sos)
        
        # Apply filter with state for continuity
        try:
            # For first sample, initialize state smoothly without the multiplication
            # which can cause discontinuities
            if np.all(self._filter_state == 0):
                # First run: initialize with first sample to avoid DC offset jump
                self._filter_state = scipy_signal.sosfilt_zi(self._sos) * input_buffer[0]
            
            output, self._filter_state = scipy_signal.sosfilt(
                self._sos, 
                input_buffer, 
                zi=self._filter_state
            )
            return output.astype(np.float32)
        except Exception:
            # Fallback: stateless filtering
            return scipy_signal.sosfilt(self._sos, input_buffer).astype(np.float32)
