"""Repackage a compiled Windows package for macOS without project sources."""

import hashlib

import importlib.metadata

import json

import os

from pathlib import Path

import shutil

import subprocess

import sys

import zipfile

import certifi

ROOT = Path.cwd()

WORK = ROOT / 'mac-binary-work'

WORK.mkdir(exist_ok=True)

ARCHIVE = ROOT / 'windows-build-input.zip'

EXPECTED_SHA256 = 'e0035889de7ab6609eb8953db24b62c2ab46079abf083fe6d3717be3e294b782'

assert hashlib.sha256(ARCHIVE.read_bytes()).hexdigest() == EXPECTED_SHA256

def run(*args):

    subprocess.run([str(value) for value in args], cwd=ROOT, check=True)

bootstrap = WORK / 'bootstrap'

bootstrap.mkdir(exist_ok=True)

with zipfile.ZipFile(ARCHIVE) as z:

    assert z.testzip() is None

    prefix = 'PRTS Pets/'

    exe = WORK / 'portable.exe'

    exe.write_bytes(z.read(prefix + 'PRTS Pets.exe'))

    for name in ('bootstrap.json', 'renderer.bin', 'prts-pets.png', 'app-version.json', 'wisadel-action-departure.wav', 'workbench-home.png', 'workbench-model.png'):

        (bootstrap / name).write_bytes(z.read(prefix + '_internal/' + name))

    for name in ('reminder.wav','source.json','Kenney-CC0.txt'):
        destination=bootstrap/'sounds'/name
        destination.parent.mkdir(parents=True,exist_ok=True)
        destination.write_bytes(z.read(prefix+'_internal/sounds/'+name))
    metadata=json.loads((bootstrap/'sounds/source.json').read_bytes())
    assert hashlib.sha256((bootstrap/'sounds/reminder.wav').read_bytes()).hexdigest()==metadata['sha256']

    manuals = [name for name in z.namelist() if name.startswith(prefix) and name.count('/') == 1 and name.endswith('.pdf')]
    assert len(manuals) == 1
    (bootstrap / Path(manuals[0]).name).write_bytes(z.read(manuals[0]))
    for name in z.namelist():

        if name.startswith(prefix + 'licenses/') and not name.endswith('/'):

            relative = Path(name).relative_to(prefix)

            target = bootstrap / relative

            target.parent.mkdir(parents=True, exist_ok=True)

            target.write_bytes(z.read(name))

version = json.loads((bootstrap / 'app-version.json').read_text('utf-8'))

assert version['version'] == '3.3.1'

assert version['repository'] == 'Scoratia/prts-pets-releases'

assert version['signing_public_key']

shutil.copy2(certifi.where(), bootstrap / 'cacert.pem')

license_paths = [p for p in importlib.metadata.distribution('certifi').files or () if Path(p).name.lower() == 'license']

assert license_paths

license_target = bootstrap / 'licenses/certifi/LICENSE'

license_target.parent.mkdir(parents=True, exist_ok=True)

shutil.copy2(importlib.metadata.distribution('certifi').locate_file(license_paths[0]), license_target)

run(sys.executable, ROOT / 'mac-builder/extract_compiled_app.py', exe, WORK / 'compiled')

iconset = WORK / 'app.iconset'

iconset.mkdir(exist_ok=True)

for size in (16, 32, 64, 128, 256, 512):

    run('/usr/bin/sips', '-z', size, size, bootstrap / 'prts-pets.png', '--out', iconset / f'icon_{size}x{size}.png')

    if size <= 256:

        run('/usr/bin/sips', '-z', size * 2, size * 2, bootstrap / 'prts-pets.png', '--out', iconset / f'icon_{size}x{size}@2x.png')

icon = WORK / 'app.icns'

run('/usr/bin/iconutil', '-c', 'icns', '-o', icon, iconset)

spec = WORK / 'portable.spec'

spec.write_text('''from pathlib import Path\nroot=Path.cwd()\nwork=root/'mac-binary-work'\nboot=work/'bootstrap'\nicon=work/'app.icns'\na=Analysis([str(root/'mac-builder/entry.py')],pathex=[str(work/'compiled')],binaries=[],datas=[(str(p),str(p.relative_to(boot).parent)) for p in sorted(boot.rglob('*')) if p.is_file()],hiddenimports=['_cffi_backend','prts_pets.modules.update_signing'],hookspath=[],hooksconfig={},runtime_hooks=[],excludes=['numpy','PIL','pytest','imageio_ffmpeg','PySide6.QtQml','PySide6.QtQuick','PySide6.QtOpenGL'],noarchive=False)\ndef needed(entry):\n    key=entry[0].replace('\\\\','/').lower(); name=Path(key).name\n    if '/plugins/platforms/' in key: return name=='libqcocoa.dylib'\n    if '/plugins/imageformats/' in key: return name in ('libqwebp.dylib','libqpng.dylib','libqico.dylib')\n    if '/plugins/tls/' in key or '/plugins/networkinformation/' in key: return False\n    return True\na.binaries=[entry for entry in a.binaries if needed(entry)]\npyz=PYZ(a.pure)\nexe=EXE(pyz,a.scripts,[],exclude_binaries=True,name='PRTS Pets',debug=False,bootloader_ignore_signals=False,strip=False,upx=False,console=False,icon=str(icon),target_arch='universal2')\ncoll=COLLECT(exe,a.binaries,a.datas,strip=False,upx=False,name='PRTS Pets')\napp=BUNDLE(coll,name='PRTS Pets.app',icon=str(icon),bundle_identifier='com.scoratia.PRTSPets',info_plist={'CFBundleDisplayName':'PRTS Pets','CFBundleShortVersionString':'3.3.1','CFBundleVersion':'3.3.1','LSUIElement':True,'NSHighResolutionCapable':True,'LSApplicationCategoryType':'public.app-category.utilities'})\n''', 'utf-8')

run(sys.executable, '-m', 'PyInstaller', '--clean', '--noconfirm', '--distpath', ROOT / 'mac-dist', '--workpath', WORK / 'pyinstaller', spec)

app = ROOT / 'mac-dist/PRTS Pets.app'

binary = app / 'Contents/MacOS/PRTS Pets'

assert binary.is_file()

architectures = subprocess.check_output(['/usr/bin/lipo', '-info', str(binary)], text=True)

assert 'x86_64' in architectures and 'arm64' in architectures, architectures

run('/usr/bin/codesign', '--verify', '--deep', '--strict', app)

print('Verified app code signature and architectures:', architectures.strip())
