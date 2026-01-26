## Context

This roadmap assumes:

* A basic MVP already exists (real-time audio in, node graph, audio out).
* The core identity is **real-time, node-based voice transformation**, the system should be flexible for any voice-changing effect.
* Nodes are added when they are conceptually important, broadly useful, or reasonably implementable.

The roadmap below is reordered for dependency clarity, learning curve, and payoff.

---

## Phase 1: Core DSP Building Blocks (Voice-Critical)

These nodes enable the majority of recognizable synthetic voice effects while remaining broadly useful.

### Audio Nodes

* **Compressor**
  Parameters: threshold, ratio, attack, release, makeup gain
  Rationale: foundational loudness control; required for intelligibility.

* **Parametric EQ (2–4 bands)**
  Parameters per band: frequency, Q, gain
  Rationale: covers filters and tonal shaping without requiring full curve editing.

* **Audio Math Nodes**

  * Add (Mix)
  * Multiply (VCA / modulation)
  * (Optional later) Subtract
    Rationale: enables layering, modulation, and routing logic.

* **Delay (Short, ms-scale)**
  Parameters: time, feedback, mix
  Rationale: essential for doubling, combing, metallic or processed timbre.

* **Saturation / Clipper (Combined initially)**
  Parameters: drive, soft/hard mode
  Rationale: adds synthetic edge, warmth, or harmonic coloration.

---

## Phase 2: Control-Rate & Reactivity (Foundational Identity)

Allows effects to respond dynamically to audio or other signals.

### Control Extraction

* **Envelope Follower (Amplitude)**
  Parameters: attack, release
  Output: control signal

* **Smoothing / Low-Pass (Control-only)**
  Parameters: smoothing time
  Rationale: stabilizes modulation and avoids jitter.

### Control Generation

* **Constant (Control Value)**

* **Waveform Generator (LFO)**
  Modes: sine, square, triangle, saw, noise
  Parameters: frequency, amplitude, phase

### Control Utility

* **Mapping / Range Mapper**
  Input range → output range, curve optional
  Rationale: connects control signals to meaningful parameters.

* **Math (Control-Rate)**
  Add / multiply control signals.

> At this phase, nodes may modulate parameters of other nodes.

---

## Phase 3: Voice Character & Degradation

Adds recognizable traits without restricting style.

* **Bit Depth Reduction**
  Parameters: bits

* **Sample Rate Reduction**
  Parameters: rate

* **Spectral Tilt**
  Parameters: tilt amount

* **Limiter (Standalone)**
  Parameters: ceiling, release

---

## Phase 4: Routing, Visualization & Graph UX

Focused on usability, scalability, and day-to-day graph work.

* **Multiple Inputs**

  * Microphone
  * System audio (single mixed stream initially)

* **Multiple Outputs**

  * Monitoring output
  * Virtual microphone

* **Optional Per-Node Visualization**

  * RMS meter or waveform preview (non-realtime acceptable)

* **Node Group / Black Box**

  * Allows grouping multiple nodes into a single collapsible unit
  * Behaves like a single node with defined inputs and outputs
  * Inspired by integrated circuits in logic simulators
  * Saveable Node Groups for reuse in other projects

* **Blender-Style Graph QoL**

  * Dragging a connection onto an occupied socket replaces the existing connection
  * Click-and-drag rerouting of existing connections
  * Box select, multi-select, duplicate nodes
  * Node add menu organized into categories/folders (DSP, Control, Routing, Utility, etc.)
  * Searchable node add menu

* **Graphic / Curve EQ (Manual)**
    Parameters: editable frequency–amplitude curve (no modulation inputs initially)
    Rationale: advanced tonal sculpting and corrective EQ; intentionally manual-only to avoid complexity creep and performance risk.

---

## Phase 5: Interaction & Performance

Adds expressiveness without breaking core DSP.

* **Hardware Control Binding**
  Knobs, sliders, buttons → control signals

* **Keybinding Support**

---

## Phase 6: Soundboard & Sample-Based Extensions (Separate Subsystem)

Explicitly not part of core DSP graph, but interoperable.

* Sample playback nodes
* Sample & hold / freeze
* Loop while held
* Phrase stacking / overlapping playback

---

## Phase 7: Advanced UX & Graph Scaling

* Node descriptions & tooltips
* Per-node inline help/examples
* Graph navigation aids (frame nodes, bookmarks)
* Performance-aware visualization toggles

---

## Phase 8: Extensibility

* Plugin/modding API
* External DSP nodes

---

## Implementation Notes

* C/C++ migration is an implementation decision, not a roadmap phase.
* Prefer simple, well-understood DSP blocks over ambitious "smart" nodes.
* Aim for flexibility: the system should support a wide variety of voice-changing effects
* If a feature can be built from existing nodes, it probably shouldn’t be its own node yet.

---

## Phase 9: Polish, Redundancy Reduction, and Advanced QoL

This phase collects ideas discovered during hands-on use, beta testing, and conceptual cleanup. Items here may be backported into earlier phases as needed.

### Graph Semantics & Typing

* **Soft typing for sockets** (audio vs control)

  * Audio → control coercion allowed (with explicit indication)
  * Control → audio disallowed by default
  * Visual gradient on wires when coercion occurs (Blender-style)

### Visual Feedback

* **Per-node signal preview (scope)**

  * Small waveform / RMS-style display showing what the signal would look like if this node were the output
  * Non-realtime or decimated rendering acceptable

* **Mapping Node Curve Editor (Color-Ramp–like UI)**

  * Visual input→output curve
  * Editable points, interpolation modes
  * Replaces purely numeric range-mapping where appropriate

### Node Simplification & Redundancy Cleanup

* Remove explicit **Gain** node (use Multiply)
* Fold **Echo / Reverb** into Delay variants where possible
* Clarify overlap between:

  * Envelope Follower vs amplitude + smoothing
  * Filter vs EQ (prefer EQ as the general primitive)

### Inputs & Test Signals

* **Multiple audio inputs**

  * File-based playback (for testing, layering, or effects)

* **Noise / Interference generator**

  * White, pink, crackle, or simple static

### Stability & Artifact Mitigation

* Explicit handling for:

  * Zipper noise
  * Clicks/pops on parameter changes or connection edits

### UX Improvements

* Wire colors and socket shapes clearly indicating signal type
* Clear warnings or indicators when coercion or lossy operations occur

---

## Phase 10: Nice-to-Have / Experimental

* Advanced modulation routing (macros / meta-controls)
* More detailed spectral visualizations
* Optional control-rate upsampling (explicit, opt-in, "you know what you’re doing" feature)
