# Node Reference Guide

This document describes each audio processing node in Lowkey, including its function, parameters, and sonic characteristics.

---

## Audio Input/Output Nodes

### Input Node
**Type:** `input`  
**Inputs:** None  
**Outputs:** 1 (Audio)  
**Singleton:** Yes (only one allowed)

**Description:**  
The entry point for audio into the processing graph. Captures audio from your selected microphone or generates test signals for prototyping.

**Parameters:**
- **Mode** (Choice: `microphone`, `sine`, `noise`)
  - `microphone`: Live input from your selected audio device
  - `sine`: Generates a test sine wave (useful for testing effects)
  - `noise`: White noise generator
- **Frequency** (Hz): Frequency of the sine wave (20–20000 Hz). Default: 440 Hz
- **Amplitude** (0–1): Volume of the test signal. Default: 0.1

**Audio Effect:**  
When in microphone mode, passes your audio unchanged. Test signal modes generate mathematically perfect waveforms for effect testing.

**Waveform Transformation:**
- Sine wave → Sine wave (unchanged in microphone mode)
- Square wave → Square wave (unchanged)
- Any input → Mathematically perfect waveform (in test modes)

---

### Output Node
**Type:** `output`  
**Inputs:** 1 (Audio)  
**Outputs:** None  
**Singleton:** Yes (only one allowed)

**Description:**  
The exit point for audio from the processing graph. Routes the processed audio to your speakers/headphones.

**Parameters:**
- **Master Volume** (dB): Overall output level. Default: 0 dB (–60 to +24 dB)
- **Clip Prevention** (Boolean): When enabled, soft-clips the signal to prevent digital clipping. Default: On

**Audio Effect:**  
Scales the audio amplitude and optionally prevents clipping via soft saturation (tanh). No sonic coloration when clipping is disabled.

**Waveform Transformation:**
- Sine wave → Sine wave (attenuated by volume, possibly soft-clipped)
- Square wave → Square wave (attenuated, soft edges if clipping active)
- Any waveform → Same shape at lower amplitude (clipping prevents extreme peaks)

---

## Dynamics & Compression

### Compressor
**Type:** `compressor`  
**Inputs:** 1 (Audio)  
**Outputs:** 1 (Audio)  
**Singleton:** No

**Description:**  
Reduces the dynamic range of audio by attenuating loud peaks. Essential for intelligibility in voice processing and loudness control.

**Parameters:**
- **Threshold** (dB): Level above which compression begins. Default: –24 dB (–100 to 0 dB)
- **Ratio** (1:1 to 50:1): Compression amount. 4:1 means for every 4 dB over threshold, only 1 dB passes through. Default: 4:1
- **Attack** (ms): How quickly the compressor responds to peaks. Faster = less transient "pop." Default: 10 ms (0.1–1000 ms)
- **Release** (ms): How quickly the compressor lets go after a peak subsides. Default: 100 ms (1–3000 ms)
- **Makeup Gain** (dB): Boost applied after compression to restore overall loudness. Default: 0 dB (–24 to +24 dB)
- **Enabled** (Boolean): Toggle compression on/off. Default: On

**Audio Effect:**  
Peaks are reduced; sustained quiet parts remain untouched. Fast attack smooths out vocal plosives; fast release adds "pumping" for electronic/robotic effect. Makeup gain compensates for loss of perceived volume.

**Typical Settings:**
- **Smooth vocals:** Ratio 3–4:1, attack 20–50 ms, release 200–400 ms
- **Control peaks:** Ratio 6–8:1, attack 5 ms, release 100 ms
- **Pumping/Electronic:** Ratio 8–16:1, attack 2 ms, release 50 ms

**Waveform Transformation:**
- Sine wave → Sine wave (peaks reduced, envelope flattened)
- Square wave → Square wave (amplitude clamped at threshold)
- Complex waveform → Same shape with peaks "squashed" toward threshold

---

## Filtering & EQ

