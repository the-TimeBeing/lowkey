"""Smoother control node - ramps/smooths control value changes"""
from typing import List
from src.audio.nodes.base import NodeParameter, ParameterType
from src.audio.control.base import ControlNode


class SmootherNode(ControlNode):
    """Smoother control node - ramps input changes over time
    
    Useful for preventing sudden parameter jumps or creating
    smooth transitions between control values
    """
    
    node_type = "smoother"
    display_name = "Smoother"
    num_inputs = 1  # Takes control input
    num_outputs = 1
    singleton = False
    
    def __init__(self):
        super().__init__()
        self._current_value = 0.5
        self._target_value = 0.5
    
    @classmethod
    def get_parameter_definitions(cls) -> List[NodeParameter]:
        return [
            NodeParameter(
                name="time_ms",
                param_type=ParameterType.FLOAT,
                default=100.0,
                min_value=1.0,
                max_value=5000.0,
                unit="ms"
            ),
            NodeParameter(
                name="input",
                param_type=ParameterType.FLOAT,
                default=0.5,
                min_value=0.0,
                max_value=1.0,
                unit=""
            ),
        ]
    
    def process(self, sample_rate: int, num_frames: int) -> float:
        """Smooth the input value over the specified time"""
        time_ms = self.get_parameter("time_ms")
        self._target_value = self.get_parameter("input")
        
        # Calculate smoothing coefficient based on time constant
        # Exponential smoothing: y = y + alpha * (target - y)
        # time_ms corresponds to the time to reach ~63% of target
        num_samples = num_frames
        time_samples = (time_ms / 1000.0) * sample_rate
        
        if time_samples > 0:
            alpha = num_samples / (time_samples + num_samples)
        else:
            alpha = 1.0
        
        alpha = max(0.0, min(1.0, alpha))
        
        # Apply exponential smoothing
        self._current_value = self._current_value + alpha * (self._target_value - self._current_value)
        self._output_value = self._current_value
        
        return self._output_value
