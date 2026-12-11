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
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
print(f"Verified and restored {len(members)} player files")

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
