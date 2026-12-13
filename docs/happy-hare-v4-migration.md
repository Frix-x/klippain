# Happy Hare v3 → v4 Migration Guide for Klippain Users

This guide covers the breaking changes and migration steps required to update your Klippain configuration for Happy Hare v4 compatibility.

## Overview of Breaking Changes

Happy Hare v4 introduces significant API changes that affect Klippain's MMU integration. This document summarizes the key changes and provides migration instructions.

## Variable Migration Table

| v3 Variable | v4 Replacement | Migration Action |
|-------------|----------------|------------------|
| `printer.mmu.is_locked` | `printer.mmu.print_state == "pause_locked"` | Update all macro conditions |
| `printer.mmu.is_paused` | `printer.mmu.print_state in ("paused", "pause_locked")` | Update all macro conditions |
| `printer.mmu.clog_detection` | **Removed** — use `printer.mmu.flowguard.enabled` | Repurpose `_KLIPPAIN_MMU_SET_CLOGDETECTION` for FlowGuard |
| `printer.mmu.print_start_detection` (int) | Boolean `printer.mmu.print_start_detection` | Change `\|int == 0` → `not` |
| `printer.mmu.filament` | String `"Loaded"\|"Unloaded"\|"Unknown"` | Kept but `filament_pos` preferred |
| `printer.mmu.filament_pos` | Int -1..10 (10 = fully loaded) | Use `filament_pos < 10` / `== 10` |
| `printer.mmu.is_homed` | **Removed** — v4 handles homing internally | Remove manual homing checks |
| `printer.mmu.tool` | Int: -1 unknown, -2 bypass, 0..N tool index | No change |
| `printer.mmu.gate` | Int: -1 unknown, 0..N gate index | No change |

### New v4 Variables

| Variable | Type | Description |
|----------|------|-------------|
| `printer.mmu.print_state` | String | `"standby"`, `"started"`, `"printing"`, `"paused"`, `"pause_locked"`, `"complete"`, `"cancelled"`, `"error"` |
| `printer.mmu.flowguard.enabled` | Boolean | FlowGuard clog/tangle detection status |
| `printer.mmu.unit` | Int | Current MMU unit index (multi-unit support) |
| `printer.mmu.num_gates` | Int | Number of gates on current unit |
| `printer.mmu.espooler[gate]` | String | eSpooler device name per gate |
| `printer.mmu_machine.unit_<n>` | Object | Per-unit metadata (display_name, vendor, version, num_gates, first_gate) |

## Print Lifecycle Migration

### v3 (Klippain Custom)
- `_KLIPPAIN_MMU_INIT`: Manual homing, gate checking, tool selection, state management
- `_KLIPPAIN_MMU_LOAD_INITIAL_TOOL`: Manual load logic
- Manual `_MMU_PRINT_START` / `_MMU_PRINT_END` calls

### v4 (Happy Hare Built-in)
- `MMU_START_SETUP`: Handles homing, gate checking, tool selection, automap, sets `print_state = started`
- `MMU_START_LOAD_INITIAL_TOOL`: Loads initial filament
- `MMU_END`: Unloads, resets TTG, dumps stats, sets `print_state = complete|cancelled`

### Klippain v4 Integration
Klippain macros now **delegate** to v4 hooks and add Klippain-specific logic:

```jinja
# _KLIPPAIN_MMU_INIT
MMU_START_SETUP FORCE_HOME=1 CHECK_GATES=1 TOOL={INITIAL_TOOL}
# Then: sync_to_extruder config, early error checks

# _KLIPPAIN_MMU_LOAD_INITIAL_TOOL
MMU_START_LOAD_INITIAL_TOOL
# Then: _MMU_ERROR_CHECK2

# _KLIPPAIN_MMU_END (new)
MMU_END
# Then: MMU_UNLOAD per user variables
```

## Configuration Changes

### 1. Update `printer.cfg` MMU Include
**v3:**
```cfg
[include macros/hardware_functions/mmu.cfg]
```

**v4:**
```cfg
# Happy Hare v4 includes managed by installer
# [include mmu/base/*.cfg]  # Added by install.sh
```
The Happy Hare v4 installer adds its own includes. Klippain's `mmu.cfg` is still included for Klippain-specific macros.

### 2. Update `variables.cfg`
Add these v4 variables to your `variables.cfg`:

```cfg
# Happy Hare v4 MMU Variables
variable_mmu_automap_strategy: "closest_color"  # none|filament_name|spool_id|material|closest_color|color
variable_mmu_flowguard_enabled: True
variable_mmu_espooler_enabled: False
variable_mmu_nfc_enabled: False
variable_mmu_servo_down_limit: 10000
variable_mmu_cutter_blade_limit: 5000
```

