# Maximum volumetric flow calibration

The max-flow calibration prints a thin comb while increasing the commanded
volumetric flow. It is intended to help characterize a hotend, filament, and
nozzle temperature without a slicer.

**Supervise the print.** Clear the bed before starting, and check that the
nozzle, filament, first-layer height, temperatures, and cooling settings suit
your printer. Start with a conservative flow range. If a command fails after
heating starts, run `CANCEL_PRINT` and check that the heaters and fans are off.
Use emergency stop if motion is unsafe.

From the console, for example:

```text
CALIBRATE_PRINT TYPE=max_flow MATERIAL=ABS BED_TEMP=100 EXTRUDER_TEMP=250 START_FLOW=8 END_FLOW=20
```

The print uses the regular Klippain start and end routines. The part is scaled
down if necessary to fit the available XY travel. `START_FLOW` and `END_FLOW`
are in mm³/s; `BANDS` controls the number of flow bands (default 13). The
macro reports the commanded flow for each band. Use `EXTRUSION_WIDTH`,
`LAYER_HEIGHT`, `FIRST_LAYER_HEIGHT`, and `FAN_SPEED` to adjust the print. The
actual spiral layer height is rounded down so each 2 mm band contains a whole
number of turns.

Inspect the walls for the first sustained defect. Count the grooves below it
and enter `COMPUTE_MAX_FLOW GROOVES=<count>`. If defects start before the
first groove, use `GROOVES=0` and repeat with a lower start flow. If there are
no defects, use `COMPUTE_MAX_FLOW NO_DEFECT=1` and repeat with a higher end
flow if needed.

The reported values are **commanded**, not measured, flow. Acceleration,
cornering, pressure advance, temperature, and extruder limits can prevent the
printer from reaching them, especially on short or curved sections. Verify a
conservative slicer limit with an independent test and real prints; a clean
comb alone does not establish the hotend's maximum sustained flow.

For standalone use, include `macros/calibration/calibrate_max_flow.cfg` and
configure `[gcode_arcs]`. Heat and home the printer before calling
`MAX_FLOW_CALIBRATION` directly. Direct use does not run `START_PRINT` or
`END_PRINT`.
