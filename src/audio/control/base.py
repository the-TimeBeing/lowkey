"""Base control node class for control-rate (modulation) processing"""
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
import numpy as np
import uuid
from src.audio.nodes.base import NodeParameter


class ControlNode(ABC):
    """Base class for control-rate processing nodes
    
    Control nodes output scalar values at control rate (not audio rate).
    They're used to modulate parameters of audio nodes over time.
    Examples: LFO, envelope follower, constant, smoother
    """
    
    # Class-level attributes to be overridden
    node_type: str = "control_base"
    display_name: str = "Control Node"
    num_inputs: int = 0  # Most control nodes have no audio inputs
    num_outputs: int = 1  # Single control output value
    singleton: bool = False
    
    def __init__(self):
        self.id: str = str(uuid.uuid4())
        self.position: tuple = (0, 0)
        self._parameters: Dict[str, Any] = {}
        self._param_definitions: Dict[str, NodeParameter] = {}
        self._output_value: float = 0.0
        
        # Initialize parameters
        for param in self.get_parameter_definitions():
            self._param_definitions[param.name] = param
            self._parameters[param.name] = param.default
    
    @classmethod
    @abstractmethod
    def get_parameter_definitions(cls) -> List[NodeParameter]:
        """Return list of parameter definitions"""
        return []
    
    @abstractmethod
    def process(self, sample_rate: int, num_frames: int) -> float:
        """
        Process and return control value for this block.
        
        Args:
            sample_rate: Sample rate in Hz
            num_frames: Number of audio frames in this block
            
        Returns:
            Control value (typically 0.0 to 1.0 or -1.0 to 1.0)
        """
        pass
    
    def get_output_value(self) -> float:
        """Get the most recent output value"""
        return self._output_value
    
    def get_parameter(self, name: str) -> Any:
        """Get a parameter value"""
        return self._parameters.get(name)
    
    def set_parameter(self, name: str, value: Any) -> None:
        """Set a parameter value with validation"""
        if name in self._param_definitions:
            validated = self._param_definitions[name].validate(value)
            self._parameters[name] = validated
    
    def get_all_parameters(self) -> Dict[str, Any]:
        """Get all parameter values"""
        return self._parameters.copy()
    
    def set_all_parameters(self, params: Dict[str, Any]) -> None:
        """Set multiple parameters at once"""
        for name, value in params.items():
            self.set_parameter(name, value)
    
    def reset_parameters(self) -> None:
        """Reset all parameters to defaults"""
        for name, definition in self._param_definitions.items():
            self._parameters[name] = definition.default
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize node to dictionary"""
        return {
            "id": self.id,
            "type": self.node_type,
            "position": self.position,
            "parameters": self._parameters.copy()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ControlNode':
        """Deserialize node from dictionary"""
        node = cls()
        node.id = data.get("id", node.id)
        node.position = tuple(data.get("position", (0, 0)))
        if "parameters" in data:
            node.set_all_parameters(data["parameters"])
        return node
    
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(id={self.id[:8]}...)"
