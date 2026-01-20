"""Input node - entry point for audio into the graph"""
from typing import List
import numpy as np

from .base import AudioNode, NodeParameter, ParameterType


class InputNode(AudioNode):
    """
    Audio input node - the entry point into the processing graph.
    
    This node can receive audio from a microphone or generate a test signal.
    Only one instance is allowed per graph.
    """
    
    node_type = "input"
    display_name = "Input"
    num_inputs = 0  # No audio inputs - this is the source
    num_outputs = 1
    singleton = True
    
    # Test signal generation state
    _test_phase: float = 0.0
    
    @classmethod
    def get_parameter_definitions(cls) -> List[NodeParameter]:
        return [
            NodeParameter(
                name="source",
                param_type=ParameterType.CHOICE,
                default="microphone",
                choices=["microphone", "test_sine", "test_noise"]
            ),
            NodeParameter(
                name="test_frequency",
                param_type=ParameterType.FLOAT,
                default=440.0,
                min_value=20.0,
                max_value=2000.0,
                unit="Hz"
            ),
            NodeParameter(
                name="test_amplitude",
                param_type=ParameterType.FLOAT,
                default=0.5,
                min_value=0.0,
                max_value=1.0,
                unit=""
            ),
        ]
    
    def process(self, input_buffer: np.ndarray, sample_rate: int) -> np.ndarray:
        """
        Process/generate audio.
        
        When source is 'microphone', this passes through the input_buffer.
        When source is a test signal, this generates that signal.
        """
        source = self.get_parameter("source")
        
        if source == "microphone":
            # Pass through the actual microphone input
            return input_buffer.copy()
        
        elif source == "test_sine":
            # Generate sine wave test signal
            freq = self.get_parameter("test_frequency")
            amp = self.get_parameter("test_amplitude")
            
            num_samples = len(input_buffer)
            t = np.arange(num_samples) / sample_rate
            
            # Continue phase from previous buffer to avoid clicks
            phase_increment = 2 * np.pi * freq / sample_rate
            phases = self._test_phase + np.cumsum(np.ones(num_samples) * phase_increment)
            self._test_phase = phases[-1] % (2 * np.pi)
            
            return (amp * np.sin(phases)).astype(np.float32)
        
        elif source == "test_noise":
            # Generate white noise test signal
            amp = self.get_parameter("test_amplitude")
            return (amp * np.random.uniform(-1, 1, len(input_buffer))).astype(np.float32)
        
        return input_buffer.copy()
