"""Verify released files, optionally including a deployed aircraft tree."""
import json, hashlib, sys, zipfile
from pathlib import Path
resources = Path(sys.argv[1] if len(sys.argv)>1 else 'dist/win-unpacked/resources')
manifest=json.loads((resources/'aircraft/manifest.json').read_text())
for aircraft in [Path('aircraft/JS3'),resources/'aircraft/JS3',*map(Path,sys.argv[2:])]:
    for record in manifest['files']:
        p=aircraft/record['path']
        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=record['sha256']:
            raise RuntimeError(f"File missing or modified: {p}")
    print(aircraft,len(manifest['files']),'verified')
for name,folder in [('python','runtime'),('xcsoar','xcsoar')]:
    with zipfile.ZipFile(f'build/{name}.zip') as bundle:
        for f in bundle.infolist():
            if not f.is_dir() and bundle.read(f)!=(resources/folder/f.filename).read_bytes():
                raise RuntimeError(f.filename)
        print(name,len(bundle.namelist()),'verified')
if (resources/'xcsoar/source-7.46.1.zip').read_bytes()!=Path('build/xcsoar-source.zip').read_bytes():
    raise RuntimeError('XCSoar source archive mismatch')
print('XCSoar source archive verified')
