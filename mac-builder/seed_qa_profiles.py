"""Seed two synthetic role caches and one legacy profile on the Mac runner."""
import json
from pathlib import Path
import subprocess
import sys
from time import time

profile = Path(sys.argv[1])
for role in ('wisadel', 'rafiela'):
    subprocess.run([sys.executable, 'mac-builder/prepare_fixture.py', str(profile), role], check=True)

(profile/'settings.json').write_text(json.dumps({
    'character': 'wisadel', 'mode': 'idle', 'height': 145, 'startup': False, 'voice': False,
}), 'utf-8')
(profile/'update-state.json').write_text(json.dumps({'last_check': time()}), 'utf-8')
