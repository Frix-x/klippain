# Happy Hare v4 MMU Print Lifecycle

This document summarizes the Happy Hare v4 print lifecycle hooks and how Klippain integrates with them.

## v4 Built-in Lifecycle Commands

### `MMU_START_SETUP`
Initializes the MMU for a new print. Handles:
- `user_pre_initialize_extension` hook (toolhead homing)
- MMU homing (configurable via `force_home` parameter)
- Gate checking (`check_gates` config)
- Initial tool selection
- Automap strategy (`MMU_SLICER_TOOL_MAP`)
- Sets `print_state = started`

**Parameters:**
- `FORCE_HOME=1` — Force MMU homing even if already homed
- `CHECK_GATES=1` — Enable gate checking
- `TOOL=<index>` — Initial tool to select

### `MMU_START_LOAD_INITIAL_TOOL`
Loads the initial filament for printing. Called after `MMU_START_SETUP` completes and hotend is up to temperature.

### `MMU_END`
Ends the MMU print session. Handles:
- Unloads filament (if loaded)
- Resets TTG (Tool-To-Gate) map
- Dumps MMU statistics
- Sets `print_state = complete` or `cancelled`

**Parameters:**
- `STATE=complete|cancelled|standby` — End state (default: complete)

## Extension Points

### `user_pre_initialize_extension`
Called by `MMU_START_SETUP` before MMU homing. Intended for toolhead homing.
Klippain uses this via START_PRINT's homing logic.

### `user_print_end_extension`
Called by `MMU_END` after cleanup. Klippain can use for custom end logic.

## Klippain Integration Strategy

Klippain's custom macros are refactored to **complement** (not duplicate) v4 hooks:

| Klippain Macro | v4 Hook | Klippain Additions |
|----------------|---------|-------------------|
| `_KLIPPAIN_MMU_INIT` | `MMU_START_SETUP` | Sync-to-extruder config, `SYNC_MMU_EXTRUDER` slicer param, verbose messages |
| `_KLIPPAIN_MMU_LOAD_INITIAL_TOOL` | `MMU_START_LOAD_INITIAL_TOOL` | `_MMU_ERROR_CHECK2` for early error detection |
| `_KLIPPAIN_MMU_END` (new) | `MMU_END` | Unload-on-end/cancel per user variables |

## Migration Notes

### Gate Checking
- v3: Custom `MMU_CHECK_GATE` logic with `TOOLS_USED` slicer param
- v4: `MMU_START_SETUP` with `MMU_SLICER_TOOL_MAP` automap strategy
- Klippain preserves `TOOLS_USED` → `MMU_SLICER_TOOL_MAP` translation in slicer config

### Homing
- v3: Custom `MMU_HOME` with `FORCE_UNLOAD`
- v4: `MMU_START_SETUP FORCE_HOME=1`
- Klippain's `variable_mmu_force_homing_in_start_print` maps to `FORCE_HOME=1`

### Print State Management
- v3: Manual `_MMU_PRINT_START` / `_MMU_PRINT_END`
- v4: Automatic via `MMU_START_SETUP` and `MMU_END`
- Klippain removes manual state management calls

## State Transitions

```
STANDBY → MMU_START_SETUP → STARTED → MMU_START_LOAD_INITIAL_TOOL → PRINTING
                                                              ↓
CANCELLED ← MMU_END(STATE=cancelled) ← MMU_END(STATE=complete) ← PRINTING
```
