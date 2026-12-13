"""Stage one official XCSoar Windows release without changing the bundled copy."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
import urllib.request
import zipfile

def version(value):
    if not re.fullmatch(r'v?\d{1,4}\.\d{1,4}(\.\d{1,4})?',value):
        raise ValueError('Unsupported version')
    return tuple(int(x) for x in (value.lstrip("v").split(".")+["0"])[:3])

def unpack(archive, folder, expected):
    if hashlib.sha256(archive.read_bytes()).hexdigest()!=expected:
        raise ValueError("Release SHA-256 mismatch")
    with zipfile.ZipFile(archive) as z:
        if sum(f.file_size for f in z.infolist())>256_000_000:
            raise ValueError('Oversized release')
        for entry in z.infolist():
            parts=entry.filename.rstrip('/').split('/')
            if any(x in ('','.','..') or ':' in x or '\\' in x for x in parts):
                raise ValueError('Unexpected release path')
        if 'XCSoar.exe' not in z.namelist():
            raise ValueError('No XCSoar.exe')
        z.extractall(folder)

def stage(root,tag):
    version(tag)
    request=urllib.request.Request("https://api.github.com/repos/XCSoar/XCSoar/releases/latest",
                                   headers={"User-Agent":"Soaring-Lab"})
    with urllib.request.urlopen(request,timeout=15) as response:
        data=json.load(response)
    if data['tag_name']!=tag or data['draft'] or data['prerelease']:
        raise ValueError("Release changed. Check again.")
    filename="XCSoar-WIN64OPENGL.zip"
    asset=next(a for a in data['assets'] if a['name']==filename)
    digest=asset.get('digest') or ''
    if not re.fullmatch('sha256:[0-9a-f]{64}',digest):
        raise ValueError("Missing official digest")
    root.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root) as t:
        path=Path(t)/filename
        url="https://github.com/XCSoar/XCSoar/releases/download/"+tag+"/"+filename
        with urllib.request.urlopen(url,timeout=90) as stream, path.open('wb') as output:
            if not stream.url.startswith("https://"):
                raise ValueError("Insecure release URL")
            while chunk:=stream.read(1048576):
                if output.tell()+len(chunk)>96_000_000:
                    raise ValueError("Oversized download")
                output.write(chunk)
        temp=Path(t)/'payload'
        unpack(path,temp,digest[7:])
        target=root/tag
        if target.exists():
            if (target/'XCSoar.exe').read_bytes()!=(temp/'XCSoar.exe').read_bytes():
                raise ValueError("Local copy differs")
        else:
            temp.rename(target)
        return target

if __name__=='__main__':
    print(stage(Path(sys.argv[1]),sys.argv[2]))
