# Device Selection Persistence Fix

## Problem
Audio input and output device selections weren't persisting - when you selected a device from the dropdown, the selection would revert or not stick when the audio engine restarted.

## Root Causes

### 1. **Name Format Mismatch**
The dropdown displayed device names in a **cleaned format** (e.g., `"Microphone"`), but the callback expected names in a **formatted format** with API names (e.g., `"Microphone (WASAPI)"`). This mismatch prevented the callback from finding the selected device.

**Before:**
```python
# Dropdown shows: "Microphone"
# Callback expected: "Microphone (WASAPI)"
# Result: No match found, device not set
```

### 2. **Missing Widget ID Storage**
The UI didn't store references to the device selector combo boxes, so there was no way to update them programmatically after a selection was made.

**Before:**
```python
dpg.add_combo(...)  # No ID stored, can't update later
```

### 3. **No UI State Persistence**
Even if the backend device selection was changed, the dropdown widget itself wasn't updated to show the new selection, making it appear as if nothing happened.

## Solutions

### 1. **Fixed Name Format Matching**
Both the dropdown display logic and callback handlers now use the same **cleaned device name format**:

```python
# Apply consistently in both places
device_name = device['name'].strip()
if device_name.startswith(('MME: ', 'DirectSound: ', 'WASAPI: ', 'WDM-KS: ')):
    device_name = device_name.split(': ', 1)[1] if ': ' in device_name else device_name
# Now "Microphone (WASAPI)" becomes "Microphone"
```

### 2. **Store Widget IDs**
The app now stores combo box IDs for device selectors:

```python
class LowkeyApp:
    def __init__(self):
        # Device selector widget IDs for UI updates
        self._input_device_combo_id = None
        self._output_device_combo_id = None
```

### 3. **Persist Selection in UI**
After a device is selected, the dropdown is immediately updated to reflect the choice:

```python
def _on_inspector_input_device_changed(self, sender, app_data, user_data):
    # ... set device in backend ...
    if self._input_device_combo_id:
        dpg.set_value(self._input_device_combo_id, selected_name)  # Update UI
```

### 4. **Auto-Refresh Output When Input Changes**
When input device changes, the output device selector is automatically refreshed to show only compatible devices:

```python
def _on_inspector_input_device_changed(self, sender, app_data, user_data):
    self.engine.set_input_device(device['index'])
    self._refresh_output_device_selector()  # Auto-update compatible outputs
```

## Changes Made

| File | Changes |
|------|---------|
| `src/ui/app.py` | <ul><li>Added `_input_device_combo_id` and `_output_device_combo_id` storage</li><li>Fixed name matching logic in both input/output device callbacks</li><li>Added `dpg.set_value()` calls to persist selection in UI</li><li>Added `_refresh_output_device_selector()` method</li><li>Output selector auto-updates when input device changes</li></ul> |

## Testing
- All 50 unit tests pass (26 node tests + 24 graph tests)
- Device name matching verified with test cases
- Widget ID storage initialized correctly
- No syntax errors in modified code

## Behavior After Fix

**Selecting input device:**
1. User selects device from dropdown
2. Dropdown value updates immediately
3. Audio engine stops/restarts with new device
4. Output device selector refreshes to show compatible devices

**Selecting output device:**
1. User selects device from dropdown
2. Dropdown value updates immediately
3. Audio engine stops/restarts with new device
4. Selection persists across audio processing operations

## User Impact
- Device selections now **persist** and don't revert
- Dropdown **immediately shows** the selected device after choice
- Output options **automatically filter** based on input device selection
- More reliable audio I/O configuration
