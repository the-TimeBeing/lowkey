"""Unit tests for audio nodes"""
import pytest
import numpy as np

from src.audio.nodes import (
    AudioNode, NodeParameter, ParameterType,
    InputNode, OutputNode, GainNode,
    DistortionNode, LowPassNode, PitchShiftNode
)


class TestNodeParameter:
    """Tests for NodeParameter validation"""
    
    def test_float_parameter_validation(self):
        param = NodeParameter(
            name="test",
            param_type=ParameterType.FLOAT,
            default=0.5,
            min_value=0.0,
            max_value=1.0
        )
        
        assert param.validate(0.5) == 0.5
        assert param.validate(-1.0) == 0.0  # Clamped to min
        assert param.validate(2.0) == 1.0   # Clamped to max
        assert param.validate("0.7") == 0.7  # String conversion
    
    def test_int_parameter_validation(self):
        param = NodeParameter(
            name="test",
            param_type=ParameterType.INT,
            default=5,
            min_value=0,
            max_value=10
        )
        
        assert param.validate(5) == 5
        assert param.validate(-5) == 0   # Clamped to min
        assert param.validate(15) == 10  # Clamped to max
        assert param.validate(3.7) == 3  # Truncated
    
    def test_bool_parameter_validation(self):
        param = NodeParameter(
            name="test",
            param_type=ParameterType.BOOL,
            default=False
        )
        
        assert param.validate(True) is True
        assert param.validate(False) is False
        assert param.validate(1) is True
        assert param.validate(0) is False
    
    def test_choice_parameter_validation(self):
        param = NodeParameter(
            name="test",
            param_type=ParameterType.CHOICE,
            default="a",
            choices=["a", "b", "c"]
        )
        
        assert param.validate("a") == "a"
        assert param.validate("b") == "b"
        assert param.validate("invalid") == "a"  # Falls back to first choice


class TestInputNode:
    """Tests for InputNode"""
    
    def test_passthrough_microphone(self):
        node = InputNode()
        node.set_parameter("source", "microphone")
        
        input_buffer = np.array([0.1, 0.2, 0.3, 0.4], dtype=np.float32)
        output = node.process(input_buffer, 44100)
        
        np.testing.assert_array_almost_equal(output, input_buffer)
    
    def test_test_sine_generation(self):
        node = InputNode()
        node.set_parameter("source", "test_sine")
        node.set_parameter("test_frequency", 440.0)
        node.set_parameter("test_amplitude", 0.5)
        
        input_buffer = np.zeros(1024, dtype=np.float32)
        output = node.process(input_buffer, 44100)
        
        # Check amplitude is within expected range
        assert np.max(np.abs(output)) <= 0.5
        assert np.max(np.abs(output)) > 0.3  # Should have some signal
    
    def test_test_noise_generation(self):
        node = InputNode()
        node.set_parameter("source", "test_noise")
        node.set_parameter("test_amplitude", 0.5)
        
        input_buffer = np.zeros(1024, dtype=np.float32)
        output = node.process(input_buffer, 44100)
        
        # Check it's not silence and within range
        assert np.max(np.abs(output)) <= 0.5
        assert np.std(output) > 0.1  # Should have variation
    
    def test_singleton_property(self):
        assert InputNode.singleton is True


class TestOutputNode:
    """Tests for OutputNode"""
    
    def test_master_volume(self):
        node = OutputNode()
        node.set_parameter("master_volume", 0.5)
        
        input_buffer = np.array([0.8, 0.6, 0.4, 0.2], dtype=np.float32)
        output = node.process(input_buffer, 44100)
        
        expected = input_buffer * 0.5
        np.testing.assert_array_almost_equal(output, expected)
    
    def test_clipping(self):
        node = OutputNode()
        node.set_parameter("master_volume", 2.0)  # Will be clamped to 1.0
        
        input_buffer = np.array([0.8, -0.8], dtype=np.float32)
        output = node.process(input_buffer, 44100)
        
        # Output should be clipped to -1 to 1
        assert np.all(output >= -1.0)
        assert np.all(output <= 1.0)
    
    def test_singleton_property(self):
        assert OutputNode.singleton is True


class TestGainNode:
    """Tests for GainNode"""
    
    def test_unity_gain(self):
        node = GainNode()
        node.set_parameter("gain_db", 0.0)
        
        input_buffer = np.array([0.5, -0.5, 0.3, -0.3], dtype=np.float32)
        output = node.process(input_buffer, 44100)
        
        np.testing.assert_array_almost_equal(output, input_buffer)
    
    def test_positive_gain(self):
        node = GainNode()
        node.set_parameter("gain_db", 6.0)  # ~2x gain
        
        input_buffer = np.array([0.25, -0.25], dtype=np.float32)
        output = node.process(input_buffer, 44100)
        
        # 6dB should roughly double the amplitude
        expected_gain = 10 ** (6.0 / 20.0)
        expected = input_buffer * expected_gain
        np.testing.assert_array_almost_equal(output, expected)
    
    def test_negative_gain(self):
        node = GainNode()
        node.set_parameter("gain_db", -6.0)  # ~0.5x gain
        
        input_buffer = np.array([0.5, -0.5], dtype=np.float32)
        output = node.process(input_buffer, 44100)
        
        expected_gain = 10 ** (-6.0 / 20.0)
        expected = input_buffer * expected_gain
        np.testing.assert_array_almost_equal(output, expected)
    
    def test_mute(self):
        node = GainNode()
        node.set_parameter("mute", True)
        
        input_buffer = np.array([0.5, -0.5, 0.3, -0.3], dtype=np.float32)
        output = node.process(input_buffer, 44100)
        
        np.testing.assert_array_equal(output, np.zeros_like(input_buffer))
    
    def test_not_singleton(self):
        assert GainNode.singleton is False


