"""Output node - exit point for audio from the graph"""
from typing import List
import numpy as np

from .base import AudioNode, NodeParameter, ParameterType


class OutputNode(AudioNode):
    """
    Audio output node - the exit point from the processing graph.
    
    This node sends audio to the selected output device.
    Only one instance is allowed per graph.
    """
    
    node_type = "output"
    display_name = "Output"
    num_inputs = 1
    num_outputs = 0  # No audio outputs - this is the sink
    singleton = True
    
    @classmethod
    def get_parameter_definitions(cls) -> List[NodeParameter]:
        return [
            NodeParameter(
                name="device",
                param_type=ParameterType.CHOICE,
                default="default",
                choices=["default"]  # Will be populated dynamically
            ),
            NodeParameter(
                name="master_volume",
                param_type=ParameterType.FLOAT,
                default=1.0,
                min_value=0.0,
                max_value=1.0,
                unit=""
            ),
        ]
    
    def process(self, input_buffer: np.ndarray, sample_rate: int) -> np.ndarray:
        """
        Process final output.
        
        Applies master volume and returns the buffer for playback.
        """
        volume = self.get_parameter("master_volume")
        output = input_buffer * volume
        
        # Clip to prevent distortion/clipping at output
        return np.clip(output, -1.0, 1.0).astype(np.float32)
