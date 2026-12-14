"""Arrêté métier reproductible et rapprochement des journaux documentaires."""

from pathlib import Path
from datetime import datetime, timedelta
import sqlite3, random
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
SQL = (ROOT / "file.sql").read_text("utf8")
FIN = datetime(2026, 11, 30, 23, 59, 59)
FIRST = datetime(2026, 11, 1)


def generer(folder=DATA):
    folder.mkdir(exist_ok=True)
    rng = random.Random(42)
    documents, affectations, events = [], [], []
    regles = [
        ("Facture", 24, "cle_fournisseur"),
        ("Avoir", 36, "montant_ht"),
        ("Contrat", 48, "cle_fournisseur"),
    ]
    for i in range(1, 301):
        doc = f"D-{i:03d}"
        typ = "Facture" if i == 43 else rng.choice(regles)[0]
        if i >= 277:
            t = datetime(2026, 11, 30, rng.randrange(0, 21), rng.randrange(60))
        else:
            t = FIRST + timedelta(
                days=(i - 1) // 10, hours=rng.randint(1, 11), minutes=rng.randrange(60)
            )
        if i in range(268, 273):
            t = datetime(2026, 11, 27, 6, i - 267)
        documents.append(
            [
                doc,
                typ,
                rng.choice(["Portail", "Courriel", "Dépôt"]),
                str(t),
                "" if i == 43 else f"F-{rng.randint(1, 50):02d}",
                rng.randrange(1500, 300000) / 100,
            ]
        )
        affectations.append(
            (
                doc,
                {"Facture": "Achats", "Avoir": "Comptabilité", "Contrat": "Contrats"}[
                    typ
                ],
            )
        )

        def ajouter(etat, dt, retard=0):
            events.append(
                [
                    f"E-{len(events) + 1:04d}",
                    doc,
                    etat,
                    str(dt),
                    str(dt + timedelta(minutes=retard)),
                ]
            )

        ajouter("NEW", t, rng.randrange(8))
        ajouter(
            "WAIT" if i % 4 == 0 else "CTRL",
            t + timedelta(minutes=30),
            1200 if i % 21 == 0 else 6,
        )
        if i != 43 and i not in range(268, 273) and i < 277:
            duree = 3 if i == 42 else rng.randrange(2, 31 if i <= 260 else 10)
            ajouter("CLOS" if i % 2 else "fin", t + timedelta(hours=duree), 5)
    events += [
        events[1].copy(),
        ["X-1", "D-999", "NEW", str(FIN), str(FIN)],
        ["X-2", "D-042", "FIN", "2026-02-31 16:00:00", str(FIN)],
        ["X-3", "D-043", "FIN", str(FIN), str(FIN)],
        ["X-3", "D-043", "WAIT", str(FIN), str(FIN)],
    ]
    events.sort(key=lambda r: r[4])
    for file, cols, rows in [
        (
            "documents",
            "doc_id type canal recu_le cle_fournisseur montant_ht",
            documents,
        ),
        ("evenements", "event_id doc_id statut horodatage recu_systeme", events),
        ("regles", "type delai_heures champ_requis", regles),
        ("affectations", "doc_id equipe", affectations),
    ]:
        pd.DataFrame(rows, columns=cols.split()).to_csv(
            folder / (file + ".csv"), index=False
        )


def charger(folder=DATA, relances=1):
    db = sqlite3.connect(":memory:")

    def lire(file):
        return pd.read_csv(folder / (file + ".csv"), keep_default_na=False)

    docs, regles, aff, brut = map(
        lire, ["documents", "regles", "affectations", "evenements"]
    )
    if (
        docs.doc_id.duplicated().any()
        or regles.type.duplicated().any()
        or aff.doc_id.duplicated().any()
    ):
        raise ValueError("Clé dupliquée dans un référentiel")
    if set(aff.doc_id) != set(docs.doc_id) or not set(docs.type) <= set(regles.type):
        raise ValueError("Référentiel incomplet")
    docs["montant_ht"] = pd.to_numeric(docs.montant_ht, errors="coerce")
    dates = {k: datetime.fromisoformat(t) for k, t in zip(docs.doc_id, docs.recu_le)}
    for df, table in [(docs, "documents"), (regles, "regles"), (aff, "affectations")]:
        df.to_sql(table, db, index=False)
    db.execute(
        "create table events(event_id text primary key,doc_id,statut,horodatage,recu_systeme)"
    )
    brut = pd.concat([brut] * relances, ignore_index=True)
    uniques = brut.drop_duplicates()
    collisions = set(uniques.loc[uniques.event_id.duplicated(keep=False), "event_id"])
    deja = set()
    motifs = []
    for ligne in brut.itertuples(index=False, name=None):
        eid, doc, statut, t, arr = ligne
        motif = ""
        if eid in collisions:
            motif = "Collision de clé"
        elif eid in deja:
            motif = "Rejeu identique"
        elif doc not in dates:
            motif = "Document orphelin"
        elif statut.strip().upper() not in ("FIN", "CLOS", "NEW", "CTRL", "WAIT"):
            motif = "Statut inconnu"
        else:
            try:
                instant = datetime.strptime(t, "%Y-%m-%d %H:%M:%S")
                if instant < dates[doc] or datetime.fromisoformat(arr) < instant:
                    motif = "Chronologie impossible"
            except ValueError:
                motif = "Date invalide"
        if not motif:
            db.execute("INSERT INTO events VALUES(?,?,?,?,?)", ligne)
        deja.add(eid)
        motifs.append(motif or "Admis")
    return db, brut.assign(controle=motifs)


def photo(db, arrete=FIN):
    return pd.read_sql_query(SQL, db, params={"arrete": str(arrete)})


def stats(df):
    clos = df.loc[df.ouvert == 0, "heures"]
    return dict(
        ouverts=int(df.ouvert.sum()),
        retard=int(df.hors_delai.sum()),
        clos=len(clos),
        mediane=round(float(clos.median()), 1) if len(clos) else None,
        p90=round(float(clos.quantile(0.9)), 1) if len(clos) else None,
    )


def tendance(db, date=FIN, equipe="Toutes", canal="Tous"):
    rows = []
    for d in pd.date_range(FIRST, date, freq="D"):
        sub = photo(db, d.to_pydatetime().replace(hour=23, minute=59, second=59))
        if equipe != "Toutes":
            sub = sub[sub.equipe == equipe]
        if canal != "Tous":
            sub = sub[sub.canal == canal]
        rows.append({"jour": d, **stats(sub)})
    return pd.DataFrame(rows)


def csv_excel(df):
    return df.to_csv(sep=";", index=False, decimal=",").encode("utf-8-sig")
