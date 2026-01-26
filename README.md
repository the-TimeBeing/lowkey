# Lowkey - Node-Based Voice Processor

A local, real-time, node-based audio processing application for live voice manipulation. Build audio processing chains by dragging and connecting modular DSP nodes — similar to Blender's shader editor, but for audio.

![Python](https://img.shields.io/badge/python-3.10+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

## Features

- **Visual Node Editor** — Drag and connect audio processing nodes on an infinite canvas
- **Real-time Processing** — Hear changes immediately as you adjust parameters
- **Low Latency** — ~23ms round-trip latency for conversational use
- **Save/Load** — Persist your processing graphs as JSON files

### Audio Nodes

| Node | Description |
|------|-------------|
| **Input** | Audio source (microphone or test signals) |
| **Output** | Audio destination (speakers/headphones) |
| **Gain** | Volume control with mute option |
| **Compressor** | Dynamic range control with threshold, ratio, attack, release |
| **Parametric EQ** | 2–4 bands of peaking filters for tone shaping |
| **Low-Pass Filter** | Remove high frequencies with adjustable cutoff and resonance |
| **Delay** | Echo/doubling effect with feedback and mix |
| **Saturation** | Smooth harmonic warmth via soft clipping |
| **Distortion** | Harsh nonlinear distortion (soft, hard, or foldback) |
| **Pitch Shift** | Shift pitch up or down by semitones |
| **Mix / Add** | Combine multiple audio signals |
| **Multiply / VCA** | Scale amplitude (preparation for future modulation) |

### Control Nodes (Phase 2 - Parameter Modulation)

| Node | Description |
|------|-------------|
| **Constant** | Static control value for reference and testing |
| **LFO** | Low-frequency oscillator (sine/triangle/square/sawtooth) for parameter sweeps |
| **Envelope Follower** | Tracks audio amplitude and outputs control signal for dynamics-based modulation |
| **Smoother** | Exponential ramping to smooth abrupt control value changes |
| **Mapper** | Remaps control signal ranges (e.g., 0–1 → 100–200 Hz) |
| **Control Math** | Basic arithmetic (add, multiply, subtract, divide) on control signals |

*Control nodes output control-rate values (one per buffer) for modulating audio parameters. See [NODE_GUIDE.md](NODE_GUIDE.md) for detailed examples.*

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

## Tech Stack

- **[DearPyGui](https://github.com/hoffstadt/DearPyGui)** — GPU-accelerated UI with built-in node editor
- **[sounddevice](https://python-sounddevice.readthedocs.io/)** — Low-latency audio I/O via PortAudio
- **[NumPy](https://numpy.org/)** — Audio buffer processing
- **[SciPy](https://scipy.org/)** — Signal processing (filters)

## License

MIT License — see [LICENSE](LICENSE) for details.

## Contributing

Contributions welcome! Feel free to open issues or submit pull requests.
