# Klippain User Guide

> **Practical, step-by-step documentation for Klippain fork (ndotzbgt/klippain) users.**
> Whether you're setting up a new printer or adding features to an existing one, start here.

---

## 🎯 Choose Your Path

| Your Situation | Start Here |
|----------------|------------|
| **New printer, fresh install** | [📦 Fresh Install Guide](#fresh-install-guide) |
| **Existing Klippain, adding MMU** | [🎨 Add MMU (Happy Hare v4)](#add-mmu-happy-hare-v4) |
| **Existing Klippain, adding feature** | [⚙️ Enable a Feature](#enable-a-feature) |
| **Calibrating / Tuning** | [🎯 Calibration Hub](#calibration-hub) |
| **Slicer setup** | [✂️ Slicer Config](#slicer-configuration) |
| **Something broken** | [🔧 Troubleshooting](#troubleshooting) |

---

## 📦 Fresh Install Guide

### Prerequisites (on your Pi/host)
- Klipper + Moonraker + Mainsail/Fluidd already running
- SSH access to the host
- Git installed

### 1. Install Klippain (from this fork)

```bash
cd ~/printer_data/config
git clone https://github.com/ndotzbgt/klippain.git .
# Or if you prefer the install script:
wget -O - https://raw.githubusercontent.com/ndotzbgt/klippain/main/install.sh | bash
```

### 2. Configure Your Hardware

**Edit `mcu.cfg`** — Define your MCU connections:
```cfg
[mcu]
serial: /dev/serial/by-id/usb-Your_MCU_Device

# Or CAN:
[mcu mcu1]
canbus_uuid: xxxxxxxx
```

**Edit `printer.cfg`** — Uncomment your kinematics + probe:
```cfg
# Kinematics (pick ONE)
[include config/kinematics/corexy.cfg]
# [include config/kinematics/cartesian.cfg]

# Probe (pick ONE)
[include config/hardware/probe/bltouch.cfg]
# [include config/hardware/probe/klicky.cfg]
# [include config/hardware/probe/tap.cfg]

# Z Leveling (pick ONE)
[include config/software/z_tilt.cfg]
# [include config/software/qgl.cfg]
```

### 3. Customize via Overrides (Don't Edit Klippain Files!)

```bash
# Copy templates to your config root (they're preserved on updates)
cp user_templates/printer.cfg .
cp user_templates/mcu.cfg .
cp user_templates/variables.cfg .
cp user_templates/overrides.cfg .
```

**Edit `overrides.cfg`** for machine-specific tweaks:
```cfg
# Example: Fix motor direction
[stepper_x]
dir_pin: !PB0

# Example: Bed size
[printer]
max_x: 300
max_y: 300
max_z: 300
```

### 4. Set Your Variables

**Edit `variables.cfg`** — This controls macro behavior:
```cfg
# Speeds
variable_travel_speed: 350
variable_homing_travel_speed: 350

# Probe (if dockable)
variable_probe_dock_location_xy: 10, 10
variable_probe_servo_angle_retracted: 0
variable_probe_servo_angle_deployed: 90

# MMU (if using Happy Hare v4)
variable_klippain_mmu_enabled: True
variable_mmu_force_homing_in_start_print: True
variable_mmu_check_gates_on_start_print: True
variable_mmu_check_errors_on_start_print: True
variable_mmu_automap_strategy: "closest_color"
variable_mmu_flowguard_enabled: True

# Materials (PA, retract, etc. per filament)
# See variable_material_parameters dict
```

### 5. Enable Optional Features

Uncomment in `printer.cfg`:
```cfg
[include config/hardware/fans/aux_fan.cfg]
[include config/hardware/caselights.cfg]
[include config/hardware/status_leds.cfg]
[include config/hardware/brush_purge.cfg]
```

### 6. Required: Save Variables

```cfg
[save_variables]
filename: ~/printer_data/config/save_variables.cfg
```

### 7. Restart & Verify

```bash
# In Mainsail/Fluidd: Firmware → Restart Klipper
# Or SSH:
sudo systemctl restart klipper
```

**Check:** Klipper starts without errors → `START_PRINT` macro exists → `END_PRINT` macro exists.

---

## 🎨 Add MMU (Happy Hare v4)

> **Klippain ≠ Happy Hare.** Klippain provides integration macros; Happy Hare is the MMU driver. Install both.

### When to Use This
- You already have Klippain running
- You want ERCF, MMX, Box Turtle, Tradrack, EMU support

### Steps

```bash
# 1. Install Happy Hare v4 (separate from Klippain)
cd ~
git clone https://github.com/moggieuk/Happy-Hare.git
cd Happy-Hare
./install.sh -m    # Use menuconfig — select your MMU, board, sensors

# 2. Enable MMU in Klippain
echo "[include config/hardware/mmu.cfg]" >> ~/printer_data/config/printer.cfg

# 3. Update variables
cp ~/printer_data/config/user_templates/variables.cfg ~/printer_data/config/variables.cfg
# Edit variables.cfg:
variable_klippain_mmu_enabled: True
variable_mmu_force_homing_in_start_print: True
variable_mmu_check_gates_on_start_print: True
variable_mmu_check_errors_on_start_print: True
variable_mmu_automap_strategy: "closest_color"
variable_mmu_flowguard_enabled: True

# 4. Restart Klipper
sudo systemctl restart klipper
```

### Verify
```gcode
MMU_STATUS
MMU_SENSORS
MMU_HOME
MMU_PRELOAD GATE=0
MMU_LOAD
```

### Slicer (OrcaSlicer) Start G-code
```gcode
START_PRINT INITIAL_TOOL={tool} TOOLS_USED=!referenced_tools! CHECK_GATES=1
```
End G-code:
```gcode
END_PRINT
```

📖 **Full guide:** [HAPPY_HARE_MMU_SETUP.md](HAPPY_HARE_MMU_SETUP.md)

---

## ⚙️ Enable a Feature

### Common Features & Where to Enable

| Feature | Enable In `printer.cfg` | Configure In `variables.cfg` |
|---------|------------------------|------------------------------|
| Aux Fan (secondary part cooling) | `[include config/hardware/fans/aux_fan.cfg]` | `variable_aux_fan_*` |
| Case Lights | `[include config/hardware/caselights.cfg]` | `variable_caselight_*` |
| Status LEDs | `[include config/hardware/status_leds.cfg]` | (auto) |
| Brush/Purge Bucket | `[include config/hardware/brush_purge.cfg]` | `variable_brush_*`, `variable_purge_bucket_xyz` |
| Filament Sensor | `[include config/hardware/filament_sensor.cfg]` | `variable_filament_sensor_*` |
| Filter Fan | `[include config/hardware/filter.cfg]` | `variable_filter_default_time_on_end_print` |

### Pattern
1. **Uncomment include** in `printer.cfg`
2. **Wire hardware** per `mcu.cfg` pinout
3. **Set variables** in `variables.cfg`
4. **Restart Klipper** → test macro

---

## 🎯 Calibration Hub

### Order Matters — Do In This Sequence

| Step | Macro | Purpose | Guide |
|------|-------|---------|-------|
| 1 | `PROBE_CALIBRATE` | Probe Z offset | [Virtual Z Probes](features/virtual_z_probes.md) |
| 2 | `Z_CALIBRATION` / `Z_TILT_ADJUST` / `QUAD_GANTRY_LEVEL` | Bed level | [Tilting](features/tilting.md) / [Z Calibration](features/z_calibration.md) |
| 3 | `BED_MESH_CALIBRATE` | Mesh leveling | [Adaptive Bed Mesh](features/adaptive_bed_mesh.md) |
| 4 | `CALIBRATE_PRESSURE_ADVANCE` | PA per material | [PA Calibration](features/pa_calibration.md) |
| 5 | `CALIBRATE_FLOW` | Extrusion multiplier | [Flow Calibration](features/flow_calibration.md) |
| 6 | `MEASURE_RESONANCES` / `SHAPER_CALIBRATE` | Input shaper | [IS Workflow](features/is_workflow.md) |
| 7 | `CALIBRATE_AXIS_TWIST` | Gantry twist | [Axis Twist](features/axis_twist_compensation.md) |

### Quick Reference

```gcode
# Probe
PROBE_CALIBRATE

# Bed (pick one)
Z_TILT_ADJUST          # 3-4 screws
QUAD_GANTRY_LEVEL      # 4 independent Z
BED_MESH_CALIBRATE     # Mesh

# Pressure Advance (saves to variable_material_parameters)
CALIBRATE_PRESSURE_ADVANCE PATTERN=line

# Flow
CALIBRATE_FLOW

# Input Shaper
MEASURE_RESONANCES
# Then in Mainsail: apply recommended shaper

# Axis Twist (if gantry twists)
CALIBRATE_AXIS_TWIST
```

---

## ✂️ Slicer Configuration

### OrcaSlicer / Bambu Studio

**Printer Settings → Machine G-code → Start G-code:**
```gcode
START_PRINT EXTRUDER_TEMP=[nozzle_temperature_initial_layer] BED_TEMP=[bed_temperature_initial_layer_single] MATERIAL=[filament_type] SIZE={first_layer_print_min[0]}_{first_layer_print_min[1]}_{first_layer_print_max[0]}_{first_layer_print_max[1]} INITIAL_TOOL={tool} TOOLS_USED=!referenced_tools! CHECK_GATES=1
```

**End G-code:**
```gcode
END_PRINT
```

### PrusaSlicer

**Printer Settings → Custom G-code → Start G-code:**
```gcode
START_PRINT EXTRUDER_TEMP={first_layer_temperature[initial_extruder]} BED_TEMP=[first_layer_bed_temperature] MATERIAL=[filament_type] SIZE={first_layer_print_min[0]}_{first_layer_print_min[1]}_{first_layer_print_max[0]}_{first_layer_print_max[1]} INITIAL_TOOL={tool} TOOLS_USED=!referenced_tools! CHECK_GATES=1
```

**End G-code:**
```gcode
END_PRINT
```

### SuperSlicer

Same as PrusaSlicer (uses same placeholder syntax).

### Optional Parameters (Add to Start G-code)

| Param | Example | Purpose |
|-------|---------|---------|
| `CHAMBER=50` | `CHAMBER=50` | Heatsoak target |
| `TOTAL_LAYER=200` | `TOTAL_LAYER=200` | Progress tracking |
| `SYNC_MMU_EXTRUDER=1` | `SYNC_MMU_EXTRUDER=1` | Gear-extruder sync (MMU) |
| `FILTER_TIME=600` | `FILTER_TIME=600` | Filter fan time (end) |

---

## 🔧 Troubleshooting

### Klipper Won't Start

| Symptom | Check |
|---------|-------|
| `Unknown macro: START_PRINT` | `printer.cfg` missing `[include macros/base/start_print.cfg]` |
| `Unknown command: MMU_START_SETUP` | Happy Hare not installed or `mmu.cfg` not included |
| `save_variables.cfg not found` | Add `[save_variables]` section to `printer.cfg` |
| `MCU 'mcu' not found` | Check `mcu.cfg` serial/canbus |

### Print Quality Issues

| Issue | Likely Cause | Fix |
|-------|--------------|-----|
| First layer too high/low | Probe Z offset | `PROBE_CALIBRATE` |
| Elephant's foot | Bed mesh / Z offset | `BED_MESH_CALIBRATE`, adjust `variable_zendstop_position` |
| Stringing | PA too low / retraction | `CALIBRATE_PRESSURE_ADVANCE`, check `variable_material_parameters` |
| Underextrusion | Flow off / clogged | `CALIBRATE_FLOW`, check hotend |
| Ringing/ghosting | Input shaper needed | `MEASURE_RESONANCES` → apply shaper |

### MMU Issues

| Symptom | Fix |
|---------|-----|
| "Missing MMU variables" | Update `variables.cfg` from `user_templates/variables.cfg` |
| Empty gate error | `MMU_GATE_MAP GATE=n AVAILABLE=1` |
| Selector not moving | `MMU_HOME`, check `MMU_SENSORS` |
| Wrong tool loaded | Check `TOOLS_USED` in slicer, `MMU_CHECK_GATE` |
| Print pauses at tool change | `MMU_STATUS` → `MMU_UNLOCK` → `RESUME` |

### Reset / Recovery

```gcode
# Full MMU state reset (requires CONFIRM=1)
MMU_RESET CONFIRM=1

# Just tool-to-gate map
MMU_TTG_MAP RESET=1

# Re-check all gates
MMU_CHECK_GATE

# Auto-recover from mismatch
MMU_RECOVER

# Klippain variable validation
DUMP_VARIABLES
```

---

## 📚 Documentation Map

| Need | Go To |
|------|-------|
| **Install from scratch** | This guide (Fresh Install) → [configuration.md](configuration.md) |
| **Add MMU** | [HAPPY_HARE_MMU_SETUP.md](HAPPY_HARE_MMU_SETUP.md) |
| **Module inventory & enables** | [KLIPPAIN_MODULES.md](KLIPPAIN_MODULES.md) |
| **Calibrate PA/Flow/IS** | [features/](features/) — each has a `.md` |
| **All variables** | [variables.md](variables.md) |
| **Overrides examples** | [overrides.md](overrides.md) |
| **Migration v3→v4** | [happy-hare-v4-migration.md](happy-hare-v4-migration.md) |
| **Pinout reference** | [pinout.md](pinout.md) |

---

## 💡 Pro Tips

1. **Never edit Klippain source files** — use `overrides.cfg` and `variables.cfg`
2. **Backup before updates** — `cp -r ~/printer_data/config ~/printer_data/config.backup`
3. **Test macros in console first** — `MMU_STATUS`, `PROBE_CALIBRATE`, etc.
4. **Use `variable_verbose: True`** — see what macros are doing
5. **Join Discord** — Happy Hare: https://discord.gg/98TYYUf6f2 | Voron: search "Klippain"

---

## 🔄 Updating Klippain

```bash
cd ~/printer_data/config
git pull origin bleedingpain
# Or main branch: git pull origin main
# Then restart Klipper
sudo systemctl restart klipper
```

Your `printer.cfg`, `mcu.cfg`, `variables.cfg`, `overrides.cfg` are **preserved**.

---

*Last updated: 2026-12-14 | Klippain fork (ndotzbgt/klippain) | Happy Hare v4 compatible*