class TestDistortionNode:
    """Tests for DistortionNode"""
    
    def test_soft_clip_saturation(self):
        node = DistortionNode()
        node.set_parameter("type", "soft_clip")
        node.set_parameter("drive", 10.0)
        node.set_parameter("mix", 1.0)
        
        input_buffer = np.array([0.5, -0.5], dtype=np.float32)
        output = node.process(input_buffer, 44100)
        
        # Soft clip should keep values in reasonable range
        assert np.all(np.abs(output) <= 1.5)  # Accounting for output gain
    
    def test_hard_clip(self):
        node = DistortionNode()
        node.set_parameter("type", "hard_clip")
        node.set_parameter("drive", 5.0)
        node.set_parameter("mix", 1.0)
        
        input_buffer = np.array([0.5, -0.5], dtype=np.float32)
        output = node.process(input_buffer, 44100)
        
        # Hard clip should clamp to -1 to 1
        assert np.all(np.abs(output) <= 1.1)  # Small tolerance
    
    def test_dry_wet_mix(self):
        node = DistortionNode()
        node.set_parameter("type", "soft_clip")
        node.set_parameter("drive", 5.0)
        node.set_parameter("mix", 0.0)  # All dry
        
        input_buffer = np.array([0.5, -0.5], dtype=np.float32)
        output = node.process(input_buffer, 44100)
        
        np.testing.assert_array_almost_equal(output, input_buffer)


class TestLowPassNode:
    """Tests for LowPassNode"""
    
    def test_high_cutoff_passes_signal(self):
        node = LowPassNode()
        node.set_parameter("cutoff", 10000.0)
        node.set_parameter("resonance", 0.707)
        
        # Generate a low frequency sine wave
        t = np.linspace(0, 0.1, 4410, dtype=np.float32)
        input_buffer = np.sin(2 * np.pi * 100 * t).astype(np.float32)
        
        output = node.process(input_buffer, 44100)
        
        # Most of the signal should pass through
        input_rms = np.sqrt(np.mean(input_buffer ** 2))
        output_rms = np.sqrt(np.mean(output ** 2))
        
        assert output_rms > input_rms * 0.7  # At least 70% passes
    
    def test_low_cutoff_attenuates_high_freq(self):
        node = LowPassNode()
        node.set_parameter("cutoff", 500.0)
        node.set_parameter("resonance", 0.707)
        
        # Generate a high frequency sine wave
        t = np.linspace(0, 0.1, 4410, dtype=np.float32)
        input_buffer = np.sin(2 * np.pi * 5000 * t).astype(np.float32)
        
        output = node.process(input_buffer, 44100)
        
        # Signal should be significantly attenuated
        input_rms = np.sqrt(np.mean(input_buffer ** 2))
        output_rms = np.sqrt(np.mean(output ** 2))
        
        assert output_rms < input_rms * 0.5  # At least 50% attenuation


class TestPitchShiftNode:
    """Tests for PitchShiftNode"""
    
    def test_no_shift_passthrough(self):
        node = PitchShiftNode()
        node.set_parameter("semitones", 0.0)
        node.set_parameter("mix", 1.0)
        
        input_buffer = np.array([0.5, -0.5, 0.3, -0.3], dtype=np.float32)
        output = node.process(input_buffer, 44100)
        
        np.testing.assert_array_almost_equal(output, input_buffer)
    
    def test_pitch_shift_changes_signal(self):
        node = PitchShiftNode()
        node.set_parameter("semitones", 12.0)  # One octave up
        node.set_parameter("mix", 1.0)
        
        # Generate sine wave
        t = np.linspace(0, 0.1, 4410, dtype=np.float32)
        input_buffer = np.sin(2 * np.pi * 440 * t).astype(np.float32)
        
        output = node.process(input_buffer, 44100)
        
        # Output should be different from input (pitch shifted)
        assert not np.allclose(output, input_buffer)
    
    def test_dry_wet_mix(self):
        node = PitchShiftNode()
        node.set_parameter("semitones", 12.0)
        node.set_parameter("mix", 0.0)  # All dry
        
        input_buffer = np.array([0.5, -0.5, 0.3, -0.3] * 100, dtype=np.float32)
        output = node.process(input_buffer, 44100)
        
        np.testing.assert_array_almost_equal(output, input_buffer)


class TestNodeSerialization:
    """Tests for node serialization/deserialization"""
    
    def test_gain_node_serialization(self):
        node = GainNode()
        node.set_parameter("gain_db", -6.0)
        node.set_parameter("mute", True)
        node.position = (100, 200)
        
        data = node.to_dict()
        
        assert data["type"] == "gain"
        assert data["parameters"]["gain_db"] == -6.0
        assert data["parameters"]["mute"] is True
        assert data["position"] == (100, 200)
    
    def test_gain_node_deserialization(self):
        data = {
            "id": "test-id-123",
            "type": "gain",
            "position": (150, 250),
            "parameters": {
                "gain_db": 3.0,
                "mute": False
            }
        }
        
        node = GainNode.from_dict(data)
        
        assert node.id == "test-id-123"
        assert node.position == (150, 250)
        assert node.get_parameter("gain_db") == 3.0
        assert node.get_parameter("mute") is False
