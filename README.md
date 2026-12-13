# Klippain

> Klippain - The pain-free recipe for (french)bread and butter Klipper configuration!

Klippain is a generic, modular, and highly customizable Klipper configuration for 3D printers. Designed for use on various machines such as Cartesian, CoreXY and CoreXZ, it has been reported working correctly on Voron V2.4, Voron Trident, Voron V0, Voron SwitchWire, TriZero, VZbot, Ender5, Ender3, Prusas, etc...

![Klippain](./docs/klippain.png)

Klippain is regularly updated with new features and merged PRs from users. You can reach me on the Voron Discord as **Frix_x#0161**.

Fun fact: "pain" \pɛ̃\ is the French word for bread, so there's no pain in this pain—only joy! Thanks to the French channel "honhonhonbaguette-FR" on the Voron Discord for the joke and name suggestion!


## What makes this fork different

This repository is a fork of [Frix-x/klippain](https://github.com/Frix-x/klippain) that tracks upstream and adds the following on top of it:

### Happy Hare v4 MMU Integration (Complete)

Full integration with **Happy Hare v4** (the universal MMU driver for Klipper) supporting ERCF, MMX, Box Turtle, Tradrack, EMU, and other MMUs:

- **v4 API compatibility** — Migrated all deprecated v3 variables (`is_locked`, `is_paused`, `clog_detection` → `print_state`, `flowguard.enabled`)
- **Print lifecycle hooks** — Delegates to `MMU_START_SETUP` / `MMU_START_LOAD_INITIAL_TOOL` / `MMU_END` instead of custom logic
- **State change extensions** — `_MMU_ACTION_CHANGED`, `_MMU_PRINT_STATE_CHANGED`, `_MMU_EVENT` hooks for LEDs, maintenance counters, gate tracking
- **Multi-unit awareness** — `printer.mmu_machine` support, per-unit info macros
- **Advanced features** — FlowGuard, eSpooler, NFC/RFID helper macros
- **Complete documentation** — Setup guide, migration guide (v3→v4), variable reference, troubleshooting

### Auxiliary Part Cooling Fan (`AUX_FAN`)

An independent secondary part cooling fan, natively controllable through `START_AUX_FAN`/`STOP_AUX_FAN` macros and compatible with OrcaSlicer's "Auxiliary Part Cooling Fan" via an `M106 P2`/`M107 P2` bridge. Optional `AUX_FAN_TACHO` tachometer monitoring provides the same safety checks as the base fans. Integrated in start/end/cancel print sequence for chamber venting (when too hot), heatsoak heat spreading, and post-print cool-down.

### Automated Config Validation

CI pipeline (`tests/lint_jinja.py` + `tests/config_check.py`, run by `.github/workflows/validate.yml`) syntax-checks every templated macro block with Klipper's own Jinja2 environment, then assembles a full reference configuration and loads it with a real Klippy (standard and aux-fan-tachometer variants) to catch errors before they reach your printer. Run locally: `python3 tests/lint_jinja.py` and `python3 tests/config_check.py standard <path-to-klipper>`.

### Documentation Overhaul

- **`USER_GUIDE.md`** — Beginner-friendly central hub: install paths, feature enable, calibration order, slicer config, troubleshooting
- **`KLIPPAIN_MODULES.md`** — Complete module inventory with key variables and enable checklist
- **`HAPPY_HARE_MMU_SETUP.md`** — MMU install (fresh vs existing), slicer config, workflows
- **`happy-hare-v4-migration.md`** — v3→v4 migration guide with checklist
- **`KLIPPAIN_MODULES.md`** — What Klippain handles vs external tools (Klipper, Moonraker, Happy Hare, Slicer)


## Features

Klippain is designed for versatility. By selecting and enabling the desired hardware and software options, it can be used on a wide range of machines.

Custom features available out of the box include a full featured set of standard macros, **adaptive bed mesh**, **custom printer calibrations**, **automated input shaper workflows**, and **vibration measurement** macros and scripts, ... Refer to the [features documentation](./docs/features.md) for a detailed list and usage instructions.

### Multi-Material (MMU) Support

Klippain includes native integration with **Happy Hare v4** (the universal MMU driver for Klipper) supporting ERCF, MMX, Box Turtle, Tradrack, EMU, and other MMUs.

- **Setup guide**: [Happy Hare v4 + MMU Setup](./docs/HAPPY_HARE_MMU_SETUP.md)
- **Migration from v3**: [Happy Hare v3→v4 Migration](./docs/happy-hare-v4-migration.md)
- **Variables reference**: [MMU Variables](./docs/variables.md#mmu-variables)

### Documentation Hub

| Need | Go To |
|------|-------|
| **Start here (any user)** | [📖 User Guide](./docs/USER_GUIDE.md) — install, config, MMU, calibration, slicer, troubleshooting |
| **Module inventory** | [KLIPPAIN_MODULES.md](./docs/KLIPPAIN_MODULES.md) — what exists, key variables, enable checklist |
| **Feature deep-dives** | [features/](./docs/features/) — PA, flow, IS, axis twist, adaptive mesh, dockable probes, etc. |
| **Variables reference** | [variables.md](./docs/variables.md) — complete variable list with defaults |
| **Overrides examples** | [overrides.md](./docs/overrides.md) — how to customize without editing source |
| **MMU setup** | [HAPPY_HARE_MMU_SETUP.md](./docs/HAPPY_HARE_MMU_SETUP.md) — fresh vs existing install, slicer config |
| **Migration v3→v4** | [happy-hare-v4-migration.md](./docs/happy-hare-v4-migration.md) |


## Installation

To install Klippain, first ensure you have already Klipper, Moonraker, and a WebUI installed on your printer. If not, you can use [KIAUH](https://github.com/th33xitus/kiauh).

Then, run the installation script using the following command over SSH. This script will backup your old configuration, download this GitHub repository to your RaspberryPi home directory, and set up Klippain in `~/printer_data/config`. You will also be prompted to select and install MCU board_pins templates. This is recommended for faster `mcu.cfg` setup, but you can do it manually later if you prefer.

  > **Note for users of this fork**:
  >
  > The command below installs **upstream** Klippain (the `Frix-x/klippain` repository). If you want to use the fork-specific additions described in [What makes this fork different](#what-makes-this-fork-different), install from this fork instead, e.g. via the `Code` button on GitHub or by cloning `git@github.com:ndotzbgt/klippain.git` into `~/printer_data/config`.

```bash
wget -O - https://raw.githubusercontent.com/Frix-x/klippain/main/install.sh | bash
```

Finally, Klippain requires a few simple steps to configure and customize it for your printer: please follow the [configuration guide](./docs/configuration.md).

  > **Warning**:
  >
  > General rule to keep the auto-update feature working: **never modify Klippain files directly**, but instead add overrides as per [the documentation](./docs/overrides.md)! To proceed, you can modify all the pre-installed templates in your config root folder (`printer.cfg`, `mcu.cfg`, `variables.cfg` and `overrides.cfg`) as they will be preserved on update.


## Removing Klippain

In case Klippain doesn't suit your needs or if you installed it by mistake, you can easily remove Klippain and revert to your previous configuration by using the automated uninstall script. During the uninstallation process, the script will remove all specific Klippain files and configurations. Additionally, you will be given an option to restore your previously backed-up configuration, allowing your printer to return to its last working state (from before Klippain was installed).

To run the uninstall script, execute the following command over SSH:

```bash
wget -O - https://raw.githubusercontent.com/Frix-x/klippain/main/uninstall.sh | bash
```

  > **Note**:
  >
  > All backups are preserved during the uninstallation process. So, you can easily revert back at any time if you wish to :stuck_out_tongue_winking_eye:


## Support the Project

I strive to accommodate user requests that align with this configuration's design. Feel free to open an issue or a PR for specific hardware device support or new features.

Alternatively, consider buying me a coffee or contributing to new hardware purchases to support my work!