### Low-Pass Filter
**Type:** `lowpass`  
**Inputs:** 1 (Audio)  
**Outputs:** 1 (Audio)  
**Singleton:** No

**Description:**  
Removes high frequencies above a cutoff point. Creates warm, duller tones or removes harshness.

**Parameters:**
- **Cutoff** (Hz): Frequency where roll-off begins. Default: 2000 Hz (20–20000 Hz)
- **Resonance** (Q): Peak boost at the cutoff frequency. Higher values create a sharper "peak." Default: 0.707 (0.1–10)

**Audio Effect:**  
Frequencies below cutoff are passed; frequencies above are progressively attenuated. A resonance peak at the cutoff can add "warmth" or a vocal "formant" character. Very high resonance approaches self-oscillation.

**Typical Settings:**
- **Warm/dark vocal:** Cutoff 3000–5000 Hz, Q 0.707
- **Dull/telephone effect:** Cutoff 1000 Hz, Q 0.707
- **Formant peak:** Cutoff 2500 Hz, Q 3–5

**Waveform Transformation:**
- Sine wave → Sine wave (volume reduced if above cutoff)
- Square wave → Rounded wave (edges smoothed, harmonics removed)
- Complex waveform → Smooth, blurred version (high frequencies removed)

---

### Parametric EQ
**Type:** `parametric_eq`  
**Inputs:** 1 (Audio)  
**Outputs:** 1 (Audio)  
**Singleton:** No

**Description:**  
Applies up to 4 independent peaking filters to shape the tone. Each band can boost or cut a specific frequency range.

**Parameters:**
- **Num Bands** (2–4): Number of active EQ bands. Default: 2
- **For each band (0–3):**
  - **Band X Enabled** (Boolean): Toggle band on/off
  - **Band X Frequency** (Hz): Center frequency. Default: 1000 Hz × (band+1)
  - **Band X Q**: Width of the frequency peak. Higher = narrower. Default: 1.0 (0.1–10)
  - **Band X Gain** (dB): Boost (+) or cut (–). Default: 0 dB (–24 to +24 dB)

**Audio Effect:**  
Each band boosts or cuts energy around a frequency. Low Q affects a wide range; high Q is surgical. Positive gain brightens/thickens; negative gain removes harshness.

**Typical Settings:**
- **Add presence/brightness:** Band at 3–5 kHz, +3–6 dB
- **Remove muddiness:** Band at 200–300 Hz, –3–6 dB
- **Enhance warmth:** Band at 100–200 Hz, +2–4 dB

**Waveform Transformation:**
- Sine wave → Sine wave (possibly boosted or reduced depending on band)
- Square wave → Square wave (harmonics at EQ frequencies boosted or cut)
- Complex waveform → Same shape with specific frequencies emphasized/diminished

---

## Time-Based Effects

### Delay
**Type:** `delay`  
**Inputs:** 1 (Audio)  
**Outputs:** 1 (Audio)  
**Singleton:** No

**Description:**  
Repeats the input after a specified time, with optional feedback for multiple repeats. Creates echo, doubling, or metallic effects.

**Parameters:**
- **Time (ms)**: Delay duration in milliseconds. Default: 250 ms (1–2000 ms)
- **Feedback** (0–0.99): Amount of delayed signal fed back into the input. Higher = more repeats. Default: 0.5
- **Mix** (0–1): Blend of dry (original) and wet (delayed) signal. 0 = all dry, 1 = all wet. Default: 0.5

**Audio Effect:**  
Short delays (< 50 ms) create doubling/chorus without distinct echoes. Longer delays create rhythmic echoes. High feedback creates runaway repeats; low feedback produces a single or few decays.

**Typical Settings:**
- **Doubling/widening:** Time 10–30 ms, feedback 0, mix 0.3–0.5
- **Slap echo:** Time 150–300 ms, feedback 0.2–0.4, mix 0.3–0.5
- **Infinite repeats:** Time 500 ms, feedback 0.7+, mix 0.5 (use with caution!)

