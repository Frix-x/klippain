"""Software and hardware SPI variants of the TMC driver configs.

The software-SPI driver files are the public interface existing users include,
so their resolved configuration is pinned to a golden file. The ``_hwspi``
variants must resolve to the same settings minus the software SPI pins.

Regenerate the golden file (only when a driver setting changes on purpose):
    python tests/test_tmc_spi_modes.py --write-golden
"""

from __future__ import annotations

import configparser
import io
import json
import re
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
GOLDEN_PATH = Path(__file__).with_name("fixtures") / "tmc_driver_software_spi.json"
DRIVER_DIRS = ("config/hardware/axis/*/TMC", "config/hardware/extruder/TMC")
INCLUDE_RE = re.compile(r"^\[include\s+(?P<path>[^\]]+?)\s*\]\s*$")
HWSPI_SUFFIX = "_hwspi"
SOFTWARE_PIN_OPTIONS = {
    "spi_software_sclk_pin",
    "spi_software_mosi_pin",
    "spi_software_miso_pin",
}


def inline_includes(path: Path, stack: tuple[Path, ...] = ()) -> str:
    if path in stack:
        raise ValueError(f"include cycle at {path}")
    lines = []
    for line in path.read_text().splitlines():
        match = INCLUDE_RE.match(line)
        if match:
            included = path.parent / match.group("path")
            lines.append(inline_includes(included, stack + (path,)))
        else:
            lines.append(line)
    return "\n".join(lines)


def resolve(path: Path) -> dict[str, dict[str, str]]:
    """Resolve a config file the way Klipper does: includes inlined, repeated
    sections merged, later options overriding earlier ones."""
    parser = configparser.RawConfigParser(
        strict=False, inline_comment_prefixes=(";", "#"), allow_no_value=True
    )
    parser.optionxform = str
    parser.read_file(io.StringIO(inline_includes(path)))
    return {s: dict(parser.items(s)) for s in parser.sections()}


def driver_files(variant: str) -> list[Path]:
    """Public driver files: 'software' or 'hwspi'. Shared parts live in common/."""
    files = []
    for pattern in DRIVER_DIRS:
        for directory in sorted(REPO_ROOT.glob(pattern)):
            for path in sorted(directory.glob("*.cfg")):
                is_hw = path.stem.endswith(HWSPI_SUFFIX)
                if (variant == "hwspi") == is_hw:
                    files.append(path)
    return files


def key(path: Path) -> str:
    return str(path.relative_to(REPO_ROOT))


def strip_software_pins(resolved):
    return {
        section: {o: v for o, v in options.items() if o not in SOFTWARE_PIN_OPTIONS}
        for section, options in resolved.items()
    }


class TmcSpiModesTest(unittest.TestCase):
    def test_software_spi_files_resolve_unchanged(self):
        golden = json.loads(GOLDEN_PATH.read_text())
        current = {key(p): resolve(p) for p in driver_files("software")}
        self.assertEqual(sorted(golden), sorted(current), "driver file set changed")
        for name, expected in golden.items():
            with self.subTest(file=name):
                self.assertEqual(expected, current[name])

    def test_hwspi_variant_exists_for_every_spi_driver_file(self):
        for path in driver_files("software"):
            if not any(o in SOFTWARE_PIN_OPTIONS for s in resolve(path).values() for o in s):
                continue
            with self.subTest(file=key(path)):
                self.assertTrue(path.with_name(f"{path.stem}{HWSPI_SUFFIX}.cfg").is_file())

    def test_hwspi_variants_match_software_without_software_pins(self):
        for path in driver_files("hwspi"):
            software = path.with_name(path.stem.removesuffix(HWSPI_SUFFIX) + ".cfg")
            with self.subTest(file=key(path)):
                self.assertTrue(software.is_file(), "no software counterpart")
                hardware = resolve(path)
                self.assertEqual(strip_software_pins(resolve(software)), hardware)
                for options in hardware.values():
                    self.assertFalse(SOFTWARE_PIN_OPTIONS & set(options))
                    # The bus is chosen per machine in overrides.cfg.
                    self.assertNotIn("spi_bus", options)


def format_golden(golden) -> str:
    """One line per section keeps the golden file small and diffs readable."""
    files = []
    for name, sections in sorted(golden.items()):
        rows = ",\n".join(
            f"    {json.dumps(section)}: {json.dumps(options, sort_keys=True)}"
            for section, options in sections.items()
        )
        files.append(f"  {json.dumps(name)}: {{\n{rows}\n  }}")
    return "{\n" + ",\n".join(files) + "\n}\n"


if __name__ == "__main__":
    if "--write-golden" in sys.argv:
        GOLDEN_PATH.parent.mkdir(exist_ok=True)
        golden = {key(p): resolve(p) for p in driver_files("software")}
        GOLDEN_PATH.write_text(format_golden(golden))
        print(f"wrote {len(golden)} entries to {GOLDEN_PATH}")
    else:
        unittest.main()
