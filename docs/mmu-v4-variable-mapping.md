# Happy Hare v3 → v4 Variable Mapping for MMU

This document maps the MMU variable changes between Happy Hare v3 and v4 APIs.
All changes are reflected in `macros/hardware_functions/mmu.cfg`.

| v3 Variable | v4 Replacement | Notes |
|-------------|----------------|-------|
| `is_locked` | `print_state == "pause_locked"` | Removed in v4; use print_state check |
| `is_paused` | `print_state in ("paused", "pause_locked")` | Removed in v4; use print_state check |
| `clog_detection` | **Removed** — use FlowGuard via `printer.mmu.flowguard.enabled` | Repurposed `_KLIPPAIN_MMU_SET_CLOGDETECTION` to control FlowGuard |
| `print_start_detection` (int 0/1) | Boolean `print_start_detection` | Change `|int == 0` → `not` |
| `filament` (string) | String `"Loaded"\|"Unloaded"\|"Unknown"` | Kept but `filament_pos` is preferred |
| `filament_pos` | Int -1..10 (11 positions, 10 = fully loaded) | Use `filament_pos < 10` for not loaded, `== 10` for loaded |
| `sync_drive` | Bool `sync_drive` (unchanged) | No change |
| `tool` | Int: -1 unknown, -2 bypass, 0..N tool index | No change |
| `gate` | Int: -1 unknown, 0..N gate index | No change |

## Key Migration Patterns

### Lock/Pause Checks
```jinja
# v3
{% if printer.mmu.print_state == "pause_locked" or printer.mmu.is_locked %}

# v4
{% if printer.mmu.print_state == "pause_locked" %}
```

### Clog Detection → FlowGuard
```jinja
# v3 (in _KLIPPAIN_MMU_SET_CLOGDETECTION)
{% if printer.mmu.clog_detection > 0 and printer.configfile.config.mmu.sync_to_extruder == 0 %}
    MMU_TEST_CONFIG enable_clog_detection={clog_detection}

# v4 (repurposed for FlowGuard)
{% if printer.mmu.flowguard.enabled|int == 1 and printer.configfile.config.mmu.sync_to_extruder == 0 %}
    MMU_TEST_CONFIG flowguard_enabled={clog_detection}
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

### Debug Macro (_MMU_CHECK_STATE)
Updated to show v4 variables including `flowguard.enabled` and remove removed variables (`is_locked`, `clog_detection`).