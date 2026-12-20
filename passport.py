"""Print a readable technical acceptance record for a commission (UTF-8)."""
import argparse
import sqlite3
from pathlib import Path

from studio import open_database

REASONS = {
    "RATE": "Частота отличается от брифа",
    "CHANNELS": "Число каналов отличается от брифа",
    "BITS": "Разрядность отличается от брифа",
    "DURATION": "Длительность за пределами допуска",
}


def passport(db, brief_id):
    order = db.execute(
        "SELECT c.name,b.title,b.rate,b.channels,b.bits,b.seconds "
        "FROM brief b JOIN client c ON b.client_id=c.id WHERE b.id=?",
        (brief_id,),
    ).fetchone()
    if order is None:
        raise ValueError(f"Заказ № {brief_id} отсутствует в базе")
    client, title, rate, channels, bits, seconds = order
    lines = [
        f"Заказ № {brief_id}. {title}",
        f"Заказчик: {client}",
        f"Бриф: {rate} Гц, каналы: {channels}, {bits} бит, {seconds} с ±10 мс.",
        "",
    ]
    versions = db.execute(
        "SELECT id,version,filename,rate,channels,bits,frames "
        "FROM revision WHERE brief_id=? ORDER BY version", (brief_id,),
    ).fetchall()
    if not versions:
        lines.append("Поставки ещё не зарегистрированы.")
    for key, version, name, rate, channels, bits, frames in versions:
        lines.append(f"Версия {version}. {name}")
        lines.append(f"  {rate} Гц, каналы: {channels}, {bits} бит, "
                     f"{frames} кадров, {frames / rate:.6f} с.")
        findings = db.execute(
            "SELECT code FROM finding WHERE revision_id=? ORDER BY code", (key,)
        ).fetchall()
        if findings:
            for (code,) in findings:
                lines.append(f"  {code}: {REASONS[code]}.")
            lines.append("  Вернуть на исправление.")
        else:
            lines.append("  PASS. Передать на прослушивание заказчику.")
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("brief", type=int)
    args = parser.parse_args()
    try:
        db = open_database(args.database, mode="ro")
        try:
            with db:
                db.execute("BEGIN")
                print(passport(db, args.brief))
        finally:
            db.close()
    except (sqlite3.Error, ValueError) as error:
        parser.exit(1, f"{error}\n")
