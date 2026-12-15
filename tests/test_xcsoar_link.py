"""Exercise the actual TCP output of the bridge with synthetic simulator replies."""
import base64
import socket
import unittest
from unittest.mock import Mock, patch
from engine import xcsoar


class XCSoarLink(unittest.TestCase):
    def test_loopback_variants_pause_and_aircraft_change(self):
        refs = list(xcsoar.REFS.items())
        sample = dict(day=0, msl=2000, lat=45, lon=-7, ground=25, track=15,
                      tas=30, pressure=6500, te=-120)
        frames = [dict(sample, acf=base64.b64encode(acf).decode(), glider=int(acf!=b'other.acf'), utc=utc, paused=paused)
                  for acf, utc, paused in [(b"other.acf", 1, 0), (b"JS3.acf", 2, 0),
                                           (b"JS3.acf", 2, 1), (b"JS3_RES.acf", 3, 0), (b"ASK21.acf", 4, 0)]]
        replies = [[dict(id=i, name=name) for i, (_, name) in enumerate(refs)]]
        replies.extend(frame[key] for frame in frames for key, _ in refs)
        stop = Mock()
        stop.is_set.side_effect = [False] * len(frames) + [True]
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen(1)
            with socket.create_connection(listener.getsockname(), timeout=3) as device:
                transmitter, _ = listener.accept()
                with transmitter, patch.object(xcsoar, "read_sim", side_effect=replies), \
                        patch.object(xcsoar, "report") as status:
                    xcsoar.feed(transmitter, stop)
                with device.makefile("rb") as receiver:
                    data = receiver.read()
        self.assertEqual([call.args[0] for call in status.call_args_list],
                         ["Load a glider", "Connected", "Paused", "Connected", "Connected"])
        self.assertEqual(data, b"".join(xcsoar.stream(frames[i]) for i in (1,3,4)))
        self.assertEqual(data.count(b"\r\n"), 9)
        self.assertIn(b"$GPGGA,000002.000,4500.00000,N,00700.00000,W", data)
        self.assertIn(b"$LXWP0,N,108.00,1981.2,-0.61", data)
