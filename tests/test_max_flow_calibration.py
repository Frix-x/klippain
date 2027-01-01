"""Render the max-flow macros with Klipper's Jinja delimiters, without a printer."""

from __future__ import annotations

import configparser
import math
import re
from pathlib import Path

import jinja2
import pytest


CONFIG = Path(__file__).resolve().parents[1] / "macros/calibration/calibrate_max_flow.cfg"
ENV = jinja2.Environment(variable_start_string="{", variable_end_string="}",
                         undefined=jinja2.StrictUndefined)


def templates():
    config = configparser.RawConfigParser(interpolation=None)
    config.read(CONFIG)
    return {section.removeprefix("gcode_macro "): ENV.from_string(config[section]["gcode"])
            for section in config.sections() if section.startswith("gcode_macro ")}


def render(name, params=None, state=None):
    messages = []

    def raise_error(message):
        raise ValueError(message)

    printer = {
        "toolhead": {"axis_minimum": {"x": 0, "y": 0},
                     "axis_maximum": {"x": 250, "y": 210, "z": 250},
                     "homed_axes": "xyz", "max_velocity": 500, "max_accel": 10000,
                     "extruder": "extruder"},
        "gcode_move": {"homing_origin": {"z": 0},
                       "position": {"x": 125, "y": 105, "z": 10},
                       "gcode_position": {"x": 125, "y": 105, "z": 10}},
        "configfile": {"settings": {"gcode_arcs": {}, "extruder": {
            "nozzle_diameter": 0.4, "filament_diameter": 1.75}}},
        "gcode_macro _MAX_FLOW_CALIB_VARIABLES": state or {
            "last_start_flow": 12, "last_flow_step": 1, "last_bands": 13},
    }
    output = templates()[name].render(params=params or {}, printer=printer,
                                      action_raise_error=raise_error,
                                      action_respond_info=messages.append)
    return output, messages


def moves(output):
    result = []
    for line in output.splitlines():
        line = line.strip()
        if re.match(r"^G[0123](?:\s|$)", line):
            words = {key: float(value) for key, value in
                     re.findall(r"([XYZIJEF])(-?(?:\d+(?:\.\d*)?|\.\d+))", line)}
            result.append((line.split()[0], words))
    return result


def spiral(output):
    # The fan is switched on immediately before the spiral and off afterward.
    start = re.search(r"^\s*M106 S128\s*$", output, re.M)
    assert start, "spiral fan-on marker missing"
    end = re.search(r"^\s*M106 S0\s*$", output[start.end():], re.M)
    assert end, "spiral fan-off marker missing"
    return moves(output[start.end():start.end() + end.start()])


def test_calibrate_preflights_before_heating_and_includes_brim_in_size():
    config = configparser.RawConfigParser(interpolation=None)
    config.read(CONFIG.parent / "calibrate.cfg")
    template = ENV.from_string(config["gcode_macro CALIBRATE_PRINT"]["gcode"])
    printer = {
        "gcode_macro _USER_VARIABLES": {
            "print_default_bed_temp": 100, "print_default_extruder_temp": 250,
            "klippain_mmu_enabled": False,
        },
        "toolhead": {"axis_minimum": {"x": 0, "y": 0},
                     "axis_maximum": {"x": 250, "y": 210}},
    }
    output = template.render(printer=printer, params={"TYPE": "max_flow"},
                             rawparams="TYPE=max_flow", action_respond_info=lambda _: "",
                             action_raise_error=lambda message: (_ for _ in ()).throw(ValueError(message)))
    assert output.index("MAX_FLOW_CALIBRATION VALIDATE=1") < output.index("START_PRINT")
    assert "SIZE=25_45_225_165" in output
    assert output.index("START_PRINT") < output.index("END_PRINT")


def test_macro_templates_compile_and_default_render():
    compiled = templates()
    assert {"MAX_FLOW_CALIBRATION", "COMPUTE_MAX_FLOW"} <= compiled.keys()
    output, messages = render("MAX_FLOW_CALIBRATION")
    assert "SAVE_GCODE_STATE" in output
    assert any("Flow from 12.0 to 24.0" in message for message in messages)


def test_grooved_spiral_z_is_monotonic():
    output, _ = render("MAX_FLOW_CALIBRATION", {"BRIM_LOOPS": "0"})
    path = spiral(output)
    heights = [words["Z"] for _, words in path if "Z" in words]
    assert len(path) > 14 * 74  # extra segments prove the grooved path was exercised
    assert heights[0] >= 0.2
    for previous, current in zip(heights, heights[1:]):
        assert current >= previous, f"spiral Z descended from {previous} to {current}"
    assert heights[-1] == pytest.approx(26.2, abs=0.0001)


