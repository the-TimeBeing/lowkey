"""Control Math Node - Basic arithmetic operations on control signals."""

from typing import List
import numpy as np
from src.audio.nodes.base import NodeParameter, ParameterType
from src.audio.control.base import ControlNode


class ControlMathNode(ControlNode):
    """
    Performs basic arithmetic operations on control signals.
    
    Supports: add, multiply, subtract, divide operations.
    Useful for combining multiple modulation sources.
    """
    
    node_type = "control_math"
    display_name = "Control Math"
    NUM_INPUTS = 2
    num_inputs = 2
    num_outputs = 1
    
    OPERATIONS = ["add", "multiply", "subtract", "divide"]
    
    @classmethod
    def get_parameter_definitions(cls) -> List[NodeParameter]:
        return [
            NodeParameter(
                name="input_a",
                param_type=ParameterType.FLOAT,
                default=0.0,
                min_value=-10.0,
                max_value=10.0,
                unit=""
            ),
            NodeParameter(
                name="input_b",
                param_type=ParameterType.FLOAT,
                default=0.0,
                min_value=-10.0,
                max_value=10.0,
                unit=""
            ),
            NodeParameter(
                name="operation",
                param_type=ParameterType.CHOICE,
                default="add",
                choices=["add", "multiply", "subtract", "divide"],
                unit=""
            ),
            NodeParameter(
                name="output_min",
                param_type=ParameterType.FLOAT,
                default=0.0,
                min_value=-10.0,
                max_value=10.0,
                unit=""
            ),
            NodeParameter(
                name="output_max",
                param_type=ParameterType.FLOAT,
                default=1.0,
                min_value=-10.0,
                max_value=10.0,
                unit=""
            ),
        ]
    
    def __init__(self, sample_rate=44100):
        """Initialize control math node.
        
        Args:
            sample_rate: Sample rate in Hz
        """
        super().__init__()
        
        # State
        self._output_value = 0.0
    
    def process(self, input_a=None, input_b=None, num_frames=512):
        """Process two control inputs and perform math operation.
        
        Note: This is called differently than AudioNode.process().
        The graph integration will call this with individual control values.
        
        Args:
            input_a: First input value
            input_b: Second input value
            num_frames: Number of frames (for compatibility)
        """
        a = self.get_parameter("input_a")
        b = self.get_parameter("input_b")
        operation = self.get_parameter("operation")
        
        # Perform operation
        if operation == "add":
            result = a + b
        elif operation == "multiply":
            result = a * b
        elif operation == "subtract":
            result = a - b
        elif operation == "divide":
            # Prevent division by zero
            result = a / (b + 1e-6) if b != 0 else 0.0
        else:
            result = a + b  # Default to add
        
        # Clamp to output range
        output_min = self.get_parameter("output_min")
        output_max = self.get_parameter("output_max")
        self._output_value = max(output_min, min(output_max, result))
        return self._output_value
    
    def get_output_value(self):
        """Get result of math operation."""
        return self._output_value
    
    def get_state(self):
        """Get node state for serialization."""
        state = super().get_state()
        state['output_value'] = float(self._output_value)
        return state
    
    def set_state(self, state):
        """Restore node state from serialization."""
        super().set_state(state)
        self._output_value = state.get('output_value', 0.0)
