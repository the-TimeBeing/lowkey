"""LFO (Low Frequency Oscillator) control node"""
from typing import List
import numpy as np
from src.audio.nodes.base import NodeParameter, ParameterType
from src.audio.control.base import ControlNode


class LFONode(ControlNode):
    """LFO control node - generates modulation signals
    
    Produces sine, triangle, square, or sawtooth waves at control rate
    for modulating audio node parameters
    """
    
    node_type = "lfo"
    display_name = "LFO"
    num_inputs = 0
    num_outputs = 1
    singleton = False
    
    def __init__(self):
        super().__init__()
        self._phase = 0.0  # 0 to 1
    
    @classmethod
    def get_parameter_definitions(cls) -> List[NodeParameter]:
        return [
            NodeParameter(
                name="frequency",
                param_type=ParameterType.FLOAT,
                default=1.0,
                min_value=0.01,
                max_value=50.0,
                unit="Hz"
            ),
            NodeParameter(
                name="amount",
                param_type=ParameterType.FLOAT,
                default=0.5,
                min_value=0.0,
                max_value=1.0,
                unit=""
            ),
            NodeParameter(
                name="waveform",
                param_type=ParameterType.CHOICE,
                default="sine",
                choices=["sine", "triangle", "square", "sawtooth"]
            ),
            NodeParameter(
                name="offset",
                param_type=ParameterType.FLOAT,
                default=0.5,
                min_value=0.0,
                max_value=1.0,
                unit=""
            ),
        ]
    
    def process(self, sample_rate: int, num_frames: int) -> float:
        """Generate LFO value"""
        frequency = self.get_parameter("frequency")
        amount = self.get_parameter("amount")
        waveform = self.get_parameter("waveform")
        offset = self.get_parameter("offset")
        
        # Update phase based on frequency and block duration
        phase_increment = frequency * num_frames / sample_rate
        self._phase += phase_increment
        self._phase = self._phase % 1.0  # Keep in [0, 1)
        
        # Generate waveform
        if waveform == "sine":
            value = np.sin(2 * np.pi * self._phase)
        elif waveform == "triangle":
            # Triangle: 0->1 in first half, 1->-1 in second half
            if self._phase < 0.5:
                value = 4 * self._phase - 1
            else:
                value = 3 - 4 * self._phase
        elif waveform == "square":
            value = 1.0 if self._phase < 0.5 else -1.0
        elif waveform == "sawtooth":
            value = 2 * self._phase - 1
        else:
            value = 0.0
        
        # Scale and offset
        # value is typically in [-1, 1], remap to [offset - amount/2, offset + amount/2]
        output = offset + (value * amount / 2)
        output = np.clip(output, 0.0, 1.0)
        
        self._output_value = float(output)
        return self._output_value
