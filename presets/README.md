# Presets Directory

This directory contains saved graph configurations (presets) for Lowkey. Presets allow you to quickly switch between different audio processing setups.

## Available Presets

- `bypass.json` - Simple pass-through with no effects (for disabling voice changer)
- `voice_changer_demo.json` - Example voice changer with pitch shift and delay effects

## Using Presets

### From the UI
- **Menu > Presets > Load Preset...** - Load any preset file
- **Menu > Presets > Save Preset...** - Save current graph as a preset
- **Menu > Presets > Load Slot X** - Quick load from preset slots 1-5
- **Menu > Presets > Save to Slot X** - Quick save to preset slots 1-5
- **Control Panel > Bypass** - Quick switch to bypass preset

### File Format
Presets are stored as JSON files containing:
- `nodes`: Array of node configurations with type, id, position, and parameters
- `connections`: Array of connections between nodes

## Creating Custom Presets

1. Build your desired audio graph in Lowkey
2. Use **Menu > Presets > Save Preset...** to save it
3. The preset will be saved as a `.json` file that can be shared or loaded later

## Virtual Microphone Setup

For using Lowkey with Discord, Zoom, or other applications:

1. Install a virtual audio device like [VB-Audio Virtual Cable](https://vb-audio.com/Cable/)
2. In Lowkey, select the Output node
3. In the Inspector panel, select your virtual audio device as the output
4. In Discord/Zoom, select the same virtual device as your microphone input
5. Use presets to quickly switch between voice changer effects and bypass

## Tips

- Save your favorite configurations to the quick slots (1-5) for instant access
- The bypass preset is useful for quickly disabling effects during calls
- Presets preserve all node positions, connections, and parameter settings