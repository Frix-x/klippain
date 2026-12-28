import unittest
from pathlib import Path

from jinja2 import Environment, select_autoescape

ROOT = Path(__file__).resolve().parents[1]


def render_mesh(params, scanner=False, height='2', temperature=25, target=0):
    text = (ROOT / 'macros/base/probing/overrides/bed_mesh_calibrate.cfg').read_text()
    template = text.split('gcode:', 1)[1]
    settings = {'bed_mesh': {'horizontal_move_z': height}}
    printer = {'gcode_macro _USER_VARIABLES': {'verbose': False, 'probe_type_enabled': 'indx_load_cell'},
               'configfile': {'config': settings}, 'extruder': {'temperature': temperature, 'target': target}}
    if scanner:
        printer['gcode_macro _INDX_SCANNER'] = {}

    def fail(message):
        raise ValueError(message)

    return Environment(variable_start_string='{', variable_end_string='}',
                       autoescape=select_autoescape(default_for_string=False)).from_string(template).render(
                           printer=printer, params=params, action_raise_error=fail)


class IndxScannerMeshTest(unittest.TestCase):
    def test_mesh_defaults_to_scanner_only_when_enabled(self):
        self.assertNotIn('PROBE=scanner', render_mesh({}))
        result = render_mesh({'MESH_MIN': '30,40'}, scanner=True)
        self.assertIn('PROBE=scanner', result)
        self.assertIn('METHOD=rapid_scan', result)
        self.assertIn('MESH_MIN=30,40', result)

    def test_mesh_explicit_probe_is_preserved(self):
        result = render_mesh({'PROBE': 'load_cell_probe', 'METHOD': 'automatic'}, scanner=True)
        self.assertIn('PROBE=load_cell_probe', result)
        self.assertNotIn('PROBE=scanner', result)
        self.assertIn('METHOD=automatic', result)

    def test_scanner_does_not_enforce_nozzle_temperature(self):
        result = render_mesh({}, scanner=True, temperature=80, target=200)
        self.assertIn('PROBE=scanner', result)

    def test_scanner_rejects_unsafe_scan_height(self):
        with self.assertRaises(ValueError):
            render_mesh({}, scanner=True, height='20')

    def test_scanner_checks_effective_scan_height(self):
        with self.assertRaises(ValueError):
            render_mesh({'HORIZONTAL_MOVE_Z': '10'}, scanner=True, height='2')
        self.assertIn('HORIZONTAL_MOVE_Z=2',
                      render_mesh({'HORIZONTAL_MOVE_Z': '2'}, scanner=True, height='20'))


if __name__ == '__main__':
    unittest.main()
