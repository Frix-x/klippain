# Happy Hare v4 + MMU Setup for Klippain

> **For Klippain fork users (ndotzbgt/klippain) running Happy Hare v4 with ERCF, MMX, or compatible MMUs**

---

## Installation Scenarios

### Scenario A: Fresh Klippain Install + Happy Hare (New Printer)

**Order matters:** Install Klippain first, then Happy Hare.

```bash
# 1. Install Klippain (from this fork)
cd ~/printer_data/config
git clone https://github.com/ndotzbgt/klippain.git .
# Or use the install script:
wget -O - https://raw.githubusercontent.com/ndotzbgt/klippain/main/install.sh | bash

# 2. Configure Klippain basics (printer.cfg, mcu.cfg, etc.)
# Follow docs/configuration.md

# 3. Install Happy Hare v4 (separate, manual step)
cd ~
git clone https://github.com/moggieuk/Happy-Hare.git
cd Happy-Hare
./install.sh -m    # Use menuconfig for guided setup (MMU type, board, sensors)
```

**Do NOT re-run Klippain's `install.sh` after Happy Hare.** Klippain's installer doesn't manage Happy Hare — they're independent.

> **Why manual?** Happy Hare is a Klipper *extension* (Python modules + macros), not a Klippain feature. Klippain provides MMU *integration macros*; Happy Hare provides the *MMU driver*. Install both.

---

### Scenario B: Existing Klippain Install — Adding Happy Hare

**Already have Klippain running? Just add Happy Hare:**

```bash
# 1. Install Happy Hare v4
cd ~
git clone https://github.com/moggieuk/Happy-Hare.git
cd Happy-Hare
./install.sh -m    # Use menuconfig for guided setup (MMU type, board, sensors)

# 2. Enable MMU in Klippain
# Edit your printer.cfg (in ~/printer_data/config):
[include config/hardware/mmu.cfg]

# 3. Update variables.cfg from template
cp user_templates/variables.cfg variables.cfg
# Edit variables.cfg → set variable_klippain_mmu_enabled: True
# + other MMU variables (see below)

# 4. Restart Klipper
```

**No need to re-run Klippain's install.sh.** Just add the include and variables.

---

### ❌ What NOT to Use

| Method | Why Not |
|--------|---------|
| **KIAUH → Happy Hare** | Installs v3 (ERCF-Software-V3), not v4 |
| **KIAUH → Klippain** | Installs upstream Frix-x/klippain, not this fork |
| **Re-running Klippain install.sh** | Overwrites your config, doesn't install Happy Hare |

> **Happy Hare v4 must be installed directly from source:** `git clone https://github.com/moggieuk/Happy-Hare.git`

---

## Quick Start Checklist (After Both Installed)

### 1. Verify Happy Hare Installation

```bash
# On Klipper host
cd ~/Happy-Hare
./install.sh -m    # Use menuconfig to (re)configure MMU type, board, sensors
# Or ./install.sh -i for non-interactive install with saved choices
```

### 2. Verify Hardware

```gcode
MMU_SENSORS          # Check all entry/exit sensors
MMU_HOME             # Home selector
MMU_PRELOAD GATE=0   # Test preload
MMU_LOAD             # Test load to nozzle
MMU_UNLOAD           # Test unload
```

### 3. Enable MMU in Klippain

Ensure `printer.cfg` includes:
```cfg
[include config/hardware/mmu.cfg]
```

`config/hardware/mmu.cfg` references v4 includes (managed by Happy Hare installer).

### 4. Copy Updated Variables Template

Copy `user_templates/variables.cfg` to your config and set:

```cfg
# MMU Core
variable_klippain_mmu_enabled: True
variable_mmu_force_homing_in_start_print: True
variable_mmu_check_gates_on_start_print: True
variable_mmu_check_errors_on_start_print: True

# Happy Hare v4 Specific
variable_mmu_automap_strategy: "closest_color"
variable_mmu_flowguard_enabled: True
variable_mmu_espooler_enabled: False
variable_mmu_nfc_enabled: False
```

