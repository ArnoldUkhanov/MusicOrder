"""Build the example database and two original four-bar music cues."""
import math
import sqlite3
import struct
import wave
from pathlib import Path

from studio import submit

ROOT = Path(__file__).parent
CHORDS = [(62, 65, 69), (58, 62, 65), (60, 64, 67), (57, 61, 64)]
STEPS = (0, 2, 1, 2, 0, 1, 2, 1)


def synthesize(path, channels):
    rate = 48000
    with wave.open(str(path), "wb") as track:
        track.setparams((channels, 2, rate, 0, "NONE", "PCM"))
        for chord in CHORDS:
            bass = 440 * 2 ** ((chord[0] - 12 - 69) / 12)
            for step in STEPS:
                note = 440 * 2 ** ((chord[step] - 69) / 12)
                block = bytearray()
                for frame in range(rate // 4):
                    t = frame / rate
                    env = min(1, t / .008, (.25 - t) / .025) * math.exp(-7 * t)
                    lead = math.sin(math.tau * note * t)
                    low = math.sin(math.tau * bass * t)
                    left = int(env * (6500 * lead + 3200 * low))
                    right = int(env * (5300 * lead + 3900 * low))
                    block.extend(struct.pack("<h", left) if channels == 1
                                 else struct.pack("<hh", left, right))
                track.writeframesraw(block)


if __name__ == "__main__":
    database = ROOT / "studio.sqlite"
    if database.exists():
        raise SystemExit("Use a new folder or rename the existing database.")
    with sqlite3.connect(database) as db:
        db.executescript((ROOT / "schema.sql").read_text(encoding="utf-8"))
        for version in (1, 2):
            path = ROOT / f"menu_v{version}.wav"
            synthesize(path, version)
            print(version, submit(db, 229, version, path) or "PASS")
