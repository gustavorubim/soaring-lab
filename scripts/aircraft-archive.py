"""Create the Windows aircraft-only download from a verified desktop build."""
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

dist = Path("dist")
resources = dist / "win-unpacked/resources/aircraft"
manifest = json.loads((resources / "manifest.json").read_bytes())
version = json.loads(Path("package.json").read_bytes())["version"]
if manifest["platform"] != "win32" or manifest["revision"] != version:
    raise ValueError("Build the Windows desktop package first")
setup = dist / f"Soaring-Lab-{version}-x64-Setup.exe"
archive = dist / f"SoaringLab-JS3-{version}.zip"
with ZipFile(archive, "w", compression=ZIP_DEFLATED) as z:
    for entry in manifest["files"]:
        z.write(resources / "JS3" / entry["path"], "JS3/" + entry["path"])
with ZipFile(archive) as z:
    for entry in manifest["files"]:
        if sha256(z.read("JS3/" + entry["path"])).hexdigest() != entry["sha256"]:
            raise ValueError(entry["path"])
(dist / "SHA256SUMS.txt").write_text("".join(
    f"{sha256(file.read_bytes()).hexdigest()}  {file.name}\n" for file in (setup, archive)
), encoding="ascii", newline="\n")
print(archive, len(manifest["files"]), "verified aircraft files")
