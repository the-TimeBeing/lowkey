# TODO — Lowkey Development Tracker

## Current Phase — Phase 1 & 2 Implementations (Complete)

### Phase 1 & 2 Limitations & Improvements

#### High Priority
- [x] **Multiply Node: Implement Second Input Modulation**
  - **File:** [src/audio/nodes/multiply_node.py](src/audio/nodes/multiply_node.py)
  - **Status:** ✅ COMPLETED - Now supports modulation input for true VCA functionality
  - **Implementation:** Modified to accept separate audio and control inputs, with backward compatibility

- [x] **Add Node: True Multi-Input Mixing**
  - **File:** [src/audio/nodes/add_node.py](src/audio/nodes/add_node.py)
  - **Status:** ✅ COMPLETED - Now properly sums separate input signals instead of relying on graph-level mixing
  - **Implementation:** Modified to handle list of input buffers and sum them individually

- [x] **Compressor Node: Soft Knee Implementation**
  - **File:** [src/audio/nodes/compressor_node.py](src/audio/nodes/compressor_node.py)
  - **Status:** ✅ COMPLETED - Added knee_db parameter and soft knee compression algorithm
  - **Implementation:** Smooth transition in knee region, configurable knee width (0 = hard knee)

#### Medium Priority
- [x] **Control Graph Integration**
  - **Details:** Ensure control nodes properly integrate with audio parameter modulation in real time
  - **Example:** LFO → Mapper → Parameter input should smoothly modulate audio node parameters
  - **Impact:** Full dynamic control of effects
  - **Status:** ✅ COMPLETED - Implemented modulation framework in AudioNode base class, updated graph processing for control nodes, enhanced UI for parameter connections
  - **Files:** [src/audio/nodes/base.py](src/audio/nodes/base.py), [src/graph/graph.py](src/graph/graph.py), [src/ui/app.py](src/ui/app.py)

- [ ] **Anti-Aliasing for Parameter Changes**
  - **File:** [src/audio/nodes/](src/audio/nodes/)
  - **Details:** Some nodes (e.g., pitch shift, filters) may need anti-aliasing for extreme parameter changes to avoid artifacts
  - **Impact:** Higher audio quality under aggressive modulation

---

## Phase 3 — Voice Character & Degradation (Complete)

- [x] **Bit Depth Reduction Node**
  - **Rationale:** Lo-fi voice effects, retro aesthetic
  - **Parameters:** bits (4-16)
  - **Status:** ✅ COMPLETED - Implemented quantization-based bit crushing with configurable bit depth

- [x] **Sample Rate Reduction Node**
  - **Rationale:** Downsampling for lo-fi and glitch effects
  - **Parameters:** target_rate (1000-44100 Hz)
  - **Status:** ✅ COMPLETED - Implemented downsampling with aliasing artifacts

- [x] **Spectral Tilt Node**
  - **Rationale:** Complex spectral shaping beyond EQ
  - **Parameters:** tilt_amount (-24 to +24 dB), center_freq (100-8000 Hz)
  - **Status:** ✅ COMPLETED - Implemented first-order shelving filter for frequency response tilting

- [x] **Standalone Limiter Node**
  - **Rationale:** Safety ceiling, independent of compressor
  - **Parameters:** ceiling (-20 to 0 dBFS), release (1-1000 ms)
  - **Status:** ✅ COMPLETED - Implemented peak limiting with envelope follower

---

## Phase 4 — Routing, Visualization & Graph UX (Partial)

### High Priority
- [x] **Per-Node Visualization (Scope/Waveform)**
  - **Details:** Small real-time or decimated signal preview on each node
  - **Scope:** Waveform display, RMS meter, spectrum preview
  - **Status:** ✅ COMPLETED - Added waveform plots to audio nodes showing real-time signal visualization

- [ ] **Multiple Audio Inputs**
  - [ ] Microphone input selection (already working)
  - [ ] System audio input (loopback/WASAPI Stereo Mix equivalent)
  - [ ] File-based audio playback input

- [x] **Virtual Microphone Output**
  - **Details:** Route processed audio to virtual device for use in Discord, Zoom, etc.
  - **Implementation:** Enhanced output device selection with virtual device guidance
  - **Status:** ✅ COMPLETED - Added UI guidance for selecting virtual audio devices as output

