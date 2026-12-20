"""Run from the project directory after running demo.py (Python 3.8+, JDK 11+)."""
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

from passport import passport
from studio import check, inspect_wav, submit

root = Path(__file__).parent.resolve()
brief = (48000, 2, 16, 8)
cases = [
    ("stereo", inspect_wav(root / "menu_v2.wav"), "PASS"),
    ("mono", inspect_wav(root / "menu_v1.wav"), "CHANNELS"),
    ("rate", (44100, 2, 16, 352800), "RATE"),
    ("width", (48000, 2, 24, 384000), "BITS"),
    ("upper_limit", (48000, 2, 16, 384480), "PASS"),
    ("lower_limit", (48000, 2, 16, 383520), "PASS"),
    ("one_over", (48000, 2, 16, 384481), "DURATION"),
    ("one_under", (48000, 2, 16, 383519), "DURATION"),
    ("multiple", (44100, 1, 24, 0), "RATE,CHANNELS,BITS,DURATION"),
]
with tempfile.TemporaryDirectory() as output:
    subprocess.run(["javac", "-d", output, str(root / "Check.java")], check=True)
    for name, audio, expected in cases:
        java = subprocess.check_output(
            ["java", "-cp", output, "Check", *map(str, brief + audio)], text=True
        ).strip()
        python = ",".join(check(brief, audio)) or "PASS"
        assert python == java == expected, (name, python, java, expected)
        print(name, python, java)
    db = sqlite3.connect(":memory:")
    db.executescript((root / "schema.sql").read_text(encoding="utf-8"))
    submit(db, 229, 1, root / "menu_v1.wav")
    broken = Path(output) / "short.wav"
    broken.write_bytes((root / "menu_v2.wav").read_bytes()[:-4])
    for name, args, error in [
        ("duplicate", (229, 1, root / "menu_v2.wav"), sqlite3.IntegrityError),
        ("unknown", (999, 2, root / "menu_v2.wav"), ValueError),
        ("truncated", (229, 2, broken), ValueError),
    ]:
        try:
            submit(db, *args)
        except error:
            assert db.execute("SELECT COUNT(*) FROM revision").fetchone() == (1,)
            assert db.execute("SELECT code FROM finding").fetchall() == [("CHANNELS",)]
            print(name, "rollback OK")
        else:
            raise AssertionError(name)
    submit(db, 229, 2, root / "menu_v2.wav")
    report = passport(db, 229)
    assert report.index("Версия 1.") < report.index("Версия 2.")
    assert "CHANNELS" in report.split("Версия 2.")[0]
    assert "PASS" in report.split("Версия 2.")[1]
    print("order_history OK")
    absent = Path(output) / "missing.sqlite"
    for script, args in [("studio.py", ["3", str(root / "menu_v2.wav")]),
                         ("passport.py", ["229"])]:
        run = subprocess.run([sys.executable, str(root / script), str(absent), *args],
                             capture_output=True)
        assert run.returncode != 0 and not absent.exists()
        print(script, "missing_path OK")
    db.close()
