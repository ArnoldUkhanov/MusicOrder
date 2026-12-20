"""Technical intake for an uncompressed PCM WAV revision."""
import argparse
import sqlite3
import wave
from pathlib import Path


def open_database(path, mode="rw"):
    uri = Path(path).resolve().as_uri() + "?mode=" + mode
    db = sqlite3.connect(uri, uri=True)
    db.execute("PRAGMA foreign_keys=ON")
    return db


def inspect_wav(path):
    with wave.open(str(path), "rb") as audio:
        rate, channels = audio.getframerate(), audio.getnchannels()
        width, frames = audio.getsampwidth(), audio.getnframes()
        size = 0
        while block := audio.readframes(8192):
            size += len(block)
        if size != frames * channels * width:
            raise ValueError("Incomplete audio payload")
    return rate, channels, 8 * width, frames


def check(brief, observed):
    rate, channels, bits, frames = observed
    tests = [
        ("RATE", rate == brief[0]),
        ("CHANNELS", channels == brief[1]),
        ("BITS", bits == brief[2]),
        ("DURATION", abs(frames - brief[3] * rate) * 100 <= rate),
    ]
    return [code for code, passed in tests if not passed]


def submit(db, brief_id, version, path):
    with db:
        db.execute("BEGIN IMMEDIATE")
        brief = db.execute(
            "SELECT rate,channels,bits,seconds FROM brief WHERE id=?",
            (brief_id,),
        ).fetchone()
        if brief is None:
            raise ValueError("Unknown brief")
        observed = inspect_wav(path)
        findings = check(brief, observed)
        revision = db.execute(
            "INSERT INTO revision(brief_id,version,filename,rate,channels,"
            "bits,frames) VALUES (?,?,?,?,?,?,?)",
            (brief_id, version, Path(path).name, *observed),
        ).lastrowid
        db.executemany("INSERT INTO finding VALUES (?,?)",
                       [(revision, code) for code in findings])
    return findings


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("database")
    parser.add_argument("version", type=int)
    parser.add_argument("wav")
    parser.add_argument("--brief", type=int, default=229)
    args = parser.parse_args()
    try:
        connection = open_database(args.database)
        try:
            problems = submit(connection, args.brief, args.version, args.wav)
            print(",".join(problems) or "PASS")
        finally:
            connection.close()
    except (sqlite3.Error, OSError, EOFError, ValueError, wave.Error) as error:
        parser.exit(1, f"Intake failed: {error}\n")
