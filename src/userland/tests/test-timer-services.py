"""Validate timer service staging without an Apple image or connected device."""
import importlib.util
from pathlib import Path
import plistlib
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('timer_services', Path(__file__).resolve().parents[1] / 'stage-timer-services.py')
timer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(timer)


class TimerServicesTest(unittest.TestCase):
    def test_native_events_survive_and_missing_program_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            image, root = Path(folder) / 'image', Path(folder) / 'root'
            program = '/System/Library/PrivateFrameworks/MobileTimer.framework/Executables/mobiletimerd'
            executable = image / 'rootfs' / program.lstrip('/')
            executable.parent.mkdir(parents=True)
            executable.write_bytes(b'test fixture')
            source = image / 'rootfs/System/Library/LaunchDaemons/com.apple.mobiletimerd.plist'
            source.parent.mkdir(parents=True)
            stock = dict(Label=timer.LABEL, UserName='mobile', ProgramArguments=[program],
                         RunAtLoad=True, EnablePressuredExit=True,
                         LaunchEvents={'com.apple.alarm': True, 'com.apple.notifyd.matching': {'time': {'Notification': 'time'}}},
                         MachServices={'com.apple.MobileTimer.alarmserver': True, 'com.apple.MobileTimer.timerserver': True})
            source.write_bytes(plistlib.dumps(stock))
            unrelated = root / 'LaunchDaemons/other.plist'
            unrelated.parent.mkdir(parents=True)
            unrelated.write_bytes(b'existing')
            target = timer.stage(image, root)
            result = plistlib.loads(target.read_bytes())
            self.assertEqual({k: result[k] for k in stock}, stock)
            self.assertEqual(unrelated.read_bytes(), b'existing')
            snapshot = target.read_bytes()
            timer.stage(image, root)
            self.assertEqual(snapshot, target.read_bytes())
            for invalid in (dict(Disabled=True), dict(RunAtLoad=False), dict(LaunchEvents={}),
                            dict(MachServices={'com.apple.MobileTimer.alarmserver': True})):
                with self.subTest(invalid=invalid):
                    source.write_bytes(plistlib.dumps({**stock, **invalid}))
                    with self.assertRaises(AssertionError):
                        timer.stage(image, root)
                    self.assertEqual(snapshot, target.read_bytes())
            source.write_bytes(plistlib.dumps(stock))
            executable.unlink()
            with self.assertRaises(AssertionError):
                timer.stage(image, root)
            self.assertEqual(snapshot, target.read_bytes())


if __name__ == '__main__':
    unittest.main()
