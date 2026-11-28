"""Extract the already distributed Python bytecode from the Windows binary."""

import importlib.util

import marshal

from pathlib import Path

import sys

from PyInstaller.archive.readers import CArchiveReader, ZlibArchiveReader

exe = Path(sys.argv[1]).resolve()

target = Path(sys.argv[2]).resolve()

target.mkdir(parents=True, exist_ok=True)

archive_path = target.parent / 'published-app.pyz'

archive_path.write_bytes(CArchiveReader(str(exe)).extract('PYZ.pyz'))

archive = ZlibArchiveReader(str(archive_path))

count = 0

for name, entry in archive.toc.items():

    if name != 'prts_pets' and not name.startswith('prts_pets.'):

        continue

    kind = entry[0]

    parts = name.split('.')

    if kind == 3:

        package = target.joinpath(*parts)

        package.mkdir(parents=True, exist_ok=True)

        (package / '__init__.py').write_text('', encoding='utf-8')

        continue

    if kind == 1:

        output = target.joinpath(*parts, '__init__.pyc')

    elif kind == 0:

        output = target.joinpath(*parts).with_suffix('.pyc')

    else:

        raise RuntimeError(f'Unexpected archive type: {name} ({kind})')

    output.parent.mkdir(parents=True, exist_ok=True)

    output.write_bytes(importlib.util.MAGIC_NUMBER + bytes(12) + marshal.dumps(archive.extract(name)))

    count += 1

archive_path.unlink()

print(f'Extracted {count} compiled application modules')