**Waveform Transformation:**
- Sine wave → Sine wave + delayed copies (creates phase shift and comb filtering)
- Square wave → Square wave (copies begin after delay, interference patterns possible)
- Any waveform → Original + echoes (time-smeared version)

---

## Saturation & Distortion

### Saturation
**Type:** `saturation`  
**Inputs:** 1 (Audio)  
**Outputs:** 1 (Audio)  
**Singleton:** No

**Description:**  
Adds smooth, harmonic warmth via soft clipping. Unlike harsh distortion, saturation emphasizes musical harmonics and cohesion.

**Parameters:**
- **Drive**: Amount of pre-saturation boost. Default: 1.0 (1–30)
- **Tone** (0–1): High-frequency character. 0 = duller, 1 = brighter. Default: 0.5
- **Output Level** (dB): Make-up gain after saturation. Default: 0 dB (–24 to +12 dB)

**Audio Effect:**  
Drive boosts the signal; it's then "soft-clipped" via tanh, adding harmonic coloration. Tone controls a gentle high-pass roll-off. Output level compensates for gain reduction.

**Typical Settings:**
- **Warmth:** Drive 1–3, tone 0.5–0.7, output 0 dB
- **Aggressive saturation:** Drive 5–10, tone 0.3, output –3 dB
- **Subtle polish:** Drive 1.5, tone 0.8, output 0 dB

**Waveform Transformation:**
- Sine wave → Sine wave (gentle compression, added harmonics)
- Square wave → Square wave (softer edges, subtle rounding)
- Complex waveform → Same shape (peaks gently compressed, added warmth)

---

### Distortion
**Type:** `distortion`  
**Inputs:** 1 (Audio)  
**Outputs:** 1 (Audio)  
**Singleton:** No

**Description:**  
Adds harsh nonlinear distortion via multiple modes: soft clipping (tanh), hard clipping (digital), or foldback (vintage synth-style).

**Parameters:**
- **Drive**: Input boost before distortion. Default: 1.0 (1–50)
- **Mix** (0–1): Dry/wet blend. 0 = all dry, 1 = all distorted. Default: 1.0
- **Type** (Choice: `soft_clip`, `hard_clip`, `foldback`)
  - `soft_clip`: Smooth saturation (musical)
  - `hard_clip`: Brick-wall clipping (digital/harsh)
  - `foldback`: Signal wraps back on itself (vintage synth character)
- **Output Gain** (dB): Make-up gain. Default: 0 dB (–24 to +12 dB)

**Audio Effect:**  
Transforms the waveform nonlinearly, adding harmonics. Soft clip is musical; hard clip is destructive; foldback is retro.

**Typical Settings:**
- **Edge/attitude:** Type soft_clip, drive 2–4, mix 0.3–0.7, output –3 dB
- **Heavy distortion:** Type hard_clip, drive 10, mix 1.0, output –6 dB
- **Vintage/lo-fi:** Type foldback, drive 5, mix 0.5

**Waveform Transformation:**
- Sine wave (soft_clip) → Sine with flattened peaks (smooth nonlinearity)
- Sine wave (hard_clip) → Clipped sine (flat tops, harsh edges)
- Sine wave (foldback) → Clipped sine wrapped back (sawtooth-like)
- Square wave → Heavily distorted (all modes add complex harmonics)

---

## Audio Mixing & Modulation

### Mix / Add
**Type:** `add`  
**Inputs:** 2+ (Audio)  
**Outputs:** 1 (Audio)  
**Singleton:** No

**Description:**  
Combines multiple audio signals into one. In a graph with multi-input support, routes audio from multiple sources to a single output.

**Parameters:**
- **Normalize** (Boolean): Prevent clipping by scaling the sum if it exceeds ±1. Default: On

**Audio Effect:**  
Sums inputs arithmetically. If normalized, the output is scaled to fit within the valid range (–1 to +1).

