"""Create synthetic, temporary images for GUI acceptance on a clean macOS VM."""

import json

from pathlib import Path

import sys

import zipfile

from PySide6.QtGui import QColor, QImage

profile = Path(sys.argv[1]).resolve()

root = profile / 'resources-v2'

logo = root / 'shared/icons/prts-pets.png'

logo.parent.mkdir(parents=True, exist_ok=True)

logo.write_bytes(Path('mac-binary-work/bootstrap/prts-pets.png').read_bytes())

role = sys.argv[2] if len(sys.argv)>2 else 'lappland_alter'

recipe = json.loads(Path('mac-binary-work/bootstrap/bootstrap.json').read_text('utf-8'))

folder = root / 'characters' / role

folder.mkdir(parents=True, exist_ok=True)

image = QImage(64, 64, QImage.Format.Format_ARGB32)

image.fill(QColor(80, 130, 170, 255))

temporary = profile / 'synthetic.webp'

assert image.save(str(temporary), 'WEBP')

webp = temporary.read_bytes()

temporary_png = profile / 'synthetic.png'

assert image.save(str(temporary_png), 'PNG')

png = temporary_png.read_bytes()

for relative in recipe['required'][role]:

    target = folder / relative

    target.parent.mkdir(parents=True, exist_ok=True)

    if target.suffix == '.rfa':

        with zipfile.ZipFile(target, 'w') as z:

            z.writestr('0000.webp', webp)

            z.writestr('metadata.json', '{}')

    elif target.suffix == '.png':

        target.write_bytes(png)

    else:

        raise ValueError(relative)

for key, text in recipe['files'].items():

    if key.startswith(f'characters/{role}/skins/') and key.endswith('/skin.json'):

        row = json.loads(text)

        row['standing_height'] = 64

        row['envelope'] = [-32, -64, 32, 0]

        row.pop('movement_envelope', None)

        for action, clip in row['animations'].items():

            clip.update(frames=1, fps=1, crop=[0, 0, 64, 64], anchor=[32, 64], scale=1, head_y=-60,

                        loop=action not in ('interact', 'special'))

            clip.pop('support', None)
            clip.pop('support_track', None)
            clip['motion_bounds'] = [-32,-64,32,0]

        target = root / key

        target.parent.mkdir(parents=True, exist_ok=True)

        target.write_text(json.dumps(row, ensure_ascii=False), 'utf-8')

(folder / '.ready').write_text(recipe['character_revisions'][role], 'utf-8')

furniture = json.loads(recipe['files']['shared/furniture/catalog.json'])

for row in furniture['items']:

    target = root / 'shared/furniture' / row['image']

    target.parent.mkdir(parents=True, exist_ok=True)

    target.write_bytes(png)

(profile / 'settings.json').write_text(json.dumps({'character': role, 'skin': 'default', 'voice': False,

    'voice_language': 'zh', 'startup': False, 'mode': 'idle'}), 'utf-8')

print('Synthetic fixture prepared')
