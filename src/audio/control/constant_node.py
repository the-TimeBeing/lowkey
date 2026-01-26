"""Constant control node - outputs a static value"""
from typing import List
from src.audio.nodes.base import NodeParameter, ParameterType
from src.audio.control.base import ControlNode


class ConstantNode(ControlNode):
    """Constant control node - outputs a fixed value
    
    Useful for testing, static parameter values, or as a reference
    """
    
    node_type = "constant"
    display_name = "Constant"
    num_inputs = 0
    num_outputs = 1
    singleton = False
    
    @classmethod
    def get_parameter_definitions(cls) -> List[NodeParameter]:
        return [
            NodeParameter(
                name="value",
                param_type=ParameterType.FLOAT,
                default=0.5,
                min_value=0.0,
                max_value=1.0,
                unit=""
            ),
        ]
    
    def process(self, sample_rate: int, num_frames: int) -> float:
        """Output the constant value"""
        self._output_value = self.get_parameter("value")
        return self._output_value