### 3. Slicer Start G-code
**v3:** `TOOLS_USED=!referenced_tools!` with `MMU_CHECK_GATE TOOLS={TOOLS_USED}`
**v4:** Use `MMU_SLICER_TOOL_MAP` automap strategy (configured in Happy Hare v4)

Klippain preserves `TOOLS_USED` parameter for backward compatibility but v4's automap is preferred.

## Macro Migration Examples

### Lock/Pause Checks
```jinja
# v3
{% if printer.mmu.print_state == "pause_locked" or printer.mmu.is_locked %}

# v4
{% if printer.mmu.print_state == "pause_locked" %}
```

### Clog Detection → FlowGuard
```jinja
# v3 (_KLIPPAIN_MMU_SET_CLOGDETECTION)
{% if printer.mmu.clog_detection > 0 and printer.configfile.config.mmu.sync_to_extruder == 0 %}
    MMU_TEST_CONFIG enable_clog_detection={clog_detection}

# v4 (repurposed for FlowGuard)
{% if printer.mmu.flowguard.enabled|int == 1 and printer.configfile.config.mmu.sync_to_extruder == 0 %}
    MMU_TEST_CONFIG flowguard_enabled={flowguard_state}
```

### Print Start Detection
```jinja
# v3
{% if printer.mmu.print_start_detection|int == 0 %}

# v4
{% if not printer.mmu.print_start_detection %}
```

### Filament Status
```jinja
# v3
{% if printer.mmu.filament != "Loaded" %}
{% if printer.mmu.filament == "Loaded" %}

# v4
{% if printer.mmu.filament_pos < 10 %}
{% if printer.mmu.filament_pos == 10 %}
```

## New Features in v4

### State Change Hooks
Klippain now registers extensions for v4 hooks:
- `_MMU_ACTION_CHANGED` → LED effects for Loading/Unloading/Forming Tip/Idle
- `_MMU_PRINT_STATE_CHANGED` → Print state tracking
- `_MMU_EVENT` → Maintenance counters (filament_cut, servo_down)

### Multi-Unit Support
- `printer.mmu.unit` — Current unit index
- `printer.mmu_machine.unit_<n>` — Per-unit metadata
- `_KLIPPAIN_MMU_GET_UNIT_INFO` — Display unit info

### Advanced Feature Helpers
- `_KLIPPAIN_MMU_SET_FLOWGUARD ENABLE=1|0` — Enable/disable FlowGuard
- `_KLIPPAIN_MMU_ESPOOLER_ASSIST` — eSpooler assist for current gate
- `_KLIPPAIN_MMU_NFC_SCAN GATE=<n>` — Scan NFC tag

## Migration Checklist

- [ ] Update `printer.cfg` to remove direct `mmu.cfg` include (v4 installer manages HH includes)
- [ ] Add v4 variables to your `variables.cfg`
- [ ] Update slicer start g-code to use v4 automap (or keep `TOOLS_USED` for compatibility)
- [ ] Verify no deprecated variable references in custom macros (`is_locked`, `is_paused`, `clog_detection`, `is_homed`)
- [ ] Test single-unit print: `START_PRINT` → gate check → load → print → toolchange → `END_PRINT`
- [ ] Test multi-filament print with `TOOLS_USED` slicer parameter
- [ ] Test bypass mode: `MMU_SELECT BYPASS=1` → manual load → print → unload
- [ ] Test error handling: empty gate → `MMU_CHECK_GATE` → error dialog → recovery
- [ ] Test pause/resume: `MMU_PAUSE` → `MMU_UNLOCK` → resume
- [ ] Verify state hooks: action changes logged, print state transitions tracked
- [ ] Test FlowGuard enable/disable via macro
- [ ] Test eSpooler assist/rewind commands
- [ ] Test NFC scan on gate
- [ ] Run `MMU_DUMP_VARS` to verify all v4 variables present

## Troubleshooting

### "MMU is locked!" error on print start
- Ensure `print_state` is not `"pause_locked"` from a previous interrupted print
- Use `MMU_UNLOCK` or `RESUME` to clear

### Gate check failures
- Verify `TOOLS_USED=!referenced_tools!` in slicer start g-code
- Check `variable_mmu_check_gates_on_start_print: True`
- Run `MMU_CHECK_GATE` manually to refresh gate status

### FlowGuard false positives
- Disable with `_KLIPPAIN_MMU_SET_FLOWGUARD ENABLE=0`
- Or set `variable_mmu_flowguard_enabled: False`

### Multi-unit not detected
- Ensure Happy Hare v4 `menuconfig` configured multiple units
- Check `printer.mmu.unit` and `printer.mmu_machine` variables

## Support

- Happy Hare v4 Documentation: https://moggieuk.github.io/Happy-Hare-Doc/
- Klippain Issues: https://github.com/ndotzbgt/klippain/issues
- Klippain Discord: (link in main README)