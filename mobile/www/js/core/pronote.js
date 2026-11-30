// Saisie des appréciations de PRONOTE : lecture du tableau copié (Élève, H.Abs., Ret., N.Notes, Moy., Eval., Évaluations, App. …),
// association aux élèves de la classe, niveaux de maîtrise affichés en barres de couleur. Port de suiviclasse/pronote.py (fonctions pures).
// Les données importées sont rangées dans l'élève : s.pronote[période] = { abs, ret, notes, moy, eval, evals, app }.
import { parseNote, parseTable } from "./exchange.js";
import { norm } from "./util.js";

export const LEVEL_NAMES = ["Maîtrise insuffisante", "Maîtrise fragile", "Maîtrise satisfaisante", "Très bonne maîtrise"];
export const LEVEL_COLORS = ["#ff0000", "#ffd700", "#3cb043", "#008000"];  // rouge, jaune, vert clair, vert foncé (comme PRONOTE)
export const OTHER_COLOR = "#b0b0b0";  // niveau inconnu (non évalué, dispensé…)

/** Position (0 = insuffisante … 3 = très bonne maîtrise) d'un niveau de PRONOTE d'après son libellé ; null s'il n'est pas reconnu. */
export function levelOf(label) {
  const n = norm(label);
  if (n.includes("insuffisan")) return 0;
  if (n.includes("fragile")) return 1;
  if (n.includes("satisfaisan")) return 2;
  if (n.includes("tres bonne") || n.includes("excellent")) return 3;
  return null;
}

/** « 01/01/26 » -> « 1/1 » : en passant par un tableur (Excel, LibreOffice Calc), une fraction comme 1/1 ou 3/4 est prise pour une date ; on la rétablit. */
export function fixFraction(raw) {
  const s = raw.trim(), m = /^(\d{1,2})\/(\d{1,2})\/\d{2,4}$/.exec(s);
  return m ? `${parseInt(m[1], 10)}/${parseInt(m[2], 10)}` : s;
}

/** « 1 Maîtrise fragile, 2 Très bonne maîtrise » -> [["Maîtrise fragile", 1], ["Très bonne maîtrise", 2]]. */
export function parseLevels(text) {
  const out = [];
  for (const part of String(text || "").split(/[,;]/)) {
    const m = /^\s*(\d+)\s+(.+?)\s*$/.exec(part);
    if (m && parseInt(m[1], 10) > 0) out.push([m[2], parseInt(m[1], 10)]);
  }
  return out;
}

const COLUMNS = {
  eleve: /^(eleve|nom et prenom|nom prenom)$/,
  abs: /^h\.? ?abs.*$/,
  ret: /^ret.*$/,
  notes: /^n\.? ?notes?.*$/,
  moy: /^moy.*$/,
  eval: /^eval\.?$/,
  evals: /^evaluations?$/,
  app: /^app.*$/,
};

/** Tableau copié depuis « Saisie des appréciations » de PRONOTE -> { rows, app_header }. Lève une Error (message en français) si non reconnu. */
export function parse(text) {
  const rows = parseTable(text || "");
  if (!rows.length) throw new Error("Rien à importer : collez le tableau copié depuis PRONOTE (Saisie des appréciations).");
  const index = {};
  rows[0].forEach((h, i) => {
    const n = norm(h);
    for (const [key, re] of Object.entries(COLUMNS)) {
      if (!(key in index) && re.test(n)) { index[key] = i; break; }
    }
  });
  if (!("eleve" in index) || Object.keys(index).length < 2) throw new Error("Tableau non reconnu : la première ligne doit contenir les titres copiés de PRONOTE (Élève, Moy., Évaluations, App. …).");
  const cell = (row, key) => (key in index && index[key] < row.length ? row[index[key]].trim() : "");
  const out = [];
  for (const row of rows.slice(1)) {
    const name = cell(row, "eleve").split(/\s+/).filter(Boolean).join(" ");
    if (!name) continue;
    const [value, kind] = parseNote(cell(row, "moy"));
    out.push({ eleve: name, abs: cell(row, "abs"), ret: cell(row, "ret"), notes: fixFraction(cell(row, "notes")), moy: kind === "note" || kind === "zero" ? value : null,
      eval: fixFraction(cell(row, "eval")), evals: parseLevels(cell(row, "evals")), app: cell(row, "app") });
  }
  return { rows: out, app_header: "app" in index ? rows[0][index.app] : "" };
}

/** Associe chaque ligne à un élève de la classe (« NOM Prénom » ou « Prénom NOM », accents et casse ignorés ; deux homonymes se répartissent
 *  dans l'ordre). Retourne une liste de [élève ou null, ligne]. */
export function match(cls, rows) {
  const pool = new Map();
  for (const s of cls.eleves) {
    for (const key of new Set([norm(`${s.nom} ${s.prenom}`), norm(`${s.prenom} ${s.nom}`)])) {
      if (!pool.has(key)) pool.set(key, []);
      pool.get(key).push(s);
    }
  }
  const used = new Set();
  return rows.map((r) => {
    const found = (pool.get(norm(r.eleve)) || []).find((c) => !used.has(c.id)) || null;
    if (found) used.add(found.id);
    return [found, r];
  });
}

/** Range les données de PRONOTE dans les élèves de la classe pour la période t. takeApp : reprendre l'appréciation de PRONOTE quand celle de
 *  l'élève est vide ; takeMoy : reprendre la moyenne dans la note de la période quand elle est vide. Retourne un compte rendu. */
export function apply(cls, rows, t, takeApp = true, takeMoy = false) {
  const key = String(t), rep = { matched: 0, unmatched: [], apps: 0, moys: 0 };
  for (const [s, r] of match(cls, rows)) {
    if (!s) { rep.unmatched.push(r.eleve); continue; }
    if (!s.pronote) s.pronote = {};
    s.pronote[key] = { abs: r.abs, ret: r.ret, notes: r.notes, moy: r.moy, eval: r.eval, evals: r.evals.map((x) => [...x]), app: r.app };
    rep.matched++;
    if (takeApp && r.app && !s.comms[key]) { s.comms[key] = r.app; rep.apps++; }
    if (takeMoy && r.moy !== null && (s.notes[key] === null || s.notes[key] === undefined)) { s.notes[key] = r.moy; rep.moys++; }
  }
  return rep;
}

/** Barre des niveaux de maîtrise : [[libellé, nombre, couleur]] du rouge au vert foncé (niveaux inconnus à la fin). */
export function segments(rec) {
  const items = (rec.evals || []).map(([label, n]) => [label, n, levelOf(label)]);
  items.sort((a, b) => (a[2] === null) - (b[2] === null) || (a[2] === null ? 0 : a[2] - b[2]));  // tri stable : même ordre que le Python
  return items.map(([label, n, lv]) => [label, n, lv === null ? OTHER_COLOR : LEVEL_COLORS[lv]]);
}

/** Une ligne : moyenne, heures d'absence, retards, nombre de notes et d'évaluations (rubriques vides omises). fmt : formatage d'un nombre. */
export function summary(rec, fmt) {
  const parts = [];
  if (rec.moy !== null && rec.moy !== undefined) parts.push(`moyenne ${fmt(rec.moy)}`);
  if (rec.abs) parts.push(`absences ${rec.abs}`);
  if (rec.ret) parts.push(`retards ${rec.ret}`);
  if (rec.notes) parts.push(`notes ${rec.notes}`);
  if (rec.eval) parts.push(`évaluations ${rec.eval}`);
  return parts.join(" · ");
}
