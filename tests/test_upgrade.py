from engine.upgrade import version, unpack
from pathlib import Path
import hashlib, tempfile, unittest, zipfile

class TestUpgrade(unittest.TestCase):
    def test_version(self):
        self.assertGreater(version('v7.47'),version('7.46.1'))
        for v in ['../7.46','7.47-beta','7.4/foo','x7.1']:
            with self.assertRaises(ValueError):version(v)
    def test_staging(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/'test.zip'
            for name in ['XCSoar.exe','../escape','other.exe']:
                with zipfile.ZipFile(f,'w') as z:z.writestr(name,b'unit test')
                with self.assertRaises(ValueError):unpack(f,Path(t)/'out','1'*64)
                digest=hashlib.sha256(f.read_bytes()).hexdigest()
                if name=='XCSoar.exe':
                    unpack(f,Path(t)/'out',digest)
                    self.assertTrue((Path(t)/'out/XCSoar.exe').is_file())
                else:
                    with self.assertRaises(ValueError):unpack(f,Path(t)/'out',digest)