**Use Cases:**
- Mixing dry and wet parallel paths
- Combining multiple input sources
- Creating parallel compression chains

**Waveform Transformation:**
- Sine A + Sine B → Sum wave (same frequency: larger sine or beat pattern if frequencies differ)
- Square A + Square B → Richer waveform (harmonics combine)
- Any + Any → Combined waveform (sum of all input shapes)

---

### Multiply / VCA (Voltage-Controlled Amplifier)
**Type:** `multiply`  
**Inputs:** 1 (Audio)  
**Outputs:** 1 (Audio)  
**Singleton:** No

**Description:**  
Scales the amplitude of audio by a static gain or (in future versions with modulation) a control signal. Useful for dynamic level control.

**Parameters:**
- **Amount** (0–10): Multiplication factor. 1.0 = unity, 0.5 = half volume, 2.0 = double. Default: 1.0

**Audio Effect:**  
Multiplies every sample by the amount. Output is soft-clipped to prevent excessive peaks. Commonly used as a building block for amplitude modulation.

**Use Cases:**
- Volume control
- Preparation for later LFO/envelope modulation
- Parallel path level adjustment

**Waveform Transformation:**
- Sine wave → Sine wave (smaller amplitude, soft-clipped if output excessive)
- Square wave → Square wave (attenuated)
- Any waveform → Same shape at different volume

---

## Advanced Distortion & Degradation (Phase 3)

*(Not yet implemented. Planned features:)*

- **Bitcrush**: Reduces bit depth for lo-fi digital degradation
- **Sample Rate Reduction**: Lowers sample rate for digital "crunch"
- **Spectral Tilt**: Tilts the frequency balance up or down
- **Limiter**: Hard ceiling with fast release (distinct from Compressor)

---

## Control-Rate Nodes (Phase 2)

Control nodes operate at **control rate** (one value per buffer block, ~23 ms) rather than audio rate. They output scalar values (0–1 range) that can modulate audio-node parameters like cutoff frequency, filter resonance, compression ratio, delay time, etc.

### Constant
**Type:** `constant`  
**Inputs:** None  
**Outputs:** 1 (Control)  

**Description:**  
Outputs a fixed control value. Useful for testing, establishing a reference level, or as a static parameter source.

**Parameters:**
- **Value** (0–1): The constant output value. Default: 0.5

**Example Use Cases:**
- Set a compressor threshold as a constant, then modulate the ratio with an LFO
- Provide a fixed input to the Control Math node for arithmetic operations
- Test how an audio effect responds to a specific parameter value

---

### LFO (Low-Frequency Oscillator)
**Type:** `lfo`  
**Inputs:** None  
**Outputs:** 1 (Control)  

**Description:**  
Generates periodic control signals to create time-varying modulation. Common in synthesizers for creating evolving, dynamic effects.

**Parameters:**
- **Frequency** (0.01–50 Hz): Oscillation rate. Default: 1.0 Hz
- **Waveform** (Choice: `sine`, `triangle`, `square`, `sawtooth`): Wave shape
- **Amount** (0–1): Modulation depth. Default: 1.0
- **Offset** (0–1): DC bias. Default: 0.5

**Example Use Cases:**
- Modulate filter cutoff with a 0.5 Hz sine wave for "filter sweep"
- Modulate delay time with a 4 Hz triangle wave for rhythmic echo
- Gate reverb send with a square wave LFO for tempo-synced effects

---

### Smoother (Exponential Ramp)
**Type:** `smoother`  
**Inputs:** 1 (Control: target value)  
**Outputs:** 1 (Control: smoothed value)  

**Description:**  
Applies exponential smoothing to control values, creating gradual transitions instead of jumps. Prevents parameter discontinuities that cause clicks or zipper noise.

**Parameters:**
- **Time (ms)** (1–5000): Ramp duration. Longer = smoother. Default: 100 ms
- **Input** (0–1): Target control value to ramp toward. Default: 0.0

