# Lowkey - Node-Based Voice Processor

A local, real-time, node-based audio processing application for live voice manipulation. Build audio processing chains by dragging and connecting modular DSP nodes — similar to Blender's shader editor, but for audio.

![Python](https://img.shields.io/badge/python-3.10+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

## Features

- **Visual Node Editor** — Drag and connect audio processing nodes on an infinite canvas
- **Real-time Processing** — Hear changes immediately as you adjust parameters
- **Low Latency** — ~23ms round-trip latency for conversational use
- **Per-Node Visualization** — See real-time waveforms on each audio node
- **Graph Macros** — Save and quickly switch between different processing setups
- **Virtual Microphone Output** — Route processed audio to virtual devices for Discord/Skype
- **Save/Load** — Persist your processing graphs as JSON files

### Audio Nodes

| Node | Description |
|------|-------------|
| **Input** | Audio source (microphone or test signals) |
| **Output** | Audio destination (speakers/headphones or virtual devices) |
| **Gain** | Volume control with mute option |
| **Compressor** | Dynamic range control with threshold, ratio, attack, release |
| **Parametric EQ** | 2–4 bands of peaking filters for tone shaping |
| **Low-Pass Filter** | Remove high frequencies with adjustable cutoff and resonance |
| **Delay** | Echo/doubling effect with feedback and mix |
| **Saturation** | Smooth harmonic warmth via soft clipping |
| **Distortion** | Harsh nonlinear distortion (soft, hard, or foldback) |
| **Pitch Shift** | Shift pitch up or down by semitones |
| **Mix / Add** | Combine multiple audio signals |
| **Multiply / VCA** | Scale amplitude with modulation support |
| **Bit Depth Reduction** | Lo-fi effects with quantization noise |
| **Sample Rate Reduction** | Downsampling with aliasing artifacts |
| **Spectral Tilt** | Frequency response tilting (brightness/warmth) |
| **Limiter** | Peak limiting for consistent levels |

### Control Nodes (Parameter Modulation)

| Node | Description |
|------|-------------|
| **Constant** | Static control value for reference and testing |
| **LFO** | Low-frequency oscillator (sine/triangle/square/sawtooth) for parameter sweeps |
| **Envelope Follower** | Tracks audio amplitude and outputs control signal for dynamics-based modulation |
| **Smoother** | Exponential ramping to smooth abrupt control value changes |
| **Mapper** | Remaps control signal ranges (e.g., 0–1 → 100–200 Hz) |
| **Control Math** | Basic arithmetic (add, multiply, subtract, divide) on control signals |

*Control nodes output control-rate values for modulating audio parameters. Connect control outputs to parameter inputs (small circles on audio nodes).* 

## Requirements

- Python 3.10 or higher
- Windows 10/11 (primary), macOS, or Linux
- Audio input device (microphone)
- Audio output device (speakers/headphones)

## Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/the-TimeBeing/lowkey.git
   cd lowkey
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

## Usage

1. **Run the application**
   ```bash
   python -m src.main
   ```

2. **Set up audio devices**
   - Click the **Input** node in the left panel to add it
   - Select your microphone in the Inspector (right panel)
   - Click the **Output** node to add it
   - Select your speakers/headphones in the Inspector
   - *Note: Choose devices from the same audio API (e.g., both "Windows WASAPI") for compatibility*

3. **Build your processing chain**
   - Add effect nodes from the left panel (Gain, Distortion, Filter, Pitch Shift)
   - Connect nodes by dragging from **Audio Out** to **Audio In**
   - Click a node to adjust its parameters in the Inspector

4. **Start processing**
   - Click **Start** in the control panel
   - Adjust parameters in real-time and hear the changes

5. **Delete connections**
   - Click on a connection line to select it
   - Press **Delete** key to remove it

## Controls

| Action | How |
|--------|-----|
| Add node | Click button in Node Palette |
| Connect nodes | Drag from output port to input port |
| Select node | Click on node |
| Delete connection | Click connection, press Delete |
| Pan canvas | Middle mouse drag |
| Zoom | Mouse wheel |

## Virtual Microphone Output

Lowkey can route processed audio to virtual microphone devices for use in Discord, Skype, Zoom, and other applications:

### Requirements
- **VB-Audio Virtual Cable** (free virtual audio device driver)
  - Download from: https://vb-audio.com/Cable/
  - Install and restart your computer

### Discord/Skype Integration Setup

1. **Install VB-Audio Virtual Cable**
   - Download and install from the link above
   - Restart your computer after installation

2. **Set up routing in Lowkey**:
   - Add an **Output** node to your graph
   - In the Inspector, select "CABLE Input (VB-Audio Virtual Cable)" as the output device
   - Start processing — your voice will now be processed through Lowkey

3. **Configure Discord/Skype**:
   - Open Discord/Skype voice settings
   - Select "CABLE Output (VB-Audio Virtual Cable)" as your microphone input
   - Test your voice — it should now have your Lowkey effects applied

4. **Quick toggle effects**:
   - Use **Macros → Bypass** to instantly toggle between processed and unprocessed audio
   - Save different voice styles as macros for quick switching

### Device Selection Tips
- Look for devices with "CABLE" in the name after installing VB-Audio Virtual Cable
- Choose devices from the same audio API for best compatibility
- Test with the built-in **Test Signal** in the Input node first

*Note: Virtual devices appear as both input and output devices. Use "CABLE Input" as the **output** in Lowkey and "CABLE Output" as the **input** in your communication app.*

## Graph Macros

Quickly switch between different processing setups using saved graphs as macros:

1. **Save a graph as a macro**:
   - Build and save your processing chain (File → Save)
   - Go to **Macros → Assign Macro**
   - Choose a slot (1-9) and select your saved graph file

2. **Load a macro**:
   - **Macros → Load Macro Slot** → Select slot number
   - Or use keyboard shortcuts: **Ctrl+1** through **Ctrl+9**

3. **Bypass processing**:
   - **Macros → Bypass** — Routes audio directly from input to output
   - Useful for comparing processed vs. unprocessed audio

*Macros use your existing saved graphs, so any changes you make to the graph file will be reflected when loading the macro.*

## Saving & Loading

- **File → Save** — Save your graph to a JSON file
- **File → Open** — Load a previously saved graph
- **File → New** — Clear the current graph

## Project Structure

```
lowkey/
├── src/
│   ├── main.py              # Application entry point
│   ├── audio/
│   │   ├── engine.py        # Real-time audio I/O
│   │   └── nodes/           # DSP node implementations
│   ├── graph/
│   │   └── graph.py         # Node graph management
│   └── ui/
│       └── app.py           # DearPyGui interface
├── macros/                  # Saved graph macros and bypass config
├── tests/                   # Unit tests
├── requirements.txt
└── README.md
```

## Running Tests

```bash
pytest tests/ -v
```

## Troubleshooting

### "Illegal combination of I/O devices"
Select input and output devices from the same audio API. Look for devices with matching labels like "(Windows WASAPI)" or "(Windows DirectSound)".

### Audio crackling or dropouts
This can happen if your system is under heavy load. Close other applications or try different audio devices.

### No audio devices found
Make sure your microphone and speakers are connected and enabled in Windows Sound settings.

### Virtual microphone not working
- Ensure you've installed a virtual audio device (VB-Audio Virtual Cable recommended)
- Select the virtual device as the **output** in Lowkey's Output node
- In your communication app (Discord, etc.), select the virtual device as the **input**
- Test with Lowkey's built-in test signal first

### Macro loading issues
- Ensure your saved graph files (.json) are valid and contain the expected node structure
- Check that the macros directory exists and contains your assigned macro files

## Tech Stack

- **[DearPyGui](https://github.com/hoffstadt/DearPyGui)** — GPU-accelerated UI with built-in node editor
- **[sounddevice](https://python-sounddevice.readthedocs.io/)** — Low-latency audio I/O via PortAudio
- **[NumPy](https://numpy.org/)** — Audio buffer processing
- **[SciPy](https://scipy.org/)** — Signal processing (filters)

## License

MIT License — see [LICENSE](LICENSE) for details.

## Contributing

Contributions welcome! Feel free to open issues or submit pull requests.