---

## Understanding the Split: Klippain vs Happy Hare

| Component | What It Is | Installed By |
|-----------|------------|--------------|
| **Klippain** | Klipper config framework (macros, templates, printer.cfg structure) | You — via git clone or install.sh |
| **Happy Hare v4** | MMU *driver* (Python modules, Klipper extension, macros, menuconfig) | You — manual `git clone` + `./install.sh -m` |
| **Klippain's MMU macros** | Integration layer — calls Happy Hare commands (`MMU_START_SETUP`, etc.) | Part of Klippain fork |

**They are independent projects.** Klippain doesn't install Happy Hare; Happy Hare doesn't install Klippain. You install both.

---

## Slicer Configuration (OrcaSlicer / Bambu Studio / PrusaSlicer)

### Start G-code (Required)

```gcode
START_PRINT INITIAL_TOOL={tool} TOOLS_USED=!referenced_tools! CHECK_GATES=1
```

| Parameter | Purpose |
|-----------|---------|
| `INITIAL_TOOL={tool}` | First tool index (expands to `0`, `1`, etc.) |
| `TOOLS_USED=!referenced_tools!` | **Critical** — expands to all tools used (e.g., `0,1,2`) |
| `CHECK_GATES=1` | Enables pre-print gate verification |

### End G-code (Required)

```gcode
END_PRINT
```

### Filament Settings

Per filament in slicer:
- **Type**: `PLA` / `PETG` / `ABS` / etc.
- **Color**: Hex (e.g., `#FF0000`) — used for automap
- **Temperature**: Print temp — passed to Klippain

---

## How It Works

```
Slicer G-code          Klippain Macros              Happy Hare v4
────────────────────────────────────────────────────────────────────
START_PRINT ...    →  _KLIPPAIN_MMU_INIT       →  MMU_START_SETUP
                        (registers hooks)           (homes, checks gates,
                                                    selects tool)
                      _KLIPPAIN_MMU_LOAD_       →  MMU_START_LOAD_
                      INITIAL_TOOL                  INITIAL_TOOL
                                                        (loads filament)
Printing...        →  (tool changes via        →  MMU_CHANGE_TOOL
                      Klipper T0/T1...)           (auto unload/load)
END_PRINT          →  _KLIPPAIN_MMU_END        →  MMU_END
                                                        (unload, reset TTG,
                                                         dump stats)
```

---

## Key Commands Reference

### Daily Use

| Command | Description |
|---------|-------------|
| `MMU_STATUS` | Full state dump |
| `MMU_DUMP_VARS` | All printer variables |
| `MMU_CHECK_GATE` | Check all gates for filament |
| `MMU_CHECK_GATE TOOLS=0,2` | Check specific tools |
| `MMU_GATE_MAP GATE=0 AVAILABLE=1` | Mark gate as having filament |
| `MMU_SELECT TOOL=1` | Select tool (no load) |
| `MMU_SELECT BYPASS=1` | Enter bypass mode (single spool) |
| `MMU_LOAD` / `MMU_UNLOAD` | Load/unload current tool |
| `MMU_CHANGE_TOOL TOOL=2` | Full tool change |

### Advanced (v4)

| Command | Description |
|---------|-------------|
| `MMU_FLOWGUARD ENABLE=1` | Enable clog/tangle detection |
| `MMU_ESPOOLER GATE=0 OPERATION=assist` | eSpooler assist |
| `MMU_NFC_SCAN GATE=0` | Scan NFC tag on gate |
| `MMU_STATS COUNTER=cutter_blade INCR=1` | Increment maintenance counter |

### Klippain-Specific

