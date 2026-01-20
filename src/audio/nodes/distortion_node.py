"""Distortion node - nonlinear waveshaping"""
from typing import List
import numpy as np

from .base import AudioNode, NodeParameter, ParameterType


class DistortionNode(AudioNode):
    """
    Distortion node - applies nonlinear waveshaping to the signal.
    
    Supports soft clip (tanh-based) and hard clip distortion types.
    """
    
    node_type = "distortion"
    display_name = "Distortion"
    num_inputs = 1
    num_outputs = 1
    singleton = False
    
    @classmethod
    def get_parameter_definitions(cls) -> List[NodeParameter]:
        return [
            NodeParameter(
                name="drive",
                param_type=ParameterType.FLOAT,
                default=1.0,
                min_value=1.0,
                max_value=50.0,
                unit=""
            ),
            NodeParameter(
                name="mix",
                param_type=ParameterType.FLOAT,
                default=1.0,
                min_value=0.0,
                max_value=1.0,
                unit=""
            ),
            NodeParameter(
                name="type",
                param_type=ParameterType.CHOICE,
                default="soft_clip",
                choices=["soft_clip", "hard_clip", "foldback"]
            ),
            NodeParameter(
                name="output_gain",
                param_type=ParameterType.FLOAT,
                default=0.0,
                min_value=-24.0,
                max_value=12.0,
                unit="dB"
            ),
        ]
    
    def process(self, input_buffer: np.ndarray, sample_rate: int) -> np.ndarray:
        """
        Apply distortion to the audio buffer.
        """
        drive = self.get_parameter("drive")
        mix = self.get_parameter("mix")
        dist_type = self.get_parameter("type")
        output_gain_db = self.get_parameter("output_gain")
        
        # Apply drive (pre-gain before distortion)
        driven = input_buffer * drive
        
        # Apply distortion based on type
        if dist_type == "soft_clip":
            # Tanh soft clipping - smooth saturation
            distorted = np.tanh(driven)
        
        elif dist_type == "hard_clip":
            # Hard clipping - harsh digital distortion
            distorted = np.clip(driven, -1.0, 1.0)
        
        elif dist_type == "foldback":
            # Foldback distortion - wraps signal back when exceeding threshold
            distorted = self._foldback(driven, threshold=1.0)
        
        else:
            distorted = driven
        
        # Apply dry/wet mix
        output = (1.0 - mix) * input_buffer + mix * distorted
        
        # Apply output gain
        output_gain = 10 ** (output_gain_db / 20.0)
        output = output * output_gain
        
        return output.astype(np.float32)
    
    def _foldback(self, signal: np.ndarray, threshold: float) -> np.ndarray:
        """
        Foldback distortion - when signal exceeds threshold,
        it folds back instead of clipping.
        """
        result = signal.copy()
        
        # Fold positive values
        while np.any(np.abs(result) > threshold):
            above = result > threshold
            below = result < -threshold
            result[above] = 2 * threshold - result[above]
            result[below] = -2 * threshold - result[below]
            
            # Safety limit iterations
            if np.max(np.abs(result)) > 100:
                result = np.clip(result, -1.0, 1.0)
                break
        
        return result
