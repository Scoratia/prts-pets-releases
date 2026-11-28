"""Run the previous portable app's updater against the public release."""
from concurrent.futures import ThreadPoolExecutor
import json
import sys
import time

from prts_pets.modules.updater import UpdateError, check_latest
from prts_pets.version import UPDATE_PUBLIC_KEY, UPDATE_REPOSITORY, __version__

assert __version__ == '3.2.11'
manifest = json.loads((user_dir/'verified-v330.json').read_bytes())
assert manifest['version'] == '3.3.0'


def check(platform, system):
    for attempt in range(4):
        try:
            choice = check_latest(UPDATE_REPOSITORY, __version__, UPDATE_PUBLIC_KEY, system)
        except UpdateError:
            choice = None
        if choice and choice['version'] == manifest['version']:
            assert choice['platform'] == platform
            keys = ('file', 'size', 'sha256')
            assert all(choice[key] == manifest['packages'][platform][key] for key in keys)
            assert check_latest(UPDATE_REPOSITORY, manifest['version'], UPDATE_PUBLIC_KEY, system) is None
            return platform, choice['file']
        if attempt < 3:
            time.sleep(5)
    raise AssertionError(f'Public v3.3.0 was not selected for {platform}')


if sys.platform == 'darwin':
    choices = dict([check('macos', sys.platform)])
else:
    with ThreadPoolExecutor(2) as pool:
        tasks = [pool.submit(check, platform, system)
                 for platform, system in (('windows', 'win32'), ('macos', 'darwin'))]
        choices = dict(task.result() for task in tasks)
(user_dir/'public-updater.json').write_text(json.dumps(choices, ensure_ascii=False), 'utf-8')
app.quit()