| Command | Description |
|---------|-------------|
| `_KLIPPAIN_MMU_GET_UNIT_INFO` | Show MMU unit details (multi-unit) |
| `_KLIPPAIN_MMU_SET_FLOWGUARD ENABLE=1` | Toggle FlowGuard |
| `_KLIPPAIN_MMU_ESPOOLER_ASSIST` | Quick eSpooler assist |
| `_KLIPPAIN_MMU_NFC_SCAN` | Quick NFC scan |

---

## Common Workflows

### First Print After Setup

1. Load filament into gates 0, 1, 2...
2. `MMU_CHECK_GATE` — verify all show `Available`
3. Slice a 2-color test cube
4. Print — watch for `START_PRINT` → gate check → load → print

### Filament Change (Gate 1)

```gcode
MMU_UNLOAD              # Unload current
MMU_EJECT GATE=1        # Eject old spool from gate 1
# Physically swap spool
MMU_GATE_MAP GATE=1 AVAILABLE=1  # Mark new spool available
MMU_GATE_MAP GATE=1 COLOR="#00FF00" MATERIAL=PLA TEMP=215
MMU_PRELOAD GATE=1      # Preload new filament
```

### Bypass Mode (Single Spool)

```gcode
MMU_HOME FORCE_UNLOAD=1
MMU_SELECT BYPASS=1
# Manually insert filament to extruder gears
MMU_LOAD                # Load to nozzle
# Print...
MMU_UNLOAD              # Unload from nozzle
# Manually remove filament
```

### Recovery After Error

```gcode
MMU_STATUS              # Check state
MMU_RECOVER             # Auto-reconcile
# Or manual:
MMU_CHECK_GATE          # Re-verify all gates
MMU_UNLOCK              # Unlock after pause
RESUME                  # Continue print
```

---

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| "MMU support enabled but variables missing" | Update `variables.cfg` from template |
| Empty gate error on loaded gate | `MMU_GATE_MAP GATE=n AVAILABLE=1` |
| Selector not homed | `MMU_HOME` |
| Filament not loading | Check `MMU_SENSORS`, verify gear direction |
| Wrong tool loaded | `MMU_CHECK_GATE TOOLS=...`, verify `TOOLS_USED` in slicer |
| Print pauses at tool change | `MMU_STATUS` → check `print_state` → `MMU_UNLOCK` → `RESUME` |

---

## Maintenance Counters

```cfg
variable_mmu_servo_down_limit: 10000   # Alert after N servo operations
variable_mmu_cutter_blade_limit: 5000  # Alert after N cuts
```

Auto-incremented via `_MMU_EVENT` hook on `filament_cut` / `servo_down` events.

---

## Migration from v3 / ERCF-Software-V3

See: [`docs/happy-hare-v4-migration.md`](happy-hare-v4-migration.md)

Key changes:
- **Config**: Run `./install.sh -i` (menuconfig) — old `.cfg` files not compatible
- **Variables**: `is_locked` → `print_state=="pause_locked"`, `clog_detection` → `flowguard.enabled`
- **Lifecycle**: Custom `_KLIPPAIN_MMU_INIT` replaced by `MMU_START_SETUP` / `MMU_END`

---

## Files in This Fork

| File | Purpose |
|------|---------|
| `macros/hardware_functions/mmu.cfg` | Core MMU macros (v4 compatible) |
| `macros/hardware_functions/mmu_state_hooks.cfg` | State change extensions |
| `config/hardware/mmu.cfg` | MMU config include |
| `user_templates/variables.cfg` | Variable template (copy to config) |
| `docs/happy-hare-v4-migration.md` | Full v3→v4 migration guide |
| `docs/mmu-v4-lifecycle.md` | Print lifecycle documentation |
| `docs/mmu-v4-variable-mapping.md` | Variable reference table |

---

## Support

- **Happy Hare Discord**: https://discord.gg/98TYYUf6f2
- **Happy Hare v4 Docs**: https://moggieuk.github.io/Happy-Hare-Doc/
- **Klippain Issues**: https://github.com/ndotzbgt/klippain/issues

---

*Last updated: 2026-12-14 for Happy Hare v4 + Klippain fork*