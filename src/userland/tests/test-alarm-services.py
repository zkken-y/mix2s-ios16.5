"""Verify the native event publisher and reject missing alarm modules."""
import importlib.util
from pathlib import Path
import plistlib
import tempfile
import unittest

W = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('alarm_stage', W / 'stage-alarm-services.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class AlarmServiceTests(unittest.TestCase):
    def test_native_monitor_and_plugin_required(self):
        with tempfile.TemporaryDirectory() as folder:
            image, root = Path(folder) / 'image', Path(folder) / 'root'
            fs = image / 'rootfs'
            exe = fs / 'usr/libexec/UserEventAgent'
            exe.parent.mkdir(parents=True)
            exe.write_bytes(b'native-fixture')
            plugin = fs / 'System/Library/UserEventPlugins/com.apple.alarm.plugin'
            plugin.mkdir(parents=True)
            (plugin / 'Info.plist').write_bytes(plistlib.dumps(dict(XPCEventModuleInitializer='init_alarm_module', CFBundleExecutable='com.apple.alarm')))
            binary = plugin / 'com.apple.alarm'
            binary.write_bytes(b'alarm-fixture')
            stock = dict(Label=module.LABEL, EventMonitor=True, KeepAlive=True, EnableTransactions=True,
                         ProgramArguments=['/usr/libexec/UserEventAgent', '(System)'],
                         MachServices={'com.apple.xpc.activity.control': True})
            job = fs / 'System/Library/LaunchDaemons' / (module.LABEL + '.plist')
            job.parent.mkdir(parents=True)
            job.write_bytes(plistlib.dumps(stock))
            dest = module.stage(image, root)
            data = dest.read_bytes()
            result = plistlib.loads(data)
            self.assertEqual({k: result[k] for k in stock}, stock)
            job.write_bytes(plistlib.dumps({**stock, 'EventMonitor': False}))
            with self.assertRaises(AssertionError):
                module.stage(image, root)
            self.assertEqual(dest.read_bytes(), data)
            job.write_bytes(plistlib.dumps(stock))
            binary.unlink()
            with self.assertRaises(AssertionError):
                module.stage(image, root)
            self.assertEqual(dest.read_bytes(), data)


if __name__ == '__main__':
    unittest.main()