def test_grooves_mark_each_band_transition():
    output, _ = render("MAX_FLOW_CALIBRATION", {"BRIM_LOOPS": "0"})
    heights = [words["Z"] for command, words in spiral(output)
               if command == "G1" and 35.005 < words.get("X", 0) < 36
               and "Y" in words and "Z" in words]
    clusters = []
    for height in heights:
        if not clusters or height - clusters[-1][-1] > 1:
            clusters.append([])
        clusters[-1].append(height)
    assert len(clusters) == 12
    for i, cluster in enumerate(clusters, start=1):
        assert cluster[0] == pytest.approx(0.2 + 2 * i, abs=0.1)


def test_default_geometry_arcs_and_extrusion():
    output, _ = render("MAX_FLOW_CALIBRATION", {"BRIM_LOOPS": "0", "GROOVE_DEPTH": "0"})
    path = spiral(output)
    # The first spiral starts at the closed outline's starting point.
    x, y = 55.0, 55.0
    for command, words in path:
        nx, ny = words["X"], words["Y"]
        assert 35 <= nx <= 215 and 55 <= ny <= 155
        assert words["E"] > 0
        if command in ("G2", "G3"):
            cx, cy = x + words["I"], y + words["J"]
            assert math.hypot(x - cx, y - cy) == pytest.approx(
                math.hypot(nx - cx, ny - cy), abs=0.002)
        x, y = nx, ny
    assert (x, y) == pytest.approx((55, 55))


@pytest.mark.parametrize("grooves,expected", [
    (None, "Please call this macro"),
    (0, "your max flow is below 12.0"),
    (1, "last good band was printed at 12.0"),
    (3, "last good band was printed at 14.0"),
    (12, "last good band was printed at 23.0"),
])
def test_compute_max_flow_results(grooves, expected):
    _, messages = render("COMPUTE_MAX_FLOW", {} if grooves is None else {"GROOVES": str(grooves)})
    assert any(expected in message for message in messages)
    if grooves == 3:
        assert any("Verify the result before setting a slicer limit" in message for message in messages)


def test_compute_no_defect_and_out_of_range():
    _, messages = render("COMPUTE_MAX_FLOW", {"NO_DEFECT": "1"})
    assert any("highest tested flow was 24.0" in message for message in messages)
    with pytest.raises(ValueError, match="GROOVES exceeds"):
        render("COMPUTE_MAX_FLOW", {"GROOVES": "13"})


@pytest.mark.parametrize("params", [
    {"LAYER_HEIGHT": "0"}, {"FILAMENT_DIAMETER": "0"}, {"SCALE": "2"},
    {"START_FLOW": "0"}, {"BRIM_LOOPS": "-1"}, {"FAN_SPEED": "101"},
    {"EXTRUSION_WIDTH": "0.1"}, {"LAYER_HEIGHT": "0.6"},
    {"PURGE_MM": "51"}, {"RETRACT_LENGTH": "51"}, {"START_FLOW": "nan"},
    {"END_FLOW": "inf"}, {"LAYER_HEIGHT": "0.001"},
    {"START_FLOW": "0.000001"}, {"FIRST_LAYER_SPEED": "0.000001"},
])
def test_preflight_rejects_invalid_parameters(params):
    with pytest.raises(ValueError):
        render("MAX_FLOW_CALIBRATION", {"VALIDATE": "1", **params})


def test_preflight_emits_no_movement_or_state_changes():
    output, _ = render("MAX_FLOW_CALIBRATION", {"VALIDATE": "1"})
    assert not moves(output)
    assert "SET_GCODE_VARIABLE" not in output


def test_band_flow_changes_only_at_revolution_seams():
    output, _ = render("MAX_FLOW_CALIBRATION", {"BRIM_LOOPS": "0", "GROOVE_DEPTH": "0"})
    path = spiral(output)
    feeds = [words["F"] for _, words in path]
    changes = [i for i in range(1, len(feeds)) if feeds[i] != feeds[i - 1]]
    assert len(changes) == 12
    assert all(i % 14 == 0 for i in changes)


def test_results_are_committed_after_motion_finishes():
    output, _ = render("MAX_FLOW_CALIBRATION")
    assert output.index("M400") < output.index("VARIABLE=last_start_flow")


def test_compute_requires_previous_calibration():
    with pytest.raises(ValueError, match="No max flow calibration print found"):
        render("COMPUTE_MAX_FLOW", state={"last_start_flow": 0, "last_flow_step": 0, "last_bands": 0})
