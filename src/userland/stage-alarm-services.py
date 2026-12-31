#!/usr/bin/env python3
"""Register Apple's native event monitor, which publishes com.apple.alarm."""
from pathlib import Path
import plistlib
import sys

LABEL = 'com.apple.UserEventAgent-System'


def stage(sysimage, root):
    source = Path(sysimage) / 'rootfs/System/Library/LaunchDaemons' / (LABEL + '.plist')
    job = plistlib.loads(source.read_bytes())
    # Input validation must run even when the build uses PYTHONOPTIMIZE.
    if job.get('Label') != LABEL or job.get('EventMonitor') is not True:
        raise AssertionError('Expected the system alarm event monitor')
    if job.get('KeepAlive') is not True or job.get('Disabled'):
        raise AssertionError('Alarm event monitor must stay enabled')
    if job.get('ProgramArguments') != ['/usr/libexec/UserEventAgent', '(System)']:
        raise AssertionError('Unexpected system UserEventAgent arguments')
    if not (Path(sysimage) / 'rootfs/usr/libexec/UserEventAgent').is_file():
        raise AssertionError('Missing UserEventAgent')
    plugin = Path(sysimage) / 'rootfs/System/Library/UserEventPlugins/com.apple.alarm.plugin'
    info = plistlib.loads((plugin / 'Info.plist').read_bytes())
    if info.get('XPCEventModuleInitializer') != 'init_alarm_module':
        raise AssertionError('Unexpected alarm plugin initializer')
    if not (plugin / info.get('CFBundleExecutable', '')).is_file():
        raise AssertionError('Missing alarm plugin executable')
    job['StandardErrorPath'] = job['StandardOutPath'] = '/dev/console'
    destination = Path(root) / 'LaunchDaemons' / source.name
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(plistlib.dumps(job, fmt=plistlib.FMT_BINARY))
    destination.chmod(0o644)
    return destination


if __name__ == '__main__':
    stage(*sys.argv[1:])
