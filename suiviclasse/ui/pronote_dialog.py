"""Données de PRONOTE (« Saisie des appréciations ») : fenêtre d'import du tableau copié, et encadré affiché dans l'assistant d'appréciation
avec la moyenne, les absences, les retards et la barre de couleur des niveaux de maîtrise (rouge = insuffisante … vert foncé = très bonne)."""
import tkinter as tk
from tkinter import messagebox, ttk

from .. import columns, exchange
from .. import pronote as PR
from .dialogs import Dialog
from .table import Tooltip
from .theme import P

BAR_H = 14


class PronotePanel(ttk.Frame):
    """Encadré d'un élève : une ligne de chiffres, la barre des niveaux de maîtrise avec sa légende, et l'appréciation déjà saisie dans PRONOTE."""

    def __init__(self, parent, on_use):
        super().__init__(parent)
        self.on_use = on_use

    def set(self, rec, current=""):
        for w in self.winfo_children():
            w.destroy()
        if not rec:
            return
        line = PR.summary(rec, exchange.fmt_num)
        ttk.Label(self, text="PRONOTE · " + line if line else "PRONOTE", style="Muted.TLabel").pack(anchor="w")
        segs = PR.segments(rec)
        if segs:
            bar = tk.Frame(self, height=BAR_H, bg=P["surface"])
            bar.pack(fill="x", pady=(3, 2))
            for i, (label, n, color) in enumerate(segs):
                seg = tk.Frame(bar, bg=color, height=BAR_H, width=1, highlightthickness=1, highlightbackground=P["surface"])
                seg.grid(row=0, column=i, sticky="nsew")
                bar.columnconfigure(i, weight=n, minsize=0)
                Tooltip(seg, f"{n} {label}")
            legend = ttk.Frame(self)
            legend.pack(anchor="w")
            for label, n, color in segs:
                tk.Frame(legend, bg=color, width=10, height=10).pack(side="left", padx=(0, 3))
                ttk.Label(legend, text=f"{n} {label}", style="Muted.TLabel").pack(side="left", padx=(0, 12))
        app = " ".join((rec.get("app") or "").split())
        if app and app != " ".join((current or "").split()):
            row = ttk.Frame(self)
            row.pack(fill="x", pady=(3, 0))
            ttk.Button(row, text="Utiliser", command=lambda: self.on_use(app)).pack(side="right", padx=(8, 0))
            ttk.Label(row, text=f"Appréciation dans PRONOTE : {app}", wraplength=620, justify="left").pack(side="left", anchor="w")


