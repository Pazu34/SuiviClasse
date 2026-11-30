// Données de PRONOTE (« Saisie des appréciations ») : fenêtre d'import du tableau copié, et encadré affiché dans l'assistant d'appréciation
// avec la moyenne, les absences, les retards et la barre de couleur des niveaux de maîtrise (rouge = insuffisante … vert foncé = très bonne).
// Même fonctionnement que suiviclasse/ui/pronote_dialog.py sur le PC.
import * as C from "../core/columns.js";
import { fmtNum } from "../core/util.js";
import * as PN from "../core/pronote.js";
import { alertDialog, h, modal, select } from "./dom.js";

const collapse = (s) => String(s || "").split(/\s+/).filter(Boolean).join(" ");

/** Encadré d'un élève : chiffres, barre des niveaux de maîtrise avec sa légende, appréciation déjà saisie dans PRONOTE (bouton « Utiliser »). */
export function pronotePanel(rec, current, onUse) {
  const root = h("div", { class: "pnpanel" });
  if (!rec) return root;
  const line = PN.summary(rec, fmtNum);
  root.append(h("div", { class: "muted pnline" }, line ? "PRONOTE · " + line : "PRONOTE"));
  const segs = PN.segments(rec);
  if (segs.length) {
    root.append(h("div", { class: "pnbar", role: "img", "aria-label": segs.map(([l, n]) => `${n} ${l}`).join(", ") },
      segs.map(([label, n, color]) => h("span", { class: "pnseg", title: `${n} ${label}`, style: { flexGrow: String(n), background: color } }))),
    h("div", { class: "pnlegend muted" }, segs.map(([label, n, color]) => h("span", {}, h("i", { style: { background: color } }), `${n} ${label}`))));
  }
  const app = collapse(rec.app);
  if (app && app !== collapse(current)) {
    root.append(h("div", { class: "pnapp" }, h("span", {}, `Appréciation dans PRONOTE : ${app}`),
      h("button", { class: "btn small", type: "button", onclick: () => onUse(app) }, "Utiliser")));
  }
  return root;
}

/** Colle le tableau copié depuis « Saisie des appréciations » de PRONOTE et range ses données dans les élèves de la classe. onDone après l'import. */
export function openPronoteImport(app, cls, t, onDone = null) {
  const per = app.per;
  let data = null;
  const text = h("textarea", { rows: 7, placeholder: "Collez ici le tableau copié depuis PRONOTE (Saisie des appréciations)…", "aria-label": "Tableau PRONOTE",
    style: { whiteSpace: "pre", fontFamily: "monospace", fontSize: ".85em" } });
  const period = select(per.keys.map((k) => [k, `${per.prefix}${k}`]), String(t));
  const takeApp = h("input", { type: "checkbox", checked: true });
  const takeMoy = h("input", { type: "checkbox" });
  const summary = h("div", { style: { fontWeight: 600, margin: "6px 0" } });
  const err = h("div", { class: "error" });

  function analyse() {
    err.textContent = "";
    data = null;
    if (!text.value.trim()) { summary.textContent = ""; return; }
    try { data = PN.parse(text.value); } catch (e) { summary.textContent = ""; err.textContent = e.message; return; }
    const pairs = PN.match(cls, data.rows), unknown = pairs.filter(([s]) => !s).map(([, r]) => r.eleve);
    summary.textContent = `${pairs.length} élève(s) lus dans le tableau · ${pairs.length - unknown.length} reconnus dans la classe ${cls.nom}`
      + (unknown.length ? ` · non reconnus (ignorés) : ${unknown.slice(0, 6).join(", ")}${unknown.length > 6 ? " …" : ""}` : "");
  }

  async function doImport() {
    analyse();
    if (!data) { if (!err.textContent) err.textContent = "Collez d'abord le tableau copié depuis PRONOTE."; return false; }
    const rep = PN.apply(cls, data.rows, period.value, takeApp.checked, takeMoy.checked);
    if (!rep.matched) { err.textContent = "Aucun élève du tableau ne correspond à la classe (vérifiez la classe et l'orthographe des noms)."; return false; }
    app.commit();
    ctl.close();
    const lines = [`Données de PRONOTE reprises pour ${rep.matched} élève(s) (${per.prefix}${period.value}).`];
    if (rep.apps) lines.push(`${rep.apps} appréciation(s) reprise(s).`);
    if (rep.moys) lines.push(`${rep.moys} moyenne(s) reprise(s) dans les notes.`);
    if (rep.unmatched.length) lines.push("Non reconnus : " + rep.unmatched.join(", ") + ".");
    await alertDialog(lines.join("\n"), "Import depuis PRONOTE");
    if (onDone) onDone();
    return false;
  }

  text.addEventListener("input", analyse);
  text.addEventListener("paste", () => setTimeout(analyse, 60));
  const ctl = modal({ title: "Importer depuis PRONOTE — saisie des appréciations", size: "xl", body: [
    h("p", { class: "hint" }, "Dans PRONOTE, ouvrez « Saisie des appréciations » de la classe, copiez le tableau (bouton de copie en haut à droite) puis collez-le ici. "
      + "Sont repris : moyenne, absences, retards, nombre de notes et d'évaluations, niveaux de maîtrise (barres de couleur) et appréciation déjà saisie."),
    text,
    h("div", { class: "row wrap", style: { margin: "8px 0" } },
      h("button", { class: "btn", type: "button", onclick: async () => {
        try { text.value = await navigator.clipboard.readText(); analyse(); } catch { err.textContent = "Lecture du presse-papiers refusée : appuyez longuement dans le cadre ci-dessus et choisissez « Coller »."; }
      } }, "Coller"), h("span", {}, "Période :"), period),
    h("label", { class: "check" }, takeApp, "Reprendre l'appréciation saisie dans PRONOTE quand celle de la classe est vide"),
    h("label", { class: "check" }, takeMoy, `Reprendre la moyenne de PRONOTE dans la note de la période quand elle est vide (notes de la classe sur ${fmtNum(C.scale(app.state.settings))})`),
    summary, err],
  actions: [{ label: "Annuler" }, { label: "Importer", kind: "primary", close: false, onClick: doImport }] });
  return ctl;
}
