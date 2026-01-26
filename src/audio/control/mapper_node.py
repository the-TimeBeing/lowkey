"""Mapper control node - remaps value ranges"""
from typing import List
from src.audio.nodes.base import NodeParameter, ParameterType
from src.audio.control.base import ControlNode


class MapperNode(ControlNode):
    """Mapper control node - converts input range to output range
    
    Useful for adapting control signals to parameter ranges
    e.g., convert 0-1 LFO to parameter's specific min-max
    """
    
    node_type = "mapper"
    display_name = "Mapper"
    num_inputs = 1
    num_outputs = 1
    singleton = False
    
    @classmethod
    def get_parameter_definitions(cls) -> List[NodeParameter]:
        return [
            NodeParameter(
                name="input",
                param_type=ParameterType.FLOAT,
                default=0.5,
                min_value=0.0,
                max_value=1.0,
                unit=""
            ),
            NodeParameter(
                name="input_min",
                param_type=ParameterType.FLOAT,
                default=0.0,
                min_value=-1000.0,
                max_value=1000.0,
                unit=""
            ),
            NodeParameter(
                name="input_max",
                param_type=ParameterType.FLOAT,
                default=1.0,
                min_value=-1000.0,
                max_value=1000.0,
                unit=""
            ),
            NodeParameter(
                name="output_min",
                param_type=ParameterType.FLOAT,
                default=0.0,
                min_value=-1000.0,
                max_value=1000.0,
                unit=""
            ),
            NodeParameter(
                name="output_max",
                param_type=ParameterType.FLOAT,
                default=1.0,
                min_value=-1000.0,
                max_value=1000.0,
                unit=""
            ),
        ]
    
    def process(self, sample_rate: int, num_frames: int) -> float:
        """Map input value from input range to output range"""
        input_val = self.get_parameter("input")
        input_min = self.get_parameter("input_min")
        input_max = self.get_parameter("input_max")
        output_min = self.get_parameter("output_min")
        output_max = self.get_parameter("output_max")
        
        # Normalize input to [0, 1]
        input_range = input_max - input_min
        if input_range == 0:
            normalized = 0.0
        else:
            normalized = (input_val - input_min) / input_range
        
        # Clamp to [0, 1]
        normalized = max(0.0, min(1.0, normalized))
        
        # Map to output range
        output_range = output_max - output_min
        output = output_min + normalized * output_range
        
        self._output_value = float(output)
        return self._output_value
