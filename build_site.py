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
        if member.name in ('CREDITS.txt','father_voice_v21/audio/apple-v21.wav','father_voice_v21/audio/soup-v21.wav','father_acting_v25/audio/night-v25.wav','web_pilot_v46/video/intro-web-v46.mp4', 'web_pilot_v46/video/ending-web-v46.mp4', 'gradient_v44/video/teaser-mobile-v44.mp4'):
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


movies = {'teaser': {'sha256': '645c58255c902c2a092703189d540a5ec47f402d02ef77d6070c0e3e6edc5163', 'count': 3, 'bytes': 19157517}, 'intro': {'sha256': '18926d0aa254c89c3780f45cf6e81aff0eb63f4a6736dcf94ba663469373e91a', 'count': 9, 'bytes': 102731186}, 'ending': {'sha256': '572a38a97dc203d06b93775ea6e3796e483b484c118db2e9a8899e393201ea14', 'count': 9, 'bytes': 98394452}, 'mv': {'sha256': '653d95f5fd2f0d804a3af87be9c2de80961026ae2fe1e8fb65a833a44f6ed3de', 'count': 7, 'bytes': 81465824}}
outdir = destination / 'cinema_v63/video'
outdir.mkdir(exist_ok=True, parents=True)
for key,record in movies.items():
    digest = hashlib.sha256()
    with (outdir / (key+'.mp4')).open('wb') as stream:
        for i in range(record['count']):
            chunk = (root / f'cinema-v63/{key}.part{i:03d}').read_bytes()
            digest.update(chunk)
            stream.write(chunk)
        assert stream.tell() == record['bytes']
    assert digest.hexdigest() == record['sha256']
    print('Verified',key)

for name, expected in {'CREDITS.txt': '16d1a00b884da58ab5e105b1a3af86caf00e91d4061f163ee44d1887c1672cfb', 'memo_v65/audio/soup.wav': 'd8d6454c1b3610e56379db6705524b4b9c4b77776cb13fbb425af44e424fe706', 'memo_v65/audio/night.wav': 'c23ed34bd5921142a070b30d5d931e7a2101282c20895f6b9b252d344e838020', 'memo_v65/audio/apple.wav': '6496d3f8477ad669cc5202e2537e74eef9b5134f8bd92b3b9ce2c74cf500e7e2'}.items():
    data = (root / name).read_bytes()
    assert hashlib.sha256(data).hexdigest() == expected
    target = destination / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
