"""Real-time audio processing engine"""
import threading
from typing import Callable, Dict, List, Optional, Tuple, TYPE_CHECKING
import numpy as np
import sounddevice as sd

if TYPE_CHECKING:
    from src.graph.graph import AudioGraph


class AudioEngine:
    """
    Real-time audio processing engine.
    
    Handles audio I/O using sounddevice and routes audio through
    the processing graph.
    """
    
    def __init__(self, graph, 
                 sample_rate: int = 44100,
                 buffer_size: int = 512):
        """
        Initialize the audio engine.
        
        Args:
            graph: The audio processing graph
            sample_rate: Sample rate in Hz
            buffer_size: Audio buffer size (affects latency)
        """
        self.graph = graph
        self.sample_rate = sample_rate
        self.buffer_size = buffer_size
        
        self._stream: Optional[sd.Stream] = None
        self._running = False
        self._lock = threading.Lock()
        
        # Audio level meters
        self._input_level = 0.0
        self._output_level = 0.0
        
        # Device info
        self._all_devices: List[Dict] = []
        self._input_devices: List[Dict] = []
        self._output_devices: List[Dict] = []
        self._current_input_device: Optional[int] = None
        self._current_output_device: Optional[int] = None
        
        # Callbacks for UI updates
        self._level_callback: Optional[Callable[[float, float], None]] = None
        
        self._refresh_devices()
    
    def _get_host_api(self, device_index: int) -> Optional[int]:
        """Get the host API index for a device."""
        try:
            device = sd.query_devices(device_index)
            return device.get('hostapi')
        except Exception:
            return None
    
    def _refresh_devices(self) -> None:
        """Refresh list of available audio devices."""
        self._all_devices = []
        self._input_devices = []
        self._output_devices = []
        
        try:
            devices = sd.query_devices()
            host_apis = sd.query_hostapis()
            
            for i, device in enumerate(devices):
                hostapi_idx = device.get('hostapi', 0)
                hostapi_name = host_apis[hostapi_idx]['name'] if hostapi_idx < len(host_apis) else 'Unknown'
                
                device_info = {
                    'index': i,
                    'name': device['name'],
                    'hostapi': hostapi_idx,
                    'hostapi_name': hostapi_name,
                    'channels_in': device['max_input_channels'],
                    'channels_out': device['max_output_channels'],
                    'sample_rate': device['default_samplerate']
                }
                self._all_devices.append(device_info)
                
                if device['max_input_channels'] > 0:
                    self._input_devices.append(device_info)
                if device['max_output_channels'] > 0:
                    self._output_devices.append(device_info)
                    
        except Exception as e:
            print(f"Error querying audio devices: {e}")
    
    def get_input_devices(self) -> List[Dict]:
        """Get list of available input devices."""
        return self._input_devices.copy()
    
    def get_output_devices(self, for_input_device: Optional[int] = None) -> List[Dict]:
        """
        Get list of available output devices.
        
        Args:
            for_input_device: If provided, only return output devices 
                              compatible with this input device (same host API)
        """
        if for_input_device is None:
            return self._output_devices.copy()
        
        # Filter to same host API as input device
        input_hostapi = self._get_host_api(for_input_device)
        if input_hostapi is None:
            return self._output_devices.copy()
        
        return [d for d in self._output_devices if d.get('hostapi') == input_hostapi]
    
    def get_current_input_device(self) -> Optional[int]:
        """Get the currently selected input device index."""
        return self._current_input_device
    
    def get_current_output_device(self) -> Optional[int]:
        """Get the currently selected output device index."""
        return self._current_output_device
    
    def set_input_device(self, device_index: Optional[int]) -> None:
        """Set the input device. Also resets output device if incompatible."""
        was_running = self._running
        if was_running:
            self.stop()
        
        self._current_input_device = device_index
        
        # Check if current output device is still compatible
        if device_index is not None and self._current_output_device is not None:
            compatible_outputs = self.get_output_devices(for_input_device=device_index)
            compatible_indices = [d['index'] for d in compatible_outputs]
            if self._current_output_device not in compatible_indices:
                # Reset to first compatible output or None
                self._current_output_device = compatible_indices[0] if compatible_indices else None
        
        if was_running:
            self.start()
    
    def set_output_device(self, device_index: Optional[int]) -> None:
        """Set the output device."""
        was_running = self._running
        if was_running:
            self.stop()
        
        self._current_output_device = device_index
        
        if was_running:
            self.start()
    
    def set_level_callback(self, callback: Callable[[float, float], None]) -> None:
        """Set callback for level meter updates."""
        self._level_callback = callback
    
    def _audio_callback(self, indata: np.ndarray, outdata: np.ndarray,
                        frames: int, time_info, status) -> None:
        """
        Audio processing callback - called by sounddevice for each buffer.
        
        This runs in a separate thread and must be fast!
        """
        # Detailed status reporting
        if status:
            status_str = str(status)
            if 'input overflow' in status_str.lower():
                print(f"WARNING: Audio input overflow (likely USB or CPU overload)")
            elif 'output underflow' in status_str.lower():
                print(f"WARNING: Audio output underflow (processing too slow or buffer too small)")
            else:
                print(f"Audio status: {status}")
        
        with self._lock:
            try:
                # Convert input to mono float32
                if indata.ndim > 1 and indata.shape[1] > 0:
                    input_mono = indata[:, 0].astype(np.float32)
                else:
                    input_mono = indata.flatten().astype(np.float32)
                
                # Calculate input level (RMS)
                self._input_level = float(np.sqrt(np.mean(input_mono ** 2)))
                
                # Process through graph
                output_mono = self.graph.process(input_mono, self.sample_rate)
                
                # Ensure output is within valid range
                output_mono = np.clip(output_mono, -1.0, 1.0)
                
                # Calculate output level (RMS)
                self._output_level = float(np.sqrt(np.mean(output_mono ** 2)))
                
                # Write to output - handle various channel configurations
                if outdata.ndim == 1:
                    # 1D output array
                    outdata[:] = output_mono[:len(outdata)]
                elif outdata.shape[1] == 1:
                    # Mono output
                    outdata[:, 0] = output_mono
                elif outdata.shape[1] >= 2:
                    # Stereo or more - copy mono to all channels
                    for ch in range(outdata.shape[1]):
                        outdata[:, ch] = output_mono
                else:
                    outdata.fill(0)
                
            except Exception as e:
                print(f"Audio processing error: {e}")
                outdata.fill(0)
        
        # Notify level callback (non-blocking)
        if self._level_callback:
            try:
                self._level_callback(self._input_level, self._output_level)
            except Exception:
                pass
    
    def start(self) -> bool:
        """
        Start audio processing.
        
        Returns:
            True if started successfully
        """
        if self._running:
            return True
        
        # If no devices selected, use defaults
        input_device = self._current_input_device
        output_device = self._current_output_device
        
        # Get channel counts
        input_channels = 1
        output_channels = 2  # Default to stereo output
        
        try:
            if input_device is not None:
                input_info = sd.query_devices(input_device)
                input_channels = min(input_info['max_input_channels'], 1)  # We only need mono
            
            if output_device is not None:
                output_info = sd.query_devices(output_device)
                output_channels = min(output_info['max_output_channels'], 2)  # Up to stereo
        except Exception as e:
            print(f"Error querying device info: {e}")
        
        try:
            self._stream = sd.Stream(
                device=(input_device, output_device),
                samplerate=self.sample_rate,
                blocksize=self.buffer_size,
                channels=(input_channels, output_channels),
                dtype=np.float32,
                callback=self._audio_callback,
                latency='low'
            )
            self._stream.start()
            self._running = True
            return True
            
        except Exception as e:
            print(f"Error starting audio: {e}")
            return False
    
    def stop(self) -> None:
        """Stop audio processing."""
        if self._stream:
            try:
                self._stream.stop()
                self._stream.close()
            except Exception as e:
                print(f"Error stopping audio: {e}")
            finally:
                self._stream = None
                self._running = False
    
    def is_running(self) -> bool:
        """Check if audio is currently processing."""
        return self._running
    
    def get_levels(self) -> Tuple[float, float]:
        """Get current input and output levels."""
        return self._input_level, self._output_level
    
    def get_latency(self) -> float:
        """Get estimated latency in milliseconds."""
        return (self.buffer_size / self.sample_rate) * 1000 * 2  # Input + output
    
    def __del__(self):
        """Cleanup on destruction."""
        self.stop()