### Medium Priority
- [ ] **Node Groups / Black Box**
  - **Details:** Collapse multiple nodes into a single collapsible unit
  - **Scope:** Save/load node groups for reuse
  - **Inspiration:** Blender's node groups

- [ ] **Advanced Graph QoL**
  - [x] **Graph Presets / Macros**
    - **Details:** Save/load complete graph configurations for quick switching
    - **Implementation:** Menu system with file-based presets and quick slots
    - **Status:** ✅ COMPLETED - Added preset save/load with 5 quick slots and bypass button
  - [ ] Box select & multi-select nodes
  - [ ] Duplicate selected nodes
  - [ ] Undo/redo integration
  - [ ] Searchable node palette with categories
  - [ ] Click-and-drag rerouting of existing connections
  - [ ] Connection replacement (drag onto occupied socket)

- [ ] **Curve EQ (Visual Editor)**
  - **Details:** Manual frequency-amplitude curve editor (no modulation initially)
  - **Scope:** Point-based editing, interpolation modes
  - **Type:** Parameter node, not modulated

### Low Priority
- [ ] **UI Label Clarification**
  - **File:** [src/ui/app.py](src/ui/app.py)
  - **Details:** Clarify Add/Multiply node port labels:
    - Add: `"Signal A"`, `"Signal B"` (instead of generic "Audio In")
    - Multiply: `"Signal"`, `"Modulation"` (for future modulation support)

- [ ] **Text Input on Sliders**
  - **Details:** Allow numeric input alongside slider controls for precise parameter entry
  - **Impact:** Better UX for Phase 4+

---

## Phase 5 — Interaction & Performance (Not Started)

- [ ] **Hardware Control Binding**
  - **Scope:** Map MIDI controllers, knobs, sliders to parameters

- [ ] **Keybinding Support**
  - **Scope:** Keyboard shortcuts for parameter adjustment and menu navigation

---

## Phase 6 — Soundboard & Sample-Based Extensions (Not Started)

- [ ] **Sample Playback Nodes**
- [ ] **Sample & Hold / Freeze**
- [ ] **Loop While Held**
- [ ] **Phrase Stacking / Overlapping Playback**

---

## Phase 7 — Advanced UX & Graph Scaling (Not Started)

- [ ] **Node Descriptions & Tooltips**
- [ ] **Per-Node Inline Help/Examples**
- [ ] **Graph Navigation Aids** (frame nodes, bookmarks)
- [ ] **Performance-Aware Visualization Toggles**

---

## Phase 9 — Polish, Redundancy Reduction & Advanced QoL (Not Started)

### Graph Semantics & Typing
- [ ] **Soft Typing for Sockets**
  - Audio → control coercion allowed (with explicit indication)
  - Control → audio disallowed by default
  - Visual gradient on wires when coercion occurs (Blender-style)

### Visual Feedback
- [ ] **Per-Node Signal Preview (Scope)**
  - Small waveform / RMS-style display
  - Non-realtime or decimated rendering acceptable

- [ ] **Mapping Node Curve Editor**
  - Visual input→output curve
  - Editable points, interpolation modes (replaces numeric-only mapper)

### Node Simplification & Redundancy Cleanup
- [ ] **Evaluate Redundancy**
  - Gain node vs Multiply node?
  - Envelope Follower vs Amplitude + Smoother?
  - Filter vs EQ (prefer EQ as general primitive)?

### Inputs & Test Signals
- [ ] **Noise / Interference Generator**
  - White, pink, crackle, or simple static
  - Useful for testing effects

### Stability & Artifact Mitigation
- [ ] **Explicit Handling For Common Issues**
  - Zipper noise prevention
  - Click/pop mitigation on parameter changes
  - Connection edit artifact prevention

---

## Resolved Issues & Documentation

✓ See [CRITICAL_FIXES_ROUND2.md](CRITICAL_FIXES_ROUND2.md) for audio artifact fixes  
✓ See [FEEDBACK_RESOLUTION.md](FEEDBACK_RESOLUTION.md) for user feedback resolutions  
✓ See [ROADMAP.md](ROADMAP.md) for full phase breakdown  
✓ See [NODE_GUIDE.md](NODE_GUIDE.md) for node documentation

---

## Notes

- **Phases 1 & 2 are production-ready** — all core nodes implemented and tested
- **Phase 3** provides additional voice character effects (low priority for current release)
- **Phase 4** is essential for usability and should be prioritized before significant feature additions
- **Phases 5+** unlock advanced workflows and extensibility
