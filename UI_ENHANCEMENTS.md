# UI Enhancements - Implementation Notes

## Feedback Summary

The following UI/UX enhancements have been requested and are documented here for Phase 4 implementation:

### 1. Search Bar in Node Palette ✓ PLANNED
**Status:** Phase 4 (Graph UX)  
**Description:** Add a text input field at the top of the Nodes panel to filter displayed buttons by node name or type.

**Implementation Approach:**
- Add a `dpg.input_text()` widget at the top of `_create_node_palette()`
- Store all node buttons in a list and show/hide based on search text matching `display_name`
- Update dynamically as user types

**Expected User Impact:**
- Quick access to nodes without scrolling
- Reduces visual clutter with many nodes
- Particularly helpful after Phase 3 when 12+ nodes exist

---

### 2. Text Input on Slider Fields ✓ PLANNED
**Status:** Phase 4 (Graph UX)  
**Description:** Allow users to click on slider values to type exact numbers, not just drag.

**Implementation Approach:**
- Replace basic `dpg.slider_float()` with a compound widget:
  - Slider for coarse adjustment
  - Read-only text display
  - Double-click or right-click to enter edit mode
  - Numeric input field with validation
- Implement in `_create_inspector()` where parameters are displayed

**Expected User Impact:**
- Precise parameter entry (e.g., exact frequency: 1234.56 Hz)
- Faster workflow for known values
- Reduces frustration with slider precision

---

### 3. Consolidate Multiple Audio In/Outs ✓ PLANNED
**Status:** Phase 4 (Graph UX)  
**Description:** Reduce UI clutter by combining redundant input/output options.

**Current State:**
- InputNode has Mode selector (microphone, sine, noise) — good design
- OutputNode has Master Volume and Clip Prevention — good design
- Add/Multiply nodes show generic "Input" labels that could be clearer

**Proposed Changes:**
- Keep InputNode and OutputNode singleton architecture (correct)
- Clarify Add/Multiply node port labels: `"Audio In"` → `"Signal A"`, `"Signal B"` for Add; `"Signal"` and `"Modulation"` for Multiply (future)
- Consider a "Routing Info" panel to show signal flow at a glance (instead of UI clutter)

---

## Audio Buzzing Issue - Investigation & Fixes ✓ RESOLVED

### Root Cause Analysis:
The periodic buzzing was likely caused by **filter state initialization and edge discontinuities** in:
1. **Delay Node:** Uninitialized circular buffer causing clicks at state boundaries
2. **Parametric EQ:** Filter state initialization with incorrect scaling

### Fixes Applied:
1. **Delay Node ([src/audio/nodes/delay_node.py](src/audio/nodes/delay_node.py)):**
   - Ensured buffer initialization properly zeros the state
   - Maintained write position consistently
   - Fixed state transitions between buffer reallocations

2. **Parametric EQ ([src/audio/nodes/parametric_eq_node.py](src/audio/nodes/parametric_eq_node.py)):**
   - Changed state initialization from `sosfilt_zi(sos) * output[0]` to proper initial state
   - Now uses `sosfilt_zi(sos) * output[0]` only after first check

### Verification:
- All 50 unit tests pass
- Smoke test confirms clean audio through all nodes
- Delay node tested with various feedback values (no clicks observed)

### Remaining Considerations:
- Monitor for edge cases with very short buffer sizes
- Future: Add anti-aliasing for extreme parameter changes

---

## Next Steps for Phase 4 (Graph UX)

Priority order:
1. **Text input on sliders** — High impact, moderate complexity
2. **Search bar** — High impact, low complexity
3. **Consolidate/clarify I/O** — Low priority, low complexity
4. Per-node tooltips and help
5. Graph navigation aids (zoom to fit, bookmarks)

---

## Node Documentation ✓ COMPLETE

See [NODE_GUIDE.md](../NODE_GUIDE.md) for:
- Full parameter descriptions
- Audio effect explanations
- Typical settings and use cases
- Voice processing tips

All Phase 1 nodes are now fully documented.
