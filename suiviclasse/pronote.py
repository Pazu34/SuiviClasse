"""Saisie des appréciations de PRONOTE : lecture du tableau copié (Élève, H.Abs., Ret., N.Notes, Moy., Eval., Évaluations, App. …),
association aux élèves de la classe, et niveaux de maîtrise affichés en barres de couleur comme dans PRONOTE.

Fonctions pures (aucune interface). Port JavaScript : mobile/www/js/core/pronote.js (mêmes résultats, vérifiés par les tests).
Les données importées sont rangées dans l'élève : s["pronote"][période] = {abs, ret, notes, moy, eval, evals, app}.
"""
import re

from .exchange import norm, parse_note, parse_table

# Niveaux de maîtrise, du plus faible au meilleur, et couleurs de PRONOTE (rouge, jaune, vert clair, vert foncé).
LEVEL_NAMES = ["Maîtrise insuffisante", "Maîtrise fragile", "Maîtrise satisfaisante", "Très bonne maîtrise"]
LEVEL_COLORS = ["#ff0000", "#ffd700", "#3cb043", "#008000"]
OTHER_COLOR = "#b0b0b0"  # niveau inconnu (non évalué, dispensé…)


def level_of(label):
    """Position (0 = insuffisante … 3 = très bonne maîtrise) d'un niveau de PRONOTE d'après son libellé ; None s'il n'est pas reconnu."""
    n = norm(label)
    if "insuffisan" in n:
        return 0
    if "fragile" in n:
        return 1
    if "satisfaisan" in n:
        return 2
    if "tres bonne" in n or "excellent" in n:
        return 3
    return None


def fix_fraction(raw):
    """« 01/01/26 » -> « 1/1 » : en passant par un tableur (Excel, LibreOffice Calc), une fraction comme 1/1 ou 3/4 est prise pour une date ; on la rétablit."""
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/\d{2,4}", raw.strip())
    return f"{int(m.group(1))}/{int(m.group(2))}" if m else raw.strip()


def parse_levels(text):
    """« 1 Maîtrise fragile, 2 Très bonne maîtrise » -> [["Maîtrise fragile", 1], ["Très bonne maîtrise", 2]]."""
    out = []
    for part in re.split(r"[,;]", text or ""):
        m = re.fullmatch(r"\s*(\d+)\s+(.+?)\s*", part)
        if m and int(m.group(1)) > 0:
            out.append([m.group(2), int(m.group(1))])
    return out


_COLUMNS = {
    "eleve": r"eleve|nom et prenom|nom prenom",
    "abs": r"h\.? ?abs.*",
    "ret": r"ret.*",
    "notes": r"n\.? ?notes?.*",
    "moy": r"moy.*",
    "eval": r"eval\.?",
    "evals": r"evaluations?",
    "app": r"app.*",
}


def parse(text):
    """Tableau copié depuis « Saisie des appréciations » de PRONOTE -> {"rows": [...], "app_header": titre de la colonne d'appréciations}.
    Lève ValueError (message en français) si le texte n'est pas reconnu."""
    rows = parse_table(text or "")
    if not rows:
        raise ValueError("Rien à importer : collez le tableau copié depuis PRONOTE (Saisie des appréciations).")
    index = {}
    for i, h in enumerate(rows[0]):
        n = norm(h)
        for key, pattern in _COLUMNS.items():
            if key not in index and re.fullmatch(pattern, n):
                index[key] = i
                break
    if "eleve" not in index or len(index) < 2:
        raise ValueError("Tableau non reconnu : la première ligne doit contenir les titres copiés de PRONOTE (Élève, Moy., Évaluations, App. …).")

    def cell(row, key):
        i = index.get(key)
        return row[i].strip() if i is not None and i < len(row) else ""

    out = []
    for row in rows[1:]:
        name = " ".join(cell(row, "eleve").split())
        if not name:
            continue
        value, kind = parse_note(cell(row, "moy"))
        out.append({"eleve": name, "abs": cell(row, "abs"), "ret": cell(row, "ret"), "notes": fix_fraction(cell(row, "notes")),
                    "moy": value if kind in ("note", "zero") else None, "eval": fix_fraction(cell(row, "eval")),
                    "evals": parse_levels(cell(row, "evals")), "app": cell(row, "app")})
    return {"rows": out, "app_header": rows[0][index["app"]] if "app" in index else ""}


def match(cls, rows):
    """Associe chaque ligne à un élève de la classe (« NOM Prénom » ou « Prénom NOM », accents et casse ignorés ; deux homonymes se
    répartissent dans l'ordre). Retourne une liste de (élève ou None, ligne)."""
    pool = {}
    for s in cls["eleves"]:
        for key in {norm(f"{s['nom']} {s['prenom']}"), norm(f"{s['prenom']} {s['nom']}")}:
            pool.setdefault(key, []).append(s)
    used, out = set(), []
    for r in rows:
        found = None
        for cand in pool.get(norm(r["eleve"]), []):
            if cand["id"] not in used:
                found = cand
                used.add(cand["id"])
                break
        out.append((found, r))
    return out


def apply(cls, rows, t, take_app=True, take_moy=False):
    """Range les données de PRONOTE dans les élèves de la classe pour la période t. take_app : reprendre l'appréciation de PRONOTE quand
    celle de l'élève est vide ; take_moy : reprendre la moyenne dans la note de la période quand elle est vide. Retourne un compte rendu."""
    key = str(t)
    rep = {"matched": 0, "unmatched": [], "apps": 0, "moys": 0}
    for s, r in match(cls, rows):
        if s is None:
            rep["unmatched"].append(r["eleve"])
            continue
        s.setdefault("pronote", {})[key] = {k: r[k] for k in ("abs", "ret", "notes", "moy", "eval", "evals", "app")}
        rep["matched"] += 1
        if take_app and r["app"] and not s["comms"].get(key):
            s["comms"][key] = r["app"]
            rep["apps"] += 1
        if take_moy and r["moy"] is not None and s["notes"].get(key) is None:
            s["notes"][key] = r["moy"]
            rep["moys"] += 1
    return rep


def segments(rec):
    """Barre des niveaux de maîtrise : [(libellé, nombre, couleur)] du rouge au vert foncé (niveaux inconnus à la fin)."""
    items = [(label, n, level_of(label)) for label, n in rec.get("evals") or []]
    items.sort(key=lambda x: (x[2] is None, x[2] if x[2] is not None else 0))
    return [(label, n, LEVEL_COLORS[lv] if lv is not None else OTHER_COLOR) for label, n, lv in items]


def summary(rec, fmt):
    """Une ligne : moyenne, heures d'absence, retards, nombre de notes et d'évaluations (rubriques vides omises). fmt : formatage d'un nombre."""
    parts = []
    if rec.get("moy") is not None:
        parts.append(f"moyenne {fmt(rec['moy'])}")
    if rec.get("abs"):
        parts.append(f"absences {rec['abs']}")
    if rec.get("ret"):
        parts.append(f"retards {rec['ret']}")
    if rec.get("notes"):
        parts.append(f"notes {rec['notes']}")
    if rec.get("eval"):
        parts.append(f"évaluations {rec['eval']}")
    return " · ".join(parts)