class PronoteImportDialog(Dialog):
    """Colle le tableau copié depuis « Saisie des appréciations » de PRONOTE et range ses données dans les élèves de la classe."""

    def __init__(self, app, parent, cls, t, on_done=None):
        super().__init__(app, "Importer depuis PRONOTE — saisie des appréciations", modal=True, size="860x540", parent=parent)
        self.cls, self.on_done, self.data = cls, on_done, None
        ttk.Label(self, wraplength=820, foreground=P["muted"], padding=(10, 8), text=(
            "Dans PRONOTE, ouvrez « Saisie des appréciations » de la classe, cliquez sur le bouton de copie du tableau (en haut à droite), "
            "puis collez-le ici (Ctrl+V) ou cliquez sur « Coller ». Sont repris : moyenne, absences, retards, nombre de notes et d'évaluations, "
            "niveaux de maîtrise (barres de couleur) et appréciation déjà saisie.")).pack(anchor="w")
        self.text = tk.Text(self, height=9, wrap="none", undo=True)
        self.text.pack(fill="both", expand=True, padx=10)
        self.text.bind("<KeyRelease>", lambda e: self.analyse())
        self.text.bind("<<Paste>>", lambda e: self.after(60, self.analyse))
        bar = ttk.Frame(self, padding=(10, 6))
        bar.pack(fill="x")
        ttk.Button(bar, text="Coller", command=self.paste).pack(side="left")
        ttk.Label(bar, text="   Période :").pack(side="left")
        keys = app.per["keys"]
        self.period = ttk.Combobox(bar, state="readonly", width=6, values=[f"{app.per['prefix']}{k}" for k in keys])
        self.period.current(keys.index(str(t)) if str(t) in keys else 0)
        self.period.pack(side="left", padx=6)
        self.take_app = tk.BooleanVar(value=True)
        self.take_moy = tk.BooleanVar(value=False)
        ttk.Checkbutton(self, variable=self.take_app, padding=(10, 0),
                        text="Reprendre l'appréciation saisie dans PRONOTE quand celle de la classe est vide").pack(anchor="w")
        scale = exchange.fmt_num(columns.scale(app.state["settings"]))
        ttk.Checkbutton(self, variable=self.take_moy, padding=(10, 0),
                        text=f"Reprendre la moyenne de PRONOTE dans la note de la période quand elle est vide (notes de la classe sur {scale})").pack(anchor="w")
        self.summary = ttk.Label(self, font=("TkDefaultFont", 9, "bold"), wraplength=820, padding=(10, 6))
        self.summary.pack(anchor="w")
        self.error = ttk.Label(self, foreground=P["bad_text"], wraplength=820, padding=(10, 0))
        self.error.pack(anchor="w")
        self.buttons(("Importer", self.do_import, "right"), ("Annuler", self.destroy, "right"))
        self.text.focus_set()

    def paste(self):
        try:
            content = self.clipboard_get()
        except tk.TclError:
            self.error.configure(text="Le presse-papiers est vide (ou ne contient pas de texte).")
            return
        self.text.delete("1.0", "end")
        self.text.insert("1.0", content)
        self.analyse()

    def analyse(self):
        self.error.configure(text="")
        self.data = None
        raw = self.text.get("1.0", "end-1c")
        if not raw.strip():
            self.summary.configure(text="")
            return
        try:
            self.data = PR.parse(raw)
        except ValueError as e:
            self.summary.configure(text="")
            self.error.configure(text=str(e))
            return
        pairs = PR.match(self.cls, self.data["rows"])
        unknown = [r["eleve"] for s, r in pairs if s is None]
        text = f"{len(pairs)} élève(s) lus dans le tableau · {len(pairs) - len(unknown)} reconnus dans la classe {self.cls['nom']}"
        if unknown:
            text += " · non reconnus (ignorés) : " + ", ".join(unknown[:6]) + (" …" if len(unknown) > 6 else "")
        self.summary.configure(text=text)

    def do_import(self):
        self.analyse()
        if not self.data:
            if not self.error.cget("text"):
                self.error.configure(text="Collez d'abord le tableau copié depuis PRONOTE.")
            return
        t = self.app.per["keys"][self.period.current()]
        rep = PR.apply(self.cls, self.data["rows"], t, self.take_app.get(), self.take_moy.get())
        if not rep["matched"]:
            self.error.configure(text="Aucun élève du tableau ne correspond à la classe (vérifiez la classe et l'orthographe des noms).")
            return
        self.app.commit()
        self.app.rebuild_view()
        bits = [f"Données de PRONOTE reprises pour {rep['matched']} élève(s) ({self.app.per['prefix']}{t})."]
        if rep["apps"]:
            bits.append(f"{rep['apps']} appréciation(s) reprise(s).")
        if rep["moys"]:
            bits.append(f"{rep['moys']} moyenne(s) reprise(s) dans les notes.")
        if rep["unmatched"]:
            bits.append("Non reconnus : " + ", ".join(rep["unmatched"]) + ".")
        parent, done = self.parent_dialog, self.on_done
        self.destroy()
        messagebox.showinfo("Import depuis PRONOTE", "\n".join(bits), parent=parent or self.app.root)
        if done:
            done()
