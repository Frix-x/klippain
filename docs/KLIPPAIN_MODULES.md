# What Klippain Handles — Module/Feature Reference

> **Klippain is a Klipper configuration framework.** It provides macros, templates, and integration layers — not firmware or hardware drivers. You still need: Klipper, Moonraker, Mainsail/Fluidd, and (for MMU) Happy Hare v4.

---

## Core Philosophy

| Klippain **DOES** | Klippain **DOES NOT** |
|-------------------|----------------------|
| Orchestrates print lifecycle (`START_PRINT` → `END_PRINT`) | Replace Klipper, Moonraker, or Mainsail |
| Provides reusable macros for calibration, homing, probing | Drive stepper motors directly (that's Klipper) |
| Manages firmware retraction, pressure advance, flow per material | Replace slicer (you still slice) |
| Integrates with Happy Hare v4 for MMU | Replace Happy Hare (MMU driver) |
| Abstracts hardware via `overrides.cfg` + `variables.cfg` | Auto-detect your wiring (you configure `mcu.cfg`) |
| Provides safety checks (tachometer, temp checks) | Replace hardware safety (thermal runaway = Klipper) |

---

## Module Inventory

### 1. Print Lifecycle (Core)

| Module | File | What It Handles |
|--------|------|-----------------|
| **Start Print** | `macros/base/start_print.cfg` | Heating, homing, QGL/Z_TILT, bed mesh, prime line, MMU init, chamber soak |
| **End Print** | `macros/base/end_print.cfg` | Unload, park, cool down, reset factors, stats, MMU end |
| **Cancel Print** | `macros/base/cancel_print.cfg` | Safe abort, unload, park, cool down |
| **Pause/Resume** | `macros/base/pause_resume.cfg` | Park, optional cool, MMU pause/unlock, resume recovery |

**Key variables:** `variable_force_homing_in_start_print`, `variable_park_position_xy`, `variable_retract_length`, `variable_unretract_length`

---

### 2. Homing & Probing

| Module | File | What It Handles |
|--------|------|-----------------|
| **Homing Override** | `macros/base/homing/homing_override.cfg` | Custom homing order, backoff, sensorless current |
| **Conditional Homing** | `macros/base/homing/homing_conditional.cfg` | Skip homing if already homed + position valid |
| **Z Calibration** | `macros/base/homing/z_calibration.cfg` | Auto Z endstop calibration (plugin-compatible) |
| **Tilting (QGL/Z_TILT)** | `macros/base/homing/tilting.cfg` | Multi-point bed tilt, gantry leveling |
| **Probe Docking** | `macros/base/probing/dockable_probe.cfg` | Attach/detach, keep-attached mode, servo angles |
| **Virtual Z Probes** | `macros/base/probing/virtual_z_probe.cfg` | TAP, Beacon Contact, Cartographer Touch framework |
| **Generic Probe** | `macros/base/probing/generic_probe.cfg` | Probe calibration, accuracy, offset management |

**Key variables:** `variable_homing_first`, `variable_homing_backoff_distance_xy`, `variable_probe_dock_location_xy`, `variable_probe_servo_angle_*`

---

### 3. Bed Leveling & Mesh

| Module | File | What It Handles |
|--------|------|-----------------|
| **Adaptive Bed Mesh** | `macros/calibration/adaptive_bed_mesh.cfg` | Mesh only where needed, dockable probe aware |
| **Bed Mesh Calibrate** | `macros/base/probing/overrides/bed_mesh_calibrate.cfg` | QGL → mesh workflow |
| **Screws Tilt Calculate** | `macros/base/probing/overrides/screws_tilt_calculate.cfg` | Manual screw adjustment helper |

**Key variables:** `variable_min_bed_xy`, `variable_max_bed_xy`, `variable_probe_keep_attached`

---

### 4. Calibration Macros

| Module | File | What It Handles |
|--------|------|-----------------|
| **Pressure Advance** | `macros/calibration/calibrate_pa.cfg` | PA tower, line, pattern; auto-apply per material |
| **Flow Calibration** | `macros/calibration/calibrate_flow.cfg` | Extrusion multiplier via single-wall test |
| **Axis Twist** | `macros/calibration/axis_twist_compensation.cfg` | Gantry twist correction with probe |
| **Input Shaper** | `macros/calibration/test_speed.cfg` + IS workflow | Resonance measurement, auto-tune shaper |
| **Vibration Measurement** | `macros/calibration/test_speed.cfg` | Advanced mechanical optimization |

**Per-material PA/retract:** `variable_material_parameters` dict in `variables.cfg`

---

### 5. Input Shaper & Resonance

| Module | File | What It Handles |
|--------|------|-----------------|
| **IS Workflow** | `macros/helpers/resonance_override.cfg` | Measure → analyze → apply shaper without SSH |
| **Resonance Test** | `macros/calibration/test_speed.cfg` | Frequency sweep, accelerometer integration |

**Key variables:** `variable_resonance_test_point_xy`, `variable_resonance_test_z_clearance`

---

### 6. Material & Temperature Management

| Module | File | What It Handles |
|--------|------|-----------------|
| **Material Parameters** | `variables.cfg` → `variable_material_parameters` | PA, retract, flow, filter, Z-offset per material |
| **Heatsoak** | `macros/helpers/heatsoak.cfg` | Chamber heat, soak time, tolerance, temp_wait |
| **Bed Heater Control** | `macros/helpers/bed_heater_ctrl.cfg` | Bang-bang/PID, pre-heat, cooldown |
| **Hotend Heater Control** | `macros/helpers/hotend_heater_ctrl.cfg` | PID, max temp, temp settle patch |

**Slicer passes `MATERIAL=[filament_type]` → Klippain applies material dict**

---

### 6.5 Prime Line & Nozzle Prep

| Module | File | What It Handles |
|--------|------|-----------------|
| **Prime Line** | `macros/helpers/prime_line.cfg` | Adaptive start point/direction, purge, wipe |
| **Nozzle Cleaning** | `macros/helpers/nozzle_cleaning.cfg` | Brush wipe, purge bucket, servo deploy |
| **Brush/Purge** | `variables.cfg` | Position, width, brush count, purge distance |

**Key variables:** `variable_prime_line_adaptive_mode`, `variable_brush_xyz`, `variable_purge_bucket_xyz`

---

### 7. Hardware Integration

| Module | File | What It Handles |
|--------|------|-----------------|
| **Status LEDs** | `macros/hardware_functions/status_leds.cfg` | Neopixel/LED effects per state |
| **Case Lights** | `macros/hardware_functions/caselights.cfg` | Brightness per phase (startup, print, end) |
| **Aux Fan** | `macros/hardware_functions/aux_fan.cfg` | Secondary part cooling, tachometer, chamber vent, heatsoak spread |
| **Fan Bridge** | `macros/hardware_functions/fan_bridge.cfg` | Map slicer fan commands to hardware fans |
| **Filament Sensors** | `macros/hardware_functions/filament_sensors.cfg` | Runout, motion detection, Spoolman integration |
| **Servos** | `macros/hardware_functions/servos.cfg` | Generic servo control for probes, buckets, brushes |
| **Filter** | `macros/hardware_functions/filter.cfg` | Activated carbon filter fan control |

**Key variables:** `variable_aux_fan_*`, `variable_caselight_*`, `variable_filter_default_time_on_end_print`

---

### 8. MMU Integration (Happy Hare v4)

| Module | File | What It Handles |
|--------|------|-----------------|
| **MMU Core** | `macros/hardware_functions/mmu.cfg` | Calls `MMU_START_SETUP`, `MMU_START_LOAD_INITIAL_TOOL`, `MMU_END` |
| **State Hooks** | `macros/hardware_functions/mmu_state_hooks.cfg` | `_MMU_ACTION_CHANGED`, `_MMU_PRINT_STATE_CHANGED`, `_MMU_EVENT` |
| **Config Include** | `config/hardware/mmu.cfg` | Enables MMU, sets extruder limits, includes macros |

**Key variables:** `variable_klippain_mmu_enabled`, `variable_mmu_automap_strategy`, `variable_mmu_flowguard_enabled`, `variable_mmu_servo_down_limit`, `variable_mmu_cutter_blade_limit`

> **Note:** Klippain provides the *integration layer*. Happy Hare v4 (separate install) provides the MMU driver.

---

### 9. Filament Management

| Module | File | What It Handles |
|--------|------|-----------------|
| **Filament Swap** | `macros/helpers/filament_swap.cfg` | Assisted change, purge, prime |
| **Spoolman** | `macros/helpers/spoolman.cfg` | Spool tracking, auto-assign via NFC/QR |
| **Tachometer Check** | `macros/helpers/tachometer_check.cfg` | Extruder motor health monitoring |

---

### 10. Debugging & Safety

| Module | File | What It Handles |
|--------|------|-----------------|
| **Debugging** | `macros/miscs/debugging.cfg` | Verbose macro tracing, state dumps |
| **Compatibility** | `macros/miscs/compatibility.cfg` | Legacy variable fallbacks |
| **Startup** | `macros/miscs/startup.cfg` | Init sequences, variable validation |
| **Temp Check** | `macros/helpers/temp_check.cfg` | Pre-print thermal validation |

---

## What You Still Configure Manually

| Area | Your Responsibility |
|------|---------------------|
| **MCU wiring** | `mcu.cfg` — serial/canbus, pin aliases |
| **Printer geometry** | `overrides.cfg` — bed size, motor currents, limits, inversions |
| **Probe type/mount** | `printer.cfg` + `overrides.cfg` — enable probe section |
| **MMU hardware** | Happy Hare `./install.sh -m` — board, pins, sensors |
| **Slicer profiles** | Start/end G-code with `START_PRINT` / `END_PRINT` params |
| **Accelerometer** | `printer.cfg` — ADXL345/LIS2DW config |
| **Thermal protection** | Klipper `heater_generic` + `thermal_protection` sections |

---

## Quick Start

**New users:** See [📖 User Guide](../USER_GUIDE.md) for step-by-step install, config, and calibration.

---

## Quick Enable Checklist (printer.cfg)

Uncomment sections you need:

```cfg
# Kinematics (pick one)
[include config/kinematics/corexy.cfg]
# [include config/kinematics/cartesian.cfg]

# Probing (pick one)
[include config/hardware/probe/bltouch.cfg]
# [include config/hardware/probe/klicky.cfg]
# [include config/hardware/probe/tap.cfg]

# Z Leveling (pick one)
[include config/software/z_tilt.cfg]
# [include config/software/qgl.cfg]

# Optional features
[include config/hardware/fans/aux_fan.cfg]
[include config/hardware/brush_purge.cfg]
[include config/hardware/caselights.cfg]
[include config/hardware/status_leds.cfg]

# MMU (requires Happy Hare v4 installed separately)
[include config/hardware/mmu.cfg]

# Save variables (required for MMU, PA calibration, etc.)
[save_variables]
filename: ~/printer_data/config/save_variables.cfg
```

---

## Summary: Klippain vs External Tools

| Function | Handled By |
|----------|------------|
| Stepper motion, kinematics, PID | **Klipper** |
| Web UI, API, print management | **Moonraker + Mainsail/Fluidd** |
| Slicing, G-code generation | **OrcaSlicer / PrusaSlicer / SuperSlicer** |
| MMU hardware driver, selector, gear | **Happy Hare v4** (separate install) |
| Print orchestration, macros, calibration, material management, hardware abstraction | **Klippain** |

---

*Last updated: 2026-12-14 for Klippain fork (ndotzbgt/klippain)*