import re
import shlex
import unittest
from pathlib import Path

from jinja2 import Environment

ROOT = Path(__file__).resolve().parents[1]
MACROS = ROOT / 'macros/hardware_functions/indx.cfg'


def load_macros():
    result = {}
    for part in re.split(r'(?=^\[)', MACROS.read_text(), flags=re.MULTILINE):
        match = re.match(r'\[gcode_macro ([^\]]+)\].*?\ngcode:\s*\n(.*)', part, re.DOTALL)
        if match:
            result[match.group(1).upper()] = match.group(2)
    return result


class MacroRunner:
    def __init__(self, *, rotation_distance=6.4, run_current=0.59938):
        self.macros = load_macros()
        self.env = Environment(variable_start_string='{', variable_end_string='}')
        self.env.globals['action_raise_error'] = self.raise_error
        self.printer = {
            'gcode': {'commands': {'LOAD_CELL_CALIBRATE': {}, 'INDX_EXTRUDER_MOVE': {}}},
            'configfile': {'settings': {'extruder': {'rotation_distance': rotation_distance}}},
            'toolhead': {'extruder': 'extruder'},
            'tmc2240 extruder': {'run_current': run_current},
            'gcode_macro _INDX_LOAD_CELL_CALIBRATION': {'tared': False},
        }
        self.rotation_distance = rotation_distance
        self.events = []
        self.fail_tare = False

    @staticmethod
    def raise_error(message):
        raise ValueError(message)

    def run(self, name, params=None):
        template = self.env.from_string(self.macros[name])
        output = template.render(printer=self.printer, params=params or {})
        for line in output.splitlines():
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            parts = shlex.split(line)
            command = parts[0].upper()
            args = dict(part.split('=', 1) for part in parts[1:] if '=' in part)
            self.execute(command, args)

    def execute(self, command, args):
        if command in self.macros:
            self.run(command, args)
            return
        self.events.append((command, args))
        commands = self.printer['gcode']['commands']
        if command == 'LOAD_CELL_CALIBRATE':
            commands.update({name: {} for name in ('TARE', 'CALIBRATE', 'ACCEPT', 'ABORT')})
        elif command == 'TARE' and self.fail_tare:
            raise ValueError('tare failed')
        elif command in ('ACCEPT', 'ABORT'):
            for name in ('TARE', 'CALIBRATE', 'ACCEPT', 'ABORT'):
                commands.pop(name, None)
        elif command == 'SET_GCODE_VARIABLE':
            self.printer['gcode_macro _INDX_LOAD_CELL_CALIBRATION']['tared'] = args['VALUE'].lower() == 'true'
        elif command == 'SET_EXTRUDER_ROTATION_DISTANCE':
            self.rotation_distance = float(args['DISTANCE'])

    def moves(self):
        return [args for command, args in self.events if command == 'INDX_EXTRUDER_MOVE']


