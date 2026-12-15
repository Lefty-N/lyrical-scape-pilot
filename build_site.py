"""Restore the exact reviewed runtime files for GitHub Pages; no dependencies."""
from pathlib import Path
import hashlib, json, tarfile

root = Path(__file__).resolve().parent
manifest = json.loads((root / 'bundle.json').read_text())
archive = root / 'site.tar.gz'
digest = hashlib.sha256()
with archive.open('wb') as output:
    for part in manifest['parts']:
        name = part['name']
        assert Path(name).name == name and name.startswith('site.part')
        data = (root / name).read_bytes()
        assert len(data) == part['bytes']
        assert hashlib.sha256(data).hexdigest() == part['sha256'], name
        digest.update(data)
        output.write(data)
assert digest.hexdigest() == manifest['archive_sha256']
destination = root / 'public'
destination.mkdir(exist_ok=True)
with tarfile.open(archive, 'r:gz') as source:
    members = source.getmembers()
    assert len(members) == len(manifest['files'])
    assert {m.name for m in members} == set(manifest['files'])
    for member in members:
        path = Path(member.name)
        assert member.isfile() and not path.is_absolute() and '..' not in path.parts
        target = destination / path
        assert target.resolve().is_relative_to(destination.resolve())
        data = source.extractfile(member).read()
        assert hashlib.sha256(data).hexdigest() == manifest['files'][member.name]
        if member.name == 'web_pilot_v46/video/intro-web-v46.mp4':
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
print(f"Verified base bundle of {len(members)} player files")

# Small runtime updates avoid re-uploading unchanged video bundles.
updates = root / 'runtime-overrides.json'
if updates.is_file():
    patches = json.loads(updates.read_text())
    for name, patch in patches.items():
        assert name in manifest['files'] and Path(name).suffix in {'.js', '.css', '.html'}
        target = destination / name
        assert hashlib.sha256(target.read_bytes()).hexdigest() == patch['base_sha256']
        data = patch['text'].encode('utf-8')
        assert hashlib.sha256(data).hexdigest() == patch['sha256']
        target.write_bytes(data)
    print(f"Verified and applied {len(patches)} runtime updates")

# User-supplied final song, kept byte-for-byte without re-encoding.
import base64
song_parts = ['audio-fin-000.txt', 'audio-fin-001.txt', 'audio-fin-002.txt', 'audio-fin-003.txt', 'audio-fin-004.txt', 'audio-fin-005.txt', 'audio-fin-006.txt', 'audio-fin-007.txt', 'audio-fin-008.txt', 'audio-fin-009.txt', 'audio-fin-010.txt']
final_audio = base64.b64decode(''.join((root / name).read_text().strip() for name in song_parts), validate=True)
assert hashlib.sha256(final_audio).hexdigest() == '8a001ca613ef6aa2d5ee0325db4b4247f3dc1e85312943425108798101799715'
final_target = destination / 'song_fin_v49/audio/lost-memory-fin.mp3'
final_target.parent.mkdir(parents=True, exist_ok=True)
final_target.write_bytes(final_audio)
print('Verified and copied final LOST MEMORY audio')

# Reviewed runtime assets added after the original bundle (no production internals).
extra_manifest = root / 'runtime-assets.json'
if extra_manifest.is_file():
    assets = json.loads(extra_manifest.read_text())
    for name, expected in assets.items():
        relative = Path(name)
        assert not relative.is_absolute() and '..' not in relative.parts
        assert relative.as_posix() == name and relative.suffix in {'.jpg', '.jpeg', '.png', '.webp', '.css'}
        source = root / 'runtime-assets' / relative
        target = destination / relative
        assert source.resolve().is_relative_to((root / 'runtime-assets').resolve())
        assert target.resolve().is_relative_to(destination.resolve()) and not target.exists()
        data = source.read_bytes()
        assert len(data) == expected['bytes'] and len(data) <= 5 * 1024 * 1024
        assert hashlib.sha256(data).hexdigest() == expected['sha256'], name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    print(f'Verified and copied {len(assets)} reviewed runtime assets')

# Reassemble the reviewed introduction. Keep the unchanged ending from the base bundle.
intro = destination / 'phone_v56/intro-v56.mp4'
intro.parent.mkdir(exist_ok=True)
intro_digest = hashlib.sha256()
with intro.open('wb') as output:
    for n in range(9):
        data = (root / f'phone-v56/intro.part{n:03d}').read_bytes()
        intro_digest.update(data)
        output.write(data)
assert intro_digest.hexdigest() == '4a37d5b2117d3a57655070cf2f15d1cba187019cf6284430c45d6b9fc0494a2a'
print('Verified intro v56')
