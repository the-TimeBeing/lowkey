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
        Multiply the input signal by the amount parameter.
        
        In a multi-input graph context:
        - The graph engine will route two inputs here
        - For now, this uses the static 'amount' parameter
        - Future: use second input as modulation signal
        """
        amount = self.get_parameter("amount")
        
        output = (input_buffer * amount).astype(np.float32)
        
        # Soft clip to prevent excessive peak
        output = np.tanh(output * 2.0) / 2.0
        
        return output
