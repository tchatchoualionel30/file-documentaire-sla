import unittest
from traitement import charger, photo, stats, FIN, timedelta, pd, tendance


class Dossiers(unittest.TestCase):
    def setUp(self):
        self.db, self.audit = charger()
        self.addCleanup(self.db.close)
        self.df = photo(self.db)

    def test_comptage(self):
        self.assertEqual(len(self.df), self.df.doc_id.nunique())
        self.assertEqual(
            (len(self.df), self.df.ouvert.sum(), self.df.hors_delai.sum()), (300, 30, 6)
        )
        self.assertEqual(self.df.groupby("equipe").ouvert.sum().sum(), 30)
        self.assertEqual(self.df.groupby("equipe").hors_delai.sum().sum(), 6)
        self.assertEqual(len(tendance(self.db)), 30)
        self.assertIsNone(stats(self.df[self.df.ouvert == 1])["p90"])

    def test_ordre(self):
        d = self.audit.query("doc_id=='D-042' and controle=='Admis'")
        self.assertEqual(d.iloc[-1].statut, "CTRL")
        self.assertEqual(self.df.set_index("doc_id").at["D-042", "etat"], "Traité")

    def test_champ_absent(self):
        self.db.execute(
            "insert into events values('E-X','D-043','CLOS',?,?)", (str(FIN), str(FIN))
        )
        d = photo(self.db).set_index("doc_id").loc["D-043"]
        self.assertEqual((d.ouvert, d.action), (1, "À corriger"))

    def test_rejet(self):
        for motif, n in [
            ("Collision de clé", 2),
            ("Rejeu identique", 1),
            ("Date invalide", 1),
            ("Document orphelin", 1),
            ("Admis", 870),
        ]:
            self.assertEqual((self.audit.controle == motif).sum(), n)

    def test_idempotence(self):
        db, journal = charger(relances=2)
        self.addCleanup(db.close)
        pd.testing.assert_frame_equal(photo(db), self.df)
        self.assertEqual((journal.controle == "Admis").sum(), 870)

    def test_historique(self):
        t = FIN - timedelta(days=5)
        avant = photo(self.db, t)
        self.db.execute(
            "insert into events values('Z-1','D-042','CTRL',?,?)", (str(FIN), str(FIN))
        )
        pd.testing.assert_frame_equal(avant, photo(self.db, t))
        self.assertEqual(stats(photo(self.db))["ouverts"], 31)

    def test_frontiere(self):
        d = self.df.set_index("doc_id").loc["D-043"]
        at = pd.Timestamp(d.echeance).to_pydatetime()
        self.assertEqual(
            photo(self.db, at).set_index("doc_id").at["D-043", "hors_delai"], 0
        )
        self.assertEqual(
            photo(self.db, at + timedelta(seconds=1))
            .set_index("doc_id")
            .at["D-043", "hors_delai"],
            1,
        )
