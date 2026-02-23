"""Multiply (VCA/Modulation) node - amplitude modulation"""
from typing import List
import numpy as np

from .base import AudioNode, NodeParameter, ParameterType


class MultiplyNode(AudioNode):
    """
    Multiply (VCA) node - scales audio by a control signal or static gain.
    
    Has 2 inputs:
    - Input 0: Audio signal to be scaled
    - Input 1: Modulation/control signal (0-1 range)
    
    Can be used for:
    - Amplitude modulation (when driven by an LFO or envelope)
    - Voltage-controlled amplifier (VCA)
    - Static gain control
    """
    
    node_type = "multiply"
    display_name = "Multiply / VCA"
    num_inputs = 2  # Signal + modulation input
    num_outputs = 1
    singleton = False
    
    @classmethod
    def get_parameter_definitions(cls) -> List[NodeParameter]:
        return [
            NodeParameter(
                name="amount",
                param_type=ParameterType.FLOAT,
                default=1.0,
                min_value=0.0,
                max_value=10.0,
                unit=""
            ),
        ]
    
    def process(self, input_buffer: np.ndarray, sample_rate: int) -> np.ndarray:
        """
        Multiply the input signal by modulation or static amount.
        
        For multi-input operation:
        - Input 0: Audio signal to be modulated
        - Input 1: Control signal (0-1 range) for modulation
        
        Falls back to static amount parameter if no modulation input.
        """
        # Handle separate inputs for modulation
        if isinstance(input_buffer, list) and len(input_buffer) >= 2:
            # Multi-input mode: audio * modulation
            audio_signal = input_buffer[0]
            modulation_signal = input_buffer[1]
            
            # Scale modulation to 0-1 range and apply
            modulation_scaled = (modulation_signal + 1.0) * 0.5  # Convert bipolar to unipolar
            output = audio_signal * modulation_scaled
            
        elif isinstance(input_buffer, list) and len(input_buffer) == 1:
            # Single input with modulation parameter
            audio_signal = input_buffer[0]
            amount = self.get_parameter("amount")
            output = audio_signal * amount
            
        else:
            # Legacy single buffer mode (backward compatibility)
            audio_signal = input_buffer
            amount = self.get_parameter("amount")
            output = audio_signal * amount
        
        # Soft clip to prevent excessive peak
        output = np.tanh(output * 2.0) / 2.0
        
        return output.astype(np.float32)
