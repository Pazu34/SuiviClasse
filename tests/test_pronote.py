import unittest

from suiviclasse import model, pronote as PR
from suiviclasse.exchange import fmt_num

# Tableau copié depuis « Saisie des appréciations » de PRONOTE (les fractions 1/1 y deviennent des dates : 01/01/26)
COPIE = (
    "Élève\tH.Abs.\tRet.\tN.Notes\tMoy.\tEval.\tÉvaluations\tApp. A : Appréciations\r\n"
    "NOM1 Prénom1\t\t\t01/01/26\t14,5\t01/01/26\t1 Maîtrise fragile, 1 Maîtrise satisfaisante, 2 Très bonne maîtrise\tÉventuelle appréciation déjà entrée\r\n"
    "NOM2 Prénom2\t\t\t01/01/26\t9,5\t01/01/26\t4 Maîtrise fragile\t\r\n"
    "NOM2 Prénom2\t3h00\t\t01/01/26\t9\t01/01/26\t1 Maîtrise insuffisante, 2 Maîtrise fragile, 1 Maîtrise satisfaisante\t\r\n"
)


def classe():
    c = model.new_class("6A")
    for nom, prenom in (("NOM1", "Prénom1"), ("NOM2", "Prénom2"), ("NOM2", "Prénom2"), ("NOM3", "Autre")):
        c["eleves"].append(model.new_student(nom, prenom))
    return c


class Pronote(unittest.TestCase):
    def test_lecture(self):
        d = PR.parse(COPIE)
        self.assertEqual(d["app_header"], "App. A : Appréciations")
        r = d["rows"]
        self.assertEqual(len(r), 3)
        self.assertEqual((r[0]["eleve"], r[0]["moy"], r[0]["notes"], r[0]["eval"]), ("NOM1 Prénom1", 14.5, "1/1", "1/1"))
        self.assertEqual(r[0]["evals"], [["Maîtrise fragile", 1], ["Maîtrise satisfaisante", 1], ["Très bonne maîtrise", 2]])
        self.assertEqual(r[0]["app"], "Éventuelle appréciation déjà entrée")
        self.assertEqual((r[2]["abs"], r[2]["moy"], r[2]["app"]), ("3h00", 9.0, ""))

    def test_fractions(self):
        self.assertEqual([PR.fix_fraction(x) for x in ("01/01/26", "03/04/26", "2/5", "", "1/1")], ["1/1", "3/4", "2/5", "", "1/1"])

    def test_tableau_non_reconnu(self):
        for texte in ("", "bonjour", "Nom\tPrénom\nA\tB"):
            with self.assertRaises(ValueError):
                PR.parse(texte)

    def test_association_et_homonymes(self):
        c = classe()
        paires = PR.match(c, PR.parse(COPIE)["rows"])
        self.assertEqual([s["id"] if s else None for s, _ in paires], [c["eleves"][0]["id"], c["eleves"][1]["id"], c["eleves"][2]["id"]])
        # « Prénom NOM » et les accents/casse sont acceptés
        d = PR.parse("Élève\tMoy.\nprénom1 nom1\t12\nNOM3 AUTRE\t8\nINCONNU Zoé\t5")
        self.assertEqual([bool(s) for s, _ in PR.match(c, d["rows"])], [True, True, False])

    def test_import(self):
        c = classe()
        c["eleves"][1]["comms"]["1"] = "Déjà écrite"
        rep = PR.apply(c, PR.parse(COPIE)["rows"], 1, take_app=True, take_moy=False)
        self.assertEqual((rep["matched"], rep["unmatched"], rep["apps"], rep["moys"]), (3, [], 1, 0))
        e = c["eleves"]
        self.assertEqual(e[0]["comms"]["1"], "Éventuelle appréciation déjà entrée")
        self.assertEqual(e[1]["comms"]["1"], "Déjà écrite")
        self.assertIsNone(e[0]["notes"]["1"])
        self.assertEqual(e[2]["pronote"]["1"]["abs"], "3h00")
        self.assertEqual(e[3].get("pronote"), None)
        rep = PR.apply(c, PR.parse(COPIE)["rows"], 2, take_app=False, take_moy=True)  # autre période, avec la moyenne
        self.assertEqual((rep["apps"], rep["moys"]), (0, 3))
        self.assertEqual((e[0]["notes"]["2"], e[0]["comms"]["2"]), (14.5, ""))
        e[0]["notes"]["3"] = "a"  # ni une note particulière (« a »), ni une note déjà saisie ne sont remplacées
        e[1]["notes"]["2"] = 11
        PR.apply(c, PR.parse(COPIE)["rows"], 2, take_moy=True)
        self.assertEqual(e[1]["notes"]["2"], 11)
        PR.apply(c, PR.parse(COPIE)["rows"], 3, take_moy=True)
        self.assertEqual((e[0]["notes"]["3"], e[1]["notes"]["3"]), ("a", 9.5))

    def test_barre_des_niveaux(self):
        seg = PR.segments(PR.parse(COPIE)["rows"][0])
        self.assertEqual([(s[0], s[1]) for s in seg], [("Maîtrise fragile", 1), ("Maîtrise satisfaisante", 1), ("Très bonne maîtrise", 2)])
        self.assertEqual([s[2] for s in seg], ["#ffd700", "#3cb043", "#008000"])
        mel = PR.segments({"evals": [["Très bonne maîtrise", 1], ["Non évalué", 2], ["Maîtrise insuffisante", 1]]})
        self.assertEqual([s[0] for s in mel], ["Maîtrise insuffisante", "Très bonne maîtrise", "Non évalué"])
        self.assertEqual(mel[-1][2], PR.OTHER_COLOR)

    def test_resume(self):
        r = PR.parse(COPIE)["rows"]
        self.assertEqual(PR.summary(r[2], fmt_num), "moyenne 9 · absences 3h00 · notes 1/1 · évaluations 1/1")


if __name__ == "__main__":
    unittest.main()
