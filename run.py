import json
from traitement import ROOT, generer, charger, photo, stats, tendance, csv_excel
import unittest

if __name__ == "__main__":
    generer()
    out = ROOT / "exports"
    out.mkdir(exist_ok=True)
    db, audit = charger()
    df = photo(db)
    for name, table in [
        ("file", df[df.ouvert == 1]),
        ("audit", audit),
        ("rejets", audit[audit.controle != "Admis"]),
        ("tendance", tendance(db)),
        ("arrete", df),
    ]:
        (out / (name + ".csv")).write_bytes(csv_excel(table))
    with open(out / "bilan.json", "w", encoding="utf8") as file:
        json.dump(stats(df), file, indent=2)
    print(stats(df))
    db.close()
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"))
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
        raise SystemExit(1)
