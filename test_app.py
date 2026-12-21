"""Exercise the local HTTP workflow without touching the shipped database."""
import json
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent


class AppTest(unittest.TestCase):
    def test_delivery_history(self):
        with tempfile.TemporaryDirectory() as folder:
            database = Path(folder) / "test.sqlite"
            shutil.copyfile(ROOT / "studio.sqlite", database)
            import socket
            with socket.socket() as sock:
                sock.bind(("127.0.0.1", 0))
                port = sock.getsockname()[1]
            base = f"http://127.0.0.1:{port}"
            server = subprocess.Popen(
                [sys.executable, str(ROOT / "app.py"), "--db", str(database),
                 "--port", str(port)], stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            try:
                for _ in range(60):
                    try:
                        with urlopen(base + "/api/order", timeout=1) as response:
                            before = json.load(response)
                        break
                    except URLError:
                        time.sleep(.1)
                else:
                    self.fail("Server did not start")
                with urlopen(base) as response:
                    self.assertIn(b"MusicOrder", response.read())
                number = max(v["version"] for v in before["versions"]) + 1
                def upload(data, version):
                    return urlopen(Request(base + "/api/revision", data=data, headers={
                        "Content-Type": "application/octet-stream",
                        "X-Version": str(version), "X-Filename": "test.wav"
                    }))
                mono = (ROOT / "menu_v1.wav").read_bytes()
                stereo = (ROOT / "menu_v2.wav").read_bytes()
                with upload(mono, number) as response:
                    self.assertEqual(response.status, 201)
                    self.assertEqual(json.load(response)["codes"], ["CHANNELS"])
                with upload(stereo, number + 1) as response:
                    self.assertEqual(json.load(response)["codes"], [])
                with self.assertRaises(HTTPError) as duplicate:
                    upload(stereo, number)
                self.assertEqual(duplicate.exception.code, 409)
                with self.assertRaises(HTTPError) as truncated:
                    upload(stereo[:-4], number + 2)
                self.assertEqual(truncated.exception.code, 400)
                with urlopen(base + "/api/order") as response:
                    after = json.load(response)
                self.assertEqual(after["versions"][:-2], before["versions"])
                self.assertEqual(after["versions"][-2]["codes"], ["CHANNELS"])
                self.assertEqual(after["versions"][-1]["codes"], [])
                print("HTTP: rejected mono, accepted stereo, duplicate and truncated rejected; history retained")
            finally:
                server.terminate()
                server.wait(timeout=10)


if __name__ == "__main__":
    unittest.main()
