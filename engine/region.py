"""Read local XCSoar vector layers. No online tiles or simulator location uploads."""
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import urllib.request
from zipfile import ZipFile

REGIONS = {
    'YPAD': ('AUS_ADELAIDE', -34.75, 138.7, '1bb7e7d57ba6d2965c1a33aa50d0718d81b68ef62b47ef3aedc4877e54cf6708'),
    'LIMW': ('ALPS', 45.738, 7.37, '8ca6ea1a040bd874cf04876c2de40bf25db755a53c182ec926766f59d811c2c5'),
}
HOME = Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'SoaringLab' / 'XCSoarData' / 'maps'


def records(buf):
    offset = 100
    while offset < len(buf):
        length = struct.unpack_from('>I', buf, offset + 4)[0] * 2
        offset += 8
        if length < 4 or offset + length > len(buf):
            raise ValueError('Invalid shape length')
        yield memoryview(buf)[offset:offset+length]
        offset += length


def region(site, download=False, folder=HOME, terrain=False):
    name, lat, lon, checksum = REGIONS[site]
    path = folder / (name + '.xcm')
    if not path.exists() and download:
        folder.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen('https://download.xcsoar.org/source/map/region/' + path.name, timeout=30) as stream:
            raw = stream.read(42000000)
        if hashlib.sha256(raw).hexdigest() != checksum:
            raise ValueError('The official map has changed. Download cancelled.')
        with tempfile.NamedTemporaryFile(dir=folder, delete=False) as tmp:
            tmp.write(raw)
        try:
            if not path.exists():
                os.replace(tmp.name, path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)
    if not path.is_file():
        return None
    if path.is_symlink() or path.stat().st_size > 42000000 or hashlib.sha256(path.read_bytes()).hexdigest() != checksum:
        raise ValueError('Local map differs from the supported version. Your file was left in place.')
    result = {'places': [], 'shapes': []}
    with ZipFile(path) as archive:
        if terrain:
            transform = [float(v) for v in archive.read('terrain.j2w').split()]
            return json.dumps([*transform, lat, lon]).encode('ascii') + b'\n' + archive.read('terrain.jp2')
        for i, layer in enumerate(('city_area', 'water_area', 'water_line', 'roadmedium_line', 'roadbig_line',
                                   'city_point', 'town_point', 'suburb_point', 'village_point')):
            if i >= 5:
                db = archive.read(layer + '.dbf')
                start, stride = struct.unpack_from('<HH', db, 8)
            for index, data in enumerate(records(archive.read(layer + '.shp'))):
                kind, = struct.unpack_from('<I', data)
                if kind == 1 and i >= 5:
                    x, y = struct.unpack_from('<dd', data, 4)
                    if abs(x-lon) < 1.8 and abs(y-lat) < 1.25:
                        pos = start + index * stride
                        label = db[pos+1:pos+stride].decode('utf-8','replace').strip()
                        result['places'].append([i, round(y,5), round(x,5), label])
                elif kind in (3, 5) and i < 5:
                    left, bottom, right, top, parts, count = struct.unpack_from('<4dII', data, 4)
                    if right < lon-1.8 or left > lon+1.8 or top < lat-1.25 or bottom > lat+1.25:
                        continue
                    indices = (*struct.unpack_from('<%dI' % parts, data, 44), count)
                    for a, b in zip(indices, indices[1:]):
                        coords = struct.unpack_from('<%dd' % ((b-a)*2), data, 44+parts*4+16*a)
                        result['shapes'].append([i, [round(c,5) for c in coords]])
    return result


if __name__ == '__main__':
    if '--terrain' in sys.argv:
        sys.stdout.buffer.write(region(sys.argv[1], terrain=True) or b'')
        sys.exit(0)
    try:
        print(json.dumps(region(sys.argv[1], '--download' in sys.argv), separators=(',',':')))
    except Exception as error:
        print(json.dumps({'error': str(error)}))
