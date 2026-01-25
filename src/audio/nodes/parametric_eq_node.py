"""Parametric EQ node - multi-band frequency shaping"""
from typing import List
import numpy as np
from scipy import signal as scipy_signal

from .base import AudioNode, NodeParameter, ParameterType


class ParametricEQNode(AudioNode):
    """
    Parametric EQ node - supports 2-4 independent bands.
    
    Each band has frequency (Hz), Q (resonance), and gain (dB).
    Uses biquad filters with persistent state across buffers for smooth operation.
    """
    
    node_type = "parametric_eq"
    display_name = "Parametric EQ"
    num_inputs = 1
    num_outputs = 1
    singleton = False
    
    def __init__(self):
        super().__init__()
        # Filter state for each band
        self._filter_states = [None, None, None, None]
        self._sos_coeffs = [None, None, None, None]
        self._last_params = [None, None, None, None]
    
    @classmethod
    def get_parameter_definitions(cls) -> List[NodeParameter]:
        params = [
            NodeParameter(
                name="num_bands",
                param_type=ParameterType.INT,
                default=2,
                min_value=2,
                max_value=4
            ),
        ]
        
        # Add parameters for up to 4 bands
        for band_idx in range(4):
            params.extend([
                NodeParameter(
                    name=f"band_{band_idx}_enabled",
                    param_type=ParameterType.BOOL,
                    default=(band_idx < 2)  # First 2 bands enabled by default
                ),
                NodeParameter(
                    name=f"band_{band_idx}_freq",
                    param_type=ParameterType.FLOAT,
                    default=1000.0 * (band_idx + 1),  # Staggered defaults
                    min_value=20.0,
                    max_value=20000.0,
                    unit="Hz"
                ),
                NodeParameter(
                    name=f"band_{band_idx}_q",
                    param_type=ParameterType.FLOAT,
                    default=1.0,
                    min_value=0.1,
                    max_value=10.0,
                    unit="Q"
                ),
                NodeParameter(
                    name=f"band_{band_idx}_gain",
                    param_type=ParameterType.FLOAT,
                    default=0.0,
                    min_value=-24.0,
                    max_value=24.0,
                    unit="dB"
                ),
            ])
        
        return params
    
    def _design_peaking_filter(self, freq: float, q: float, gain_db: float, sample_rate: int) -> np.ndarray:
        """
        Design a peaking EQ filter using biquad coefficients.
        Returns second-order sections (sos) format.
        """
        nyquist = sample_rate / 2.0
        freq = min(freq, nyquist * 0.99)
        
        w0 = 2 * np.pi * freq / sample_rate
        alpha = np.sin(w0) / (2 * q)
        A = 10 ** (gain_db / 40.0)  # sqrt of 10^(dB/20)
        
        # Peaking EQ coefficients
        b0 = 1 + alpha * A
        b1 = -2 * np.cos(w0)
        b2 = 1 - alpha * A
        a0 = 1 + alpha / A
        a1 = -2 * np.cos(w0)
        a2 = 1 - alpha / A
        
        # Normalize and return as sos
        sos = np.array([[b0/a0, b1/a0, b2/a0, 1.0, a1/a0, a2/a0]])
        return sos
    
    def _update_band_filter(self, band_idx: int, sample_rate: int) -> None:
        """Update filter coefficients if band parameters changed."""
        if not self.get_parameter(f"band_{band_idx}_enabled"):
            self._sos_coeffs[band_idx] = None
            self._filter_states[band_idx] = None
            return
        
        freq = self.get_parameter(f"band_{band_idx}_freq")
        q = self.get_parameter(f"band_{band_idx}_q")
        gain_db = self.get_parameter(f"band_{band_idx}_gain")
        
        current_params = (freq, q, gain_db, sample_rate)
        
        # Skip update if parameters haven't changed
        if self._last_params[band_idx] == current_params:
            return
        
        try:
            sos = self._design_peaking_filter(freq, q, gain_db, sample_rate)
            self._sos_coeffs[band_idx] = sos
            self._filter_states[band_idx] = scipy_signal.sosfilt_zi(sos)
            self._last_params[band_idx] = current_params
        except Exception:
            # Fallback: no filtering
            self._sos_coeffs[band_idx] = None
            self._filter_states[band_idx] = None
    
    def process(self, input_buffer: np.ndarray, sample_rate: int) -> np.ndarray:
        """
        Apply parametric EQ to the audio buffer.
        Processes each enabled band sequentially.
        """
        output = input_buffer.astype(np.float32)
        num_bands = int(self.get_parameter("num_bands"))
        
        # Process each band
        for band_idx in range(num_bands):
            if not self.get_parameter(f"band_{band_idx}_enabled"):
                continue
            
            self._update_band_filter(band_idx, sample_rate)
            
            sos = self._sos_coeffs[band_idx]
            if sos is None:
                continue
            
            # Initialize state if needed (use first sample for continuity)
            if self._filter_states[band_idx] is None:
                self._filter_states[band_idx] = scipy_signal.sosfilt_zi(sos) * output[0]
            
            try:
                # Apply filter with state continuity
                output, self._filter_states[band_idx] = scipy_signal.sosfilt(
                    sos,
                    output,
                    zi=self._filter_states[band_idx]
                )
                output = output.astype(np.float32)
            except Exception:
                # Fallback: stateless filtering
                output = scipy_signal.sosfilt(sos, output).astype(np.float32)
        
        return output
