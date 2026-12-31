#!/usr/bin/env python3
"""Register the stock alarm/timer server hidden by the Polaris launchd overlay."""
from pathlib import Path
import plistlib
import sys

LABEL = 'com.apple.mobiletimerd'


def stage(sysimage, root):
    source = Path(sysimage) / 'rootfs/System/Library/LaunchDaemons' / (LABEL + '.plist')
    job = plistlib.loads(source.read_bytes())
    # Input validation must run even when the build uses PYTHONOPTIMIZE.
    if job.get('Label') != LABEL or job.get('UserName') != 'mobile' or job.get('Disabled'):
        raise AssertionError('Expected an enabled mobiletimerd job for mobile')
    for service in ('com.apple.MobileTimer.alarmserver', 'com.apple.MobileTimer.timerserver'):
        if not job.get('MachServices', {}).get(service):
            raise AssertionError(service)
    args = job.get('ProgramArguments')
    program = job.get('Program') or (args and args[0])
    if not program or not (Path(sysimage) / 'rootfs' / program.lstrip('/')).is_file():
        raise AssertionError(f'Missing mobiletimerd program: {program}')
    # Preserve Apple's startup and alarm/time-change/unlock events. This server
    # must reload saved alarms after boot, even before Clock is opened.
    if not job.get('RunAtLoad') or not job.get('LaunchEvents', {}).get('com.apple.alarm'):
        raise AssertionError('Missing mobiletimerd startup or alarm event')
    job['StandardErrorPath'] = '/dev/console'
    job['StandardOutPath'] = '/dev/console'
    destination = Path(root) / 'LaunchDaemons' / source.name
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(plistlib.dumps(job, fmt=plistlib.FMT_BINARY))
    destination.chmod(0o644)
    return destination


if __name__ == '__main__':
    stage(*sys.argv[1:])
