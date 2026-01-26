"""Envelope Follower Node - Tracks audio amplitude and outputs control signal."""

from typing import List
import numpy as np
from src.audio.nodes.base import NodeParameter, ParameterType
from src.audio.control.base import ControlNode


class EnvelopeFollowerNode(ControlNode):
    """
    Tracks the amplitude envelope of an audio input signal.
    
    Outputs a control-rate signal representing the envelope level.
    Useful for modulating parameters based on audio amplitude.
    """
    
    node_type = "envelope_follower"
    display_name = "Envelope Follower"
    NUM_INPUTS = 1
    num_inputs = 1
    num_outputs = 1
    
    @classmethod
    def get_parameter_definitions(cls) -> List[NodeParameter]:
        return [
            NodeParameter(
                name="attack_ms",
                param_type=ParameterType.FLOAT,
                default=10.0,
                min_value=0.1,
                max_value=1000.0,
                unit="ms"
            ),
            NodeParameter(
                name="release_ms",
                param_type=ParameterType.FLOAT,
                default=100.0,
                min_value=0.1,
                max_value=5000.0,
                unit="ms"
            ),
        ]
    
    def __init__(self, sample_rate=44100):
        """Initialize envelope follower.
        
        Args:
            sample_rate: Sample rate in Hz
        """
        self.sample_rate = sample_rate
        super().__init__()
        
        # State
        self._envelope = 0.0
        self._attack_coeff = self._calc_coeff(10.0)
        self._release_coeff = self._calc_coeff(100.0)
    
    def _calc_coeff(self, time_ms):
        """Calculate exponential moving average coefficient from time constant."""
        if time_ms <= 0:
            return 1.0
        time_samples = (time_ms / 1000.0) * self.sample_rate
        return 1.0 / (time_samples + 1.0)
    
    def process(self, sample_rate, input_buffer=None):
        """Process audio input and update envelope.
        
        Args:
            sample_rate: Sample rate in Hz
            input_buffer: Audio input buffer
        """
        if input_buffer is None or len(input_buffer) == 0:
            return self._envelope
        
        # Update coefficients if parameters changed
        attack_ms = self.get_parameter("attack_ms")
        release_ms = self.get_parameter("release_ms")
        
        if attack_ms != getattr(self, '_last_attack_ms', attack_ms):
            self._attack_coeff = self._calc_coeff(attack_ms)
            self._last_attack_ms = attack_ms
        
        if release_ms != getattr(self, '_last_release_ms', release_ms):
            self._release_coeff = self._calc_coeff(release_ms)
            self._last_release_ms = release_ms
        
        # Get instantaneous amplitude (RMS of buffer)
        rms = np.sqrt(np.mean(np.square(input_buffer)))
        
        # Peak detection with attack/release
        if rms > self._envelope:
            # Attack - quickly follow increases
            self._envelope = self._envelope + self._attack_coeff * (rms - self._envelope)
        else:
            # Release - slowly decay
            self._envelope = self._envelope + self._release_coeff * (rms - self._envelope)
        
        # Clamp to [0, 1]
        self._envelope = max(0.0, min(1.0, self._envelope))
        return self._envelope
    
    def get_output_value(self):
        """Get current envelope value (0-1)."""
        return self._envelope
    
    def get_state(self):
        """Get node state for serialization."""
        state = super().get_state()
        state['envelope'] = float(self._envelope)
        return state
    
    def set_state(self, state):
        """Restore node state from serialization."""
        super().set_state(state)
        self._envelope = state.get('envelope', 0.0)