class IndxManualControlsTest(unittest.TestCase):
    def test_manual_open_and_close_use_bondtech_latch_motion_and_restore_rotation(self):
        for name, distances, speeds in [('INDX_LATCH_OPEN', [-11], [25]),
                                         ('INDX_LATCH_CLOSE', [11, 10], [25, 5])]:
            with self.subTest(name=name):
                runner = MacroRunner()
                runner.run(name)
                self.assertEqual(distances, [float(move['DISTANCE']) for move in runner.moves()])
                self.assertEqual(speeds, [float(move['SPEED']) for move in runner.moves()])
                self.assertTrue(all(float(move['CURRENT']) == 0.6 for move in runner.moves()))
                self.assertEqual(6.4, runner.rotation_distance)
                commands = [command for command, _ in runner.events]
                self.assertEqual(['SET_EXTRUDER_ROTATION_DISTANCE', 'INDX_EXTRUDER_MOVE',
                                  'SET_EXTRUDER_ROTATION_DISTANCE'] * len(distances), commands)
                self.assertEqual(5.7, float(runner.events[0][1]['DISTANCE']))

    def test_start_tares_without_moving_the_head_or_latch(self):
        runner = MacroRunner()
        runner.run('INDX_LOAD_CELL_CALIBRATE')
        commands = [command for command, _ in runner.events]
        self.assertLess(commands.index('LOAD_CELL_CALIBRATE'), commands.index('TARE'))
        self.assertTrue(runner.printer['gcode_macro _INDX_LOAD_CELL_CALIBRATION']['tared'])
        self.assertEqual([], runner.moves())
        self.assertNotIn('G28', commands)

    def test_start_rejects_missing_load_cell_or_existing_session(self):
        for missing in (True, False):
            with self.subTest(missing=missing):
                runner = MacroRunner()
                commands = runner.printer['gcode']['commands']
                if missing:
                    del commands['LOAD_CELL_CALIBRATE']
                else:
                    commands['CALIBRATE'] = {}
                with self.assertRaises(ValueError):
                    runner.run('INDX_LOAD_CELL_CALIBRATE')
                self.assertEqual([], runner.events)

    def test_tare_failure_after_abort_clears_old_session_flag(self):
        runner = MacroRunner()
        runner.run('INDX_LOAD_CELL_CALIBRATE')
        runner.execute('ABORT', {})
        runner.fail_tare = True
        with self.assertRaisesRegex(ValueError, 'tare failed'):
            runner.run('INDX_LOAD_CELL_CALIBRATE')
        self.assertFalse(runner.printer['gcode_macro _INDX_LOAD_CELL_CALIBRATION']['tared'])
        with self.assertRaises(ValueError):
            runner.run('INDX_LOAD_CELL_CALIBRATE_APPLY')
        self.assertEqual([], runner.moves())

    def test_apply_runs_calibration_and_opens_latch_without_homing_or_save(self):
        runner = MacroRunner()
        runner.run('INDX_LOAD_CELL_CALIBRATE')
        runner.run('INDX_LATCH_CLOSE')
        runner.events.clear()
        runner.run('INDX_LOAD_CELL_CALIBRATE_APPLY')
        self.assertEqual([-11], [float(move['DISTANCE']) for move in runner.moves()])
        self.assertEqual([25], [float(move['SPEED']) for move in runner.moves()])
        self.assertTrue(all(float(move['CURRENT']) == 0.6 for move in runner.moves()))
        commands = [command for command, _ in runner.events]
        move = commands.index('INDX_EXTRUDER_MOVE')
        calibrate, accept = commands.index('CALIBRATE'), commands.index('ACCEPT')
        self.assertTrue(calibrate < accept < move)
        warning = next(i for i, (command, args) in enumerate(runner.events)
                       if command == 'RESPOND' and 'fails' in args.get('MSG', ''))
        self.assertLess(warning, calibrate)
        self.assertIn('latch', runner.events[warning][1]['MSG'])
        support = next(i for i, (command, args) in enumerate(runner.events)
                       if command == 'RESPOND' and 'without touching' in args.get('MSG', ''))
        self.assertLess(support, calibrate)
        self.assertIn('automatically', runner.events[support][1]['MSG'])
        self.assertEqual('SET_EXTRUDER_ROTATION_DISTANCE', commands[move + 1])
        self.assertEqual(6.4, float(runner.events[move + 1][1]['DISTANCE']))
        self.assertEqual('1600', runner.events[calibrate][1]['GRAMS'])
        self.assertFalse(runner.printer['gcode_macro _INDX_LOAD_CELL_CALIBRATION']['tared'])
        self.assertEqual(6.4, runner.rotation_distance)
        self.assertNotIn('G28', commands)
        self.assertNotIn('SAVE_CONFIG', commands)

    def test_apply_requires_tare_and_active_session_before_any_move(self):
        for tared, session in [(False, False), (False, True), (True, False)]:
            with self.subTest(tared=tared, session=session):
                runner = MacroRunner()
                runner.printer['gcode_macro _INDX_LOAD_CELL_CALIBRATION']['tared'] = tared
                if session:
                    runner.printer['gcode']['commands'].update({name: {} for name in ('TARE', 'CALIBRATE', 'ACCEPT', 'ABORT')})
                with self.assertRaises(ValueError):
                    runner.run('INDX_LOAD_CELL_CALIBRATE_APPLY')
                self.assertEqual([], runner.events)

    def test_apply_rejects_low_motor_current_before_motion(self):
        runner = MacroRunner(run_current=0.5)
        runner.run('INDX_LOAD_CELL_CALIBRATE')
        runner.events.clear()
        with self.assertRaises(ValueError):
            runner.run('INDX_LOAD_CELL_CALIBRATE_APPLY')
        self.assertEqual([], runner.events)

    def test_calibration_lock_rejects_low_current_before_motion(self):
        runner = MacroRunner(run_current=0.5)
        runner.run('INDX_LOAD_CELL_CALIBRATE')
        runner.events.clear()
        with self.assertRaises(ValueError):
            runner.run('INDX_LATCH_CLOSE')
        self.assertEqual([], runner.events)

    def test_latch_rejects_other_active_extruder_before_changing_rotation(self):
        runner = MacroRunner()
        runner.printer['toolhead']['extruder'] = 'extruder1'
        with self.assertRaises(ValueError):
            runner.run('INDX_LATCH_OPEN')
        self.assertEqual([], runner.events)


if __name__ == '__main__':
    unittest.main()