**Example Use Cases:**
- Smooth abrupt parameter changes from the UI (eliminates zips/clicks)
- Ramp up effect mix from 0 to 1 over 500 ms when toggling it on
- Create a gradual fade-in of reverb over 2 seconds
- Smooth envelope follower output to reduce jitter

---

### Mapper (Range Remapping)
**Type:** `mapper`  
**Inputs:** 1 (Control: source value)  
**Outputs:** 1 (Control: mapped value)  

**Description:**  
Remaps a control signal from one range to another. Essential for adapting normalized (0–1) control signals to parameter-specific ranges.

**Parameters:**
- **Input** (±1000): The source control value to remap. Default: 0.0
- **Input Min** (±1000): Lower bound of input range. Default: 0.0
- **Input Max** (±1000): Upper bound of input range. Default: 1.0
- **Output Min** (±1000): Lower bound of output range. Default: 0.0
- **Output Max** (±1000): Upper bound of output range. Default: 1.0

**Example Use Cases:**
- LFO (0–1) → 100–8000 Hz filter cutoff
- Envelope follower (0–1) → 2:1–16:1 compression ratio
- Smoother (0–1) → 10–500 ms delay time
- Control math result → –12 to +12 semitones pitch

---

### Envelope Follower
**Type:** `envelope_follower`  
**Inputs:** 1 (Audio: signal to track)  
**Outputs:** 1 (Control: amplitude envelope)  

**Description:**  
Extracts the amplitude envelope from an audio signal and outputs it as a control signal. Enables dynamics-responsive effects like sidechain filtering, envelope-driven reverb, or amplitude-to-pitch modulation.

**Parameters:**
- **Attack (ms)** (0.1–1000): How quickly the envelope responds to peaks. Default: 10 ms
- **Release (ms)** (0.1–5000): How quickly the envelope decays during silence. Default: 100 ms

**Example Use Cases:**
- Ducking reverb: Envelope follower (vocals) → Reverb mix (reduced when vocals loud)
- Sidechain filter: Envelope follower (kick) → Low-pass cutoff (opens on kick, closes between)
- Amplitude-driven effects: Envelope follower → Pitch Shift (louder = higher pitch)

---

### Control Math
**Type:** `control_math`  
**Inputs:** 2 (Control: inputs A and B)  
**Outputs:** 1 (Control: result)  

**Description:**  
Performs basic arithmetic operations on two control signals. Enables complex modulation by combining multiple sources.

**Parameters:**
- **Input A** (±10): First operand. Default: 0.0
- **Input B** (±10): Second operand. Default: 0.0
- **Operation** (Choice: `add`, `multiply`, `subtract`, `divide`): Math operation
- **Output Min** (±10): Clamp lower bound. Default: 0.0
- **Output Max** (±10): Clamp upper bound. Default: 1.0

**Example Use Cases:**
- Amplitude modulation: LFO × (Envelope + offset)
- Stacking LFOs: LFO1 + LFO2 for complex beating
- Conditional modulation: (LFO > threshold) × effect send

---

## Tips for Voice Processing

1. **Compression first:** Add a compressor early in the chain to even out dynamics.
2. **EQ subtractively:** Start by cutting problem frequencies rather than boosting.
3. **Saturation for glue:** Add subtle saturation (~1.5 drive) to unify disparate effects.
4. **Delay for space:** A 40–80 ms delay at low mix (0.2–0.3) adds width without obvious echo.
5. **Avoid clipping:** Keep the output node's clip prevention enabled; use makeup gain to compensate.
6. **Less is more:** Each effect should serve a purpose. Over-processing sounds unnatural.
7. **Modulate subtly:** Use small LFO amounts (0.1–0.3) and slow rates (0.1–0.5 Hz) for natural modulation.
8. **Smooth transitions:** Use the Smoother node before important parameter changes to avoid clicks.

---

## Saving & Loading Presets

*(Coming in Phase 4: UX enhancements)*

Currently, entire graphs are saved/loaded via File → Save/Open. Per-node preset libraries are planned.
