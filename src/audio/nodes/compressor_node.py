"""Compressor node - dynamic range control"""
from typing import List
import numpy as np

from .base import AudioNode, NodeParameter, ParameterType


class CompressorNode(AudioNode):
    """
    Compressor - reduces dynamic range above a threshold.
    
    Supports both hard knee and soft knee compression for different
    compression characteristics.
    
    Parameters:
    - threshold: Level above which compression starts (dB)
    - ratio: Compression ratio (1:1 = no compression, 4:1 = typical compression)
    - knee_db: Knee width for soft knee compression (0 = hard knee)
    - attack: Time for gain to respond to signal exceeding threshold (ms)
    - release: Time for gain to return to normal after signal falls below threshold (ms)
    - makeup_gain: Output gain compensation (dB)
    """

    node_type = "compressor"
    display_name = "Compressor"
    num_inputs = 1
    num_outputs = 1
    singleton = False

    def __init__(self):
        super().__init__()
        # State for envelope and gain smoothing across buffers
        self._envelope = 0.0
        self._gain = 1.0

    @classmethod
    def get_parameter_definitions(cls) -> List[NodeParameter]:
        return [
            NodeParameter(
                name="threshold",
                param_type=ParameterType.FLOAT,
                default=-24.0,
                min_value=-100.0,
                max_value=0.0,
                unit="dB"
            ),
            NodeParameter(
                name="ratio",
                param_type=ParameterType.FLOAT,
                default=4.0,
                min_value=1.0,
                max_value=50.0,
            ),
            NodeParameter(
                name="attack",
                param_type=ParameterType.FLOAT,
                default=10.0,
                min_value=0.1,
                max_value=1000.0,
                unit="ms"
            ),
            NodeParameter(
                name="release",
                param_type=ParameterType.FLOAT,
                default=100.0,
                min_value=1.0,
                max_value=3000.0,
                unit="ms"
            ),
            NodeParameter(
                name="knee_db",
                param_type=ParameterType.FLOAT,
                default=0.0,
                min_value=0.0,
                max_value=24.0,
                unit="dB"
            ),
            NodeParameter(
                name="enabled",
                param_type=ParameterType.BOOL,
                default=True
            ),
        ]

    def _time_constant_coeff(self, time_ms: float, sample_rate: int) -> float:
        """Convert ms time constant to smoothing coefficient per-sample."""
        # avoid zero or negative
        t_sec = max(1e-4, time_ms / 1000.0)
        # simple RC smoothing coefficient
        return np.exp(-1.0 / (t_sec * sample_rate))

    def process(self, input_buffer: np.ndarray, sample_rate: int) -> np.ndarray:
        """
        Apply compression to the audio buffer.
        This implementation uses a peak detector with separate attack/release smoothing
        and applies gain reduction in the linear domain.
        """
        if not self.get_parameter("enabled"):
            return input_buffer.astype(np.float32)

        threshold_db = float(self.get_parameter("threshold"))
        ratio = float(self.get_parameter("ratio"))
        attack_ms = float(self.get_parameter("attack"))
        release_ms = float(self.get_parameter("release"))
        makeup_db = float(self.get_parameter("makeup_db"))
        knee_db = float(self.get_parameter("knee_db"))

        eps = 1e-8
        out = np.empty_like(input_buffer, dtype=np.float32)

        attack_coeff = self._time_constant_coeff(attack_ms, sample_rate)
        release_coeff = self._time_constant_coeff(release_ms, sample_rate)

        # Process sample-by-sample to maintain envelope state
        for i, x in enumerate(input_buffer):
            # instantaneous level (absolute)
            rect = abs(float(x)) + eps

            # convert to dB
            level_db = 20.0 * np.log10(rect)

            # envelope follower: attack when rising, release when falling
            if level_db > self._envelope:
                coeff = attack_coeff
                self._envelope = (1.0 - coeff) * level_db + coeff * self._envelope
            else:
                coeff = release_coeff
                self._envelope = (1.0 - coeff) * level_db + coeff * self._envelope

            # compute required gain reduction in dB with soft knee
            if knee_db == 0.0:
                # Hard knee compression
                if self._envelope <= threshold_db:
                    gain_reduction_db = 0.0
                else:
                    gain_reduction_db = threshold_db + (self._envelope - threshold_db) / ratio - self._envelope
            else:
                # Soft knee compression
                knee_start = threshold_db - knee_db / 2.0
                knee_end = threshold_db + knee_db / 2.0
                
                if self._envelope <= knee_start:
                    # Below knee region - no compression
                    gain_reduction_db = 0.0
                elif self._envelope <= knee_end:
                    # In knee region - smooth transition
                    # Calculate compression amount in knee region
                    knee_ratio = 1.0 + (ratio - 1.0) * ((self._envelope - knee_start) / knee_db)
                    gain_reduction_db = (self._envelope - knee_start) * (1.0 - 1.0/knee_ratio)
                else:
                    # Above knee region - full compression
                    gain_reduction_db = threshold_db + (self._envelope - threshold_db) / ratio - self._envelope

            target_gain = 10 ** (gain_reduction_db / 20.0)

            # smooth gain towards target (use release-like smoothing for gain changes)
            # use a simple one-pole smoother between current gain and target
            # faster attack for reduction, slower release when recovering
            if target_gain < self._gain:
                g_coeff = 1.0 - attack_coeff
            else:
                g_coeff = 1.0 - release_coeff

            self._gain = g_coeff * target_gain + (1.0 - g_coeff) * self._gain

            out[i] = float(x) * self._gain

        # apply makeup gain
        makeup_lin = 10 ** (makeup_db / 20.0)
        out = (out * makeup_lin).astype(np.float32)

        return out
