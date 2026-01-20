"""Base audio node class and parameter definitions"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional
import numpy as np
import uuid


class ParameterType(Enum):
    """Types of node parameters"""
    FLOAT = "float"
    INT = "int"
    BOOL = "bool"
    CHOICE = "choice"


@dataclass
class NodeParameter:
    """Definition for a node parameter"""
    name: str
    param_type: ParameterType
    default: Any
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    choices: Optional[List[str]] = None
    unit: str = ""
    
    def validate(self, value: Any) -> Any:
        """Validate and clamp parameter value"""
        if self.param_type == ParameterType.FLOAT:
            value = float(value)
            if self.min_value is not None:
                value = max(self.min_value, value)
            if self.max_value is not None:
                value = min(self.max_value, value)
        elif self.param_type == ParameterType.INT:
            value = int(value)
            if self.min_value is not None:
                value = max(int(self.min_value), value)
            if self.max_value is not None:
                value = min(int(self.max_value), value)
        elif self.param_type == ParameterType.BOOL:
            value = bool(value)
        elif self.param_type == ParameterType.CHOICE:
            if self.choices and value not in self.choices:
                value = self.choices[0] if self.choices else self.default
        return value


class AudioNode(ABC):
    """Base class for all audio processing nodes"""
    
    # Class-level attributes to be overridden
    node_type: str = "base"
    display_name: str = "Base Node"
    num_inputs: int = 1
    num_outputs: int = 1
    singleton: bool = False  # If True, only one instance allowed
    
    def __init__(self):
        self.id: str = str(uuid.uuid4())
        self.position: tuple = (0, 0)  # UI position
        self._parameters: Dict[str, Any] = {}
        self._param_definitions: Dict[str, NodeParameter] = {}
        
        # Initialize parameters
        for param in self.get_parameter_definitions():
            self._param_definitions[param.name] = param
            self._parameters[param.name] = param.default
    
    @classmethod
    @abstractmethod
    def get_parameter_definitions(cls) -> List[NodeParameter]:
        """Return list of parameter definitions for this node type"""
        return []
    
    @abstractmethod
    def process(self, input_buffer: np.ndarray, sample_rate: int) -> np.ndarray:
        """
        Process audio buffer.
        
        Args:
            input_buffer: Input audio samples (mono, float32, -1 to 1)
            sample_rate: Sample rate in Hz
            
        Returns:
            Processed audio buffer (same shape as input)
        """
        pass
    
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
        """Serialize node to dictionary for saving"""
        return {
            "id": self.id,
            "type": self.node_type,
            "position": self.position,
            "parameters": self._parameters.copy()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'AudioNode':
        """Deserialize node from dictionary"""
        node = cls()
        node.id = data.get("id", node.id)
        node.position = tuple(data.get("position", (0, 0)))
        if "parameters" in data:
            node.set_all_parameters(data["parameters"])
        return node
    
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(id={self.id[:8]}...)"
