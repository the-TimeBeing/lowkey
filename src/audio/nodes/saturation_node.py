"""Saturation node - smooth harmonic saturation"""
from typing import List
import numpy as np

from .base import AudioNode, NodeParameter, ParameterType


class SaturationNode(AudioNode):
    """
    Saturation node - adds smooth harmonic saturation and warmth.
    
    Distinct from distortion in that it emphasizes saturation and harmonic richness
    over harsh nonlinearity. Supports soft-clipping and tone control.
    
    Parameters:
        drive: input boost before saturation
        tone: controls the character (higher = more treble)
        output_level: output make-up gain
    """
    
    node_type = "saturation"
    display_name = "Saturation"
    num_inputs = 1
    num_outputs = 1
    singleton = False
    
    def __init__(self):
        super().__init__()
        # Maintain filter state for tone control across buffers
        self._tone_filter_state = 0.0
    
    @classmethod
    def get_parameter_definitions(cls) -> List[NodeParameter]:
        return [
            NodeParameter(
                name="drive",
                param_type=ParameterType.FLOAT,
                default=1.0,
                min_value=1.0,
                max_value=30.0,
                unit=""
            ),
            NodeParameter(
                name="tone",
                param_type=ParameterType.FLOAT,
                default=0.5,
                min_value=0.0,
                max_value=1.0,
                unit=""
            ),
            NodeParameter(
                name="output_level",
                param_type=ParameterType.FLOAT,
                default=0.0,
                min_value=-24.0,
                max_value=12.0,
                unit="dB"
            ),
        ]
    
    def process(self, input_buffer: np.ndarray, sample_rate: int) -> np.ndarray:
        """
        Apply smooth saturation to the audio.
        Uses soft clipping via tanh for natural-sounding harmonic compression.
        """
        drive = self.get_parameter("drive")
        tone = self.get_parameter("tone")
        output_level_db = self.get_parameter("output_level")
        
        # Apply drive (pre-saturation boost)
        driven = input_buffer * drive
        
        # Apply soft-clip saturation using tanh
        # tanh provides smooth, natural saturation
        saturated = np.tanh(driven)
        
        # Tone control via simple high-frequency roll-off
        # Higher tone = less roll-off = more presence
        if tone < 1.0:
            # Simple one-pole lowpass with state continuity
            alpha = tone * 0.5 + 0.1  # Range 0.1 to 0.6
            filtered = np.empty_like(saturated)
            current_state = self._tone_filter_state
            for i in range(len(saturated)):
                current_state = alpha * saturated[i] + (1.0 - alpha) * current_state
                filtered[i] = current_state
            self._tone_filter_state = current_state  # Save state for next buffer
            output = filtered
        else:
            output = saturated
        
        # Apply output level
        output_gain = 10 ** (output_level_db / 20.0)
        output = (output * output_gain).astype(np.float32)
        
        return output