"""Compressor node - dynamic range control"""
from typing import List
import numpy as np

from .base import AudioNode, NodeParameter, ParameterType


class CompressorNode(AudioNode):
    """
    Compressor - reduces dynamic range above a threshold.
    
    Parameters:
    - threshold: Level above which compression starts (dB)
    - ratio: Compression ratio (1:1 = no compression, 4:1 = typical compression)
    - attack: Time for gain to respond to signal exceeding threshold (ms)
    - release: Time for gain to return to normal after signal falls below threshold (ms)
    - makeup_gain: Output gain compensation (dB)
    """
    
    node_type = "compressor"
    display_name = "Compressor"
    num_inputs = 1
    num_outputs = 1
    singleton = False
    
    def __init__(self):
        super().__init__()
        self._envelope = 0.0  # Current envelope level
    
    @classmethod
    def get_parameter_definitions(cls) -> List[NodeParameter]:
        return [
            NodeParameter(
                name="threshold",
                param_type=ParameterType.FLOAT,
                default=-20.0,
                min_value=-80.0,
                max_value=0.0,
                unit="dB"
            ),
            NodeParameter(
                name="ratio",
                param_type=ParameterType.FLOAT,
                default=4.0,
                min_value=1.0,
                max_value=20.0,
                unit=":1"
            ),
            NodeParameter(
                name="attack",
                param_type=ParameterType.FLOAT,
                default=10.0,
                min_value=0.1,
                max_value=100.0,
                unit="ms"
            ),
            NodeParameter(
                name="release",
                param_type=ParameterType.FLOAT,
                default=100.0,
                min_value=10.0,
                max_value=2000.0,
                unit="ms"
            ),
            NodeParameter(
                name="makeup_gain",
                param_type=ParameterType.FLOAT,
                default=0.0,
                min_value=0.0,
                max_value=48.0,
                unit="dB"
            ),
        ]
    
    def process(self, input_buffer: np.ndarray, sample_rate: int) -> np.ndarray:
        """
        Apply compression to the audio buffer.
        """
        output = input_buffer.copy()
        threshold = self.get_parameter("threshold")
        ratio = self.get_parameter("ratio")
        attack_ms = self.get_parameter("attack")
        release_ms = self.get_parameter("release")
        makeup_gain_db = self.get_parameter("makeup_gain")
        
        # Convert times to coefficients
        attack_coeff = np.exp(-1.0 / (sample_rate * attack_ms / 1000.0))
        release_coeff = np.exp(-1.0 / (sample_rate * release_ms / 1000.0))
        
        # Convert dB to linear
        threshold_lin = 10.0 ** (threshold / 20.0)
        makeup_gain_lin = 10.0 ** (makeup_gain_db / 20.0)
        
        # Process sample by sample for dynamic envelope
        for i in range(len(output)):
            # Detect input level
            input_level = abs(output[i])
            
            # Smooth envelope with attack/release
            if input_level > self._envelope:
                self._envelope = attack_coeff * self._envelope + (1.0 - attack_coeff) * input_level
            else:
                self._envelope = release_coeff * self._envelope + (1.0 - release_coeff) * input_level
            
            # Calculate gain reduction
            if self._envelope > threshold_lin:
                # Signal is above threshold, apply compression
                gain_reduction = threshold_lin + (self._envelope - threshold_lin) / ratio
                gain = gain_reduction / (self._envelope + 1e-10)
            else:
                # Signal is below threshold, no compression
                gain = 1.0
            
            # Apply gain and makeup gain
            output[i] *= gain * makeup_gain_lin
        
        return output
