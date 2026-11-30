"""Assistant d'appréciation de bulletin : mots-clés de l'élève, note, phrases types à valider d'un clic, accords selon le genre,
pour rédiger à la suite les appréciations de toute une classe. Et l'éditeur des mots-clés et phrases types."""
import copy
import tkinter as tk
from tkinter import messagebox, ttk

from .. import appreciation as A
from .. import columns, exchange
from .dialogs import Dialog, student_remarks, student_summary
from .pronote_dialog import PronoteImportDialog, PronotePanel
from .table import Tooltip
from .theme import P

TONE_BG = {"+": "ok", "-": "warn", "=": "surface2"}
SEPARATORS = " .,;:!?)\n\r"  # frappes qui terminent un mot : déclenchent le remplacement d'une abréviation
SYNTAX = ("Accords : {prénom}  {il} / {Il}  {e}  {masculin|féminin}  {période}.  Exemple : « {Il} est {sérieux|sérieuse} et {investi|investie}. »")


class KeywordBar(ttk.Frame):
    """Pastilles des mots-clés notés pour un élève pendant la période affichée : clic = une fois de plus, « − » = en retirer une,
    « + Mot-clé » = en ajouter un. Utilisée dans la fiche élève et dans l'assistant d'appréciation."""

    def __init__(self, parent, app, student, on_change=None, auto=False):
        super().__init__(parent)
        self.app, self.s, self.on_change, self.auto = app, student, on_change, auto
        self.refresh()

    def set_student(self, student):
        self.s = student
        self.refresh()

    def refresh(self):
        for w in self.winfo_children():
            w.destroy()
        t = self.app.t
        bank = A.bank(self.app.state["settings"])
        by_id = {m["id"]: m for m in bank["mots"]}
        known = A.keywords(self.s, t)
        for k, n in known:
            m = by_id.get(k, {"titre": k, "emoji": "", "ton": "="})
            chip = tk.Frame(self, bg=P[TONE_BG[m["ton"]]], highlightthickness=1, highlightbackground=P["border"])
            chip.pack(side="left", padx=(0, 5), pady=2)
            text = f"{m['emoji']} {m['titre']}".strip() + (f" ×{n}" if n > 1 else "")
            lab = tk.Label(chip, text=text, bg=P[TONE_BG[m["ton"]]], fg=P["text"], padx=6, pady=2, cursor="hand2")
            lab.pack(side="left")
            lab.bind("<Button-1>", lambda e, k=k: self.add(k))
            minus = tk.Label(chip, text="−", bg=P[TONE_BG[m["ton"]]], fg=P["muted"], padx=5, cursor="hand2")
            minus.pack(side="left")
            minus.bind("<Button-1>", lambda e, k=k: self.remove(k))
        if self.auto:  # mots-clés détectés d'après les compteurs et les notes : toucher = les noter pour de bon
            noted = {k for k, _ in known}
            for k in A.auto_keywords(self.app.state["settings"], self.app.values, self.s, t):
                if k in noted:
                    continue
                m = by_id[k]
                chip = tk.Frame(self, bg=P[TONE_BG[m["ton"]]], highlightthickness=1, highlightbackground=P["accent"])
                chip.pack(side="left", padx=(0, 5), pady=2)
                lab = tk.Label(chip, text=f"{m['emoji']} {m['titre']} (auto)".strip(), bg=P[TONE_BG[m["ton"]]], fg=P["muted"], padx=6, pady=2, cursor="hand2",
                               font=("TkDefaultFont", 9, "italic"))
                lab.pack(side="left")
                lab.bind("<Button-1>", lambda e, k=k: self.add(k))
                Tooltip(lab, "Détecté d'après les compteurs et les notes de l'élève. Cliquer pour le noter.")
        if not known and not self.winfo_children():
            ttk.Label(self, text="Aucun mot-clé noté", style="Muted.TLabel").pack(side="left", padx=(0, 8))
        mb = ttk.Menubutton(self, text="＋ Mot-clé")
        menu = tk.Menu(mb, tearoff=0)
        for m in bank["mots"]:
            menu.add_command(label=f"{m['emoji']} {m['titre']}".strip(), command=lambda k=m["id"]: self.add(k))
        mb["menu"] = menu
        mb.pack(side="left", pady=2)

    def add(self, k):
        A.add_keyword(self.s, k, self.app.t)
        self.changed()

    def remove(self, k):
        A.remove_keyword(self.s, k, self.app.t)
        self.changed()

    def changed(self):
        self.app.commit()
        self.app.refresh_student(self.s)  # la colonne « Mots-clés » du tableau suit
        self.refresh()
        if self.on_change:
            self.on_change()


class AppreciationDialog(Dialog):
    """Une fenêtre pour rédiger les appréciations d'une classe, élève après élève."""

    def __init__(self, app, cls, student=None, on_close=None):
        super().__init__(app, f"Appréciations — {cls['nom']}", modal=False, size="1120x720")
        self.cls, self.t, self.on_close = cls, app.t, on_close
        self.scale = columns.scale(app.state["settings"])
        self.word = app.per["word"]
        self.students = list(cls["eleves"])
        self.index = self.students.index(student) if student in self.students else 0
        self.used = set()
        self.sugg = []
        self.load_aids()
        self.minsize(900, 560)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.buttons(("Fermer", self.close, "right"), ("Enregistrer et suivant ▶", self.save_next, "right"), ("Enregistrer", self.save, "right"),
                     ("Phrases types et mots-clés…", self.edit_bank, "left"), ("Relecture de la classe…", self.open_review, "left"),
                     ("Importer de PRONOTE…", self.import_pronote, "left"))
        self.bind("<Control-Return>", lambda e: self.save_next())

        top = ttk.Frame(self, padding=(10, 8, 10, 0))
        top.pack(fill="x")
        ttk.Label(top, text=f"Classe {cls['nom']} · {app.per['prefix']}{self.t}", style="Bold.TLabel").pack(side="left")
        self.progress = ttk.Label(top, style="Muted.TLabel")
        self.progress.pack(side="left", padx=14)
        ttk.Button(top, text="Suivant ▶", command=lambda: self.go(1)).pack(side="right")
        ttk.Button(top, text="💡 Conseils de rédaction", command=lambda: AdviceDialog(app)).pack(side="right", padx=(0, 10))
        ttk.Button(top, text="◀ Précédent", command=lambda: self.go(-1)).pack(side="right", padx=4)

        panes = ttk.PanedWindow(self, orient="horizontal")
        panes.pack(fill="both", expand=True, padx=10, pady=8)
        left = ttk.Frame(panes)
        self.tree = ttk.Treeview(left, columns=("etat",), show="tree headings", selectmode="browse", height=20)
        self.tree.heading("#0", text="Élève")
        self.tree.heading("etat", text="")
        self.tree.column("#0", width=190)
        self.tree.column("etat", width=34, anchor="center", stretch=False)
        sb = ttk.Scrollbar(left, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="left", fill="y")
        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        panes.add(left, weight=0)

        right = ttk.Frame(panes)
        panes.add(right, weight=1)
        head = ttk.Frame(right)
        head.pack(fill="x")
        self.name = ttk.Label(head, font=("TkDefaultFont", 14, "bold"))
        self.name.pack(side="left")
        self.genre = tk.StringVar()
        self.genre_hint = ttk.Label(head, style="Muted.TLabel")
        self.genre_hint.pack(side="right")
        for value, label in (("m", "♂ Garçon"), ("f", "♀ Fille")):
            ttk.Radiobutton(head, text=label, value=value, variable=self.genre, command=self.set_genre).pack(side="right", padx=4)
        self.facts = ttk.Label(right, style="Muted.TLabel", wraplength=720, justify="left")
        self.facts.pack(anchor="w", pady=(3, 0))
        self.infos = ttk.Label(right, foreground=P["bad_text"], wraplength=720, justify="left")
        self.infos.pack(anchor="w")
        self.remarks = ttk.Label(right, wraplength=720, justify="left")  # colonnes de texte libre (« Observation »…)
        self.remarks.pack(anchor="w", pady=(2, 0))
        self.pronote = PronotePanel(right, self.use_pronote)  # moyenne, absences, niveaux de maîtrise… copiés depuis PRONOTE
        self.pronote.pack(fill="x", pady=(4, 0))
        ttk.Label(right, text="Mots-clés notés pendant la période (cliquer = une fois de plus)", font=("TkDefaultFont", 9, "bold")).pack(anchor="w", pady=(8, 0))
        self.kwbar = KeywordBar(right, app, self.students[self.index] if self.students else {"events": []}, on_change=self.refresh_suggestions, auto=True)
        self.kwbar.pack(fill="x")
        ttk.Label(right, text="Phrases proposées (cliquer pour ajouter à l'appréciation)", font=("TkDefaultFont", 9, "bold")).pack(anchor="w", pady=(8, 0))
        box = ttk.Frame(right)
        box.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(box, highlightthickness=0, bg=P["bg"], height=230)
        vsb = ttk.Scrollbar(box, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=vsb.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        vsb.pack(side="left", fill="y")
        self.inner = tk.Frame(self.canvas, bg=P["bg"])
        self.win = self.canvas.create_window(0, 0, window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", self.on_canvas)
        for w in (self.canvas, self.inner):
            w.bind("<Enter>", lambda e: self._wheel(True))
            w.bind("<Leave>", lambda e: self._wheel(False))
        row = ttk.Frame(right)
        row.pack(fill="x", pady=(8, 0))
        ttk.Label(row, text="Appréciation", font=("TkDefaultFont", 9, "bold")).pack(side="left")
        self.counter = ttk.Label(row, style="Muted.TLabel")
        self.counter.pack(side="right")
        ttk.Button(row, text="Effacer", command=self.clear).pack(side="right", padx=8)
        self.var_pred = tk.BooleanVar(value=app.values["appPredictif"] == "oui")
        self.var_abbr = tk.BooleanVar(value=app.values["appAbreviations"] == "oui")
        ttk.Checkbutton(row, text="Abréviations (tb → très bien)", variable=self.var_abbr, command=lambda: self.toggle("appAbreviations", self.var_abbr)).pack(side="right", padx=4)
        ttk.Checkbutton(row, text="Prédiction (Tab pour valider)", variable=self.var_pred, command=lambda: self.toggle("appPredictif", self.var_pred)).pack(side="right", padx=4)
        self.text = tk.Text(right, height=5, wrap="word", undo=True, font=("TkDefaultFont", 11), padx=6, pady=4)
        self.text.pack(fill="x")
        self.strip = ttk.Frame(right)
        self.strip.pack(fill="x", pady=(3, 0))
        self.text.bind("<KeyRelease>", self.on_key)
        self.text.bind("<Tab>", self.on_tab)
        self.text.bind("<ButtonRelease-1>", lambda e: self.update_strip())
        ttk.Label(right, text=SYNTAX, style="Muted.TLabel", wraplength=720).pack(anchor="w", pady=(4, 0))
        self.fill_tree()
        self.show(self.index)

    # ---------- liste des élèves ----------
    def label(self, s):
        return f"{s['nom']} {s['prenom']}"

    def fill_tree(self):
        self.tree.delete(*self.tree.get_children())
        for s in self.students:
            self.tree.insert("", "end", iid=s["id"], text=self.label(s), values=("✓" if s["comms"].get(str(self.t)) else "",))

    def on_select(self, e):
        sel = self.tree.selection()
        if sel:
            i = next(n for n, s in enumerate(self.students) if s["id"] == sel[0])
            if i != self.index:
                self.save()
                self.show(i)

    def go(self, d):
        if self.students:
            self.save()
            self.show(max(0, min(len(self.students) - 1, self.index + d)))

    # ---------- élève affiché ----------
    @property
    def s(self):
        return self.students[self.index]

    def show(self, i):
        if not self.students:
            return
        self.index = i
        s, t = self.s, self.t
        self.used = set()
        self.name.configure(text=self.label(s))
        self.tree.selection_set(s["id"])
        self.tree.see(s["id"])
        self.progress.configure(text=f"Élève {i + 1} / {len(self.students)}")
        saved = s.get("genre") in ("f", "m")
        self.genre.set(A.genre_of(s))
        self.genre_hint.configure(text="" if saved else ("genre deviné d'après le prénom — à vérifier" if A.guess_genre(s["prenom"])
                                                          else "genre inconnu : accords au masculin, à choisir"))
        notes = " · ".join(f"{self.app.per['prefix']}{k} : {exchange.note_text(s['notes'][k]) or '–'}" for k in self.app.per["keys"])
        summary = student_summary(self.app, s, t)
        ev, delta = A.evolution(s, t, self.scale)
        trend = "" if ev is None else {"hausse": "  ↗ +", "baisse": "  ↘ ", "stable": "  → "}[ev] + (exchange.fmt_num(delta) if ev != "stable" else "stable")
        self.facts.configure(text=f"Notes (sur {exchange.fmt_num(self.scale)}) : {notes}{trend}" + (f"\n{summary}" if summary else ""))
        infos = " · ".join(x.strip() for x in s["infos"].splitlines() if x.strip())
        self.infos.configure(text=f"⚠ {infos}" if infos else "")
        self.remarks.configure(text="\n".join(f"👁 {titre} : {text}" for titre, text in student_remarks(self.app, s, t)))
        self.pronote.set((s.get("pronote") or {}).get(str(t)), s["comms"].get(str(t), ""))
        self.kwbar.set_student(s)
        self.text.delete("1.0", "end")
        self.text.insert("1.0", s["comms"].get(str(t), ""))
        self.text.edit_reset()
        self.update_counter()
        self.update_strip()
        self.refresh_suggestions()

    def set_genre(self):
        self.s["genre"] = self.genre.get()
        self.app.commit()
        self.genre_hint.configure(text="")
        self.refresh_suggestions()

    # ---------- phrases proposées ----------
    def on_canvas(self, e):
        self.canvas.itemconfigure(self.win, width=e.width)
        for lab in self.phrase_labels():
            lab.configure(wraplength=max(200, e.width - 40))

    def phrase_labels(self):
        return [w for g in self.inner.winfo_children() for w in g.winfo_children() if getattr(w, "is_phrase", False)]

    def refresh_suggestions(self):
        for w in self.inner.winfo_children():
            w.destroy()
        s = self.s
        genre = A.genre_of(s)
        groups = A.suggestions(self.app.state["settings"], s, self.t, self.scale, self.app.values)
        if not groups:
            tk.Label(self.inner, bg=P["bg"], fg=P["muted"], justify="left", wraplength=620, padx=6, pady=10,
                     text="Aucune suggestion : l'élève n'a pas de note pour cette période et aucun mot-clé noté. Ajoutez des mots-clés ci-dessus.").pack(anchor="w")
        names = {"resultats": "Résultats", "evolution": "Évolution", "conclusion": "Conclusion", "piste": "Piste de progrès"}
        width = max(200, self.canvas.winfo_width() - 40)
        for g in groups:
            frame = tk.Frame(self.inner, bg=P["bg"])
            frame.pack(fill="x", pady=(6, 0))
            title = names.get(g["kind"], f"{g.get('emoji', '')} {g['titre']}".strip() + (f"  ×{g['count']}" if g["count"] > 1 else "")
                              + ("  (détecté automatiquement)" if g.get("auto") else ""))
            if g["kind"] in names and g["kind"] != "piste":
                title += f" — {g['titre'].lower()}"
            tk.Label(frame, text=title, bg=P["bg"], fg=P["muted"], font=("TkDefaultFont", 9, "bold")).pack(anchor="w")
            if not g["phrases"]:
                tk.Label(frame, text="(aucune phrase : à ajouter dans « Phrases types et mots-clés… »)", bg=P["bg"], fg=P["muted"]).pack(anchor="w")
            for raw in g["phrases"]:
                txt = A.render(raw, s["prenom"], genre, self.word)
                lab = tk.Label(frame, text=txt, bg=P[TONE_BG.get(g.get("ton", "="), "surface2")] if g["kind"] == "mot" else P["surface"], fg=P["text"],
                               justify="left", anchor="w", wraplength=width, padx=8, pady=4, relief="groove", borderwidth=1, cursor="hand2")
                lab.is_phrase = True
                lab.pack(fill="x", pady=1)
                lab.bind("<Button-1>", lambda e, lab=lab, txt=txt: self.add_phrase(lab, txt))
                if txt in self.used:
                    lab.configure(fg=P["muted"], relief="sunken")
        self.canvas.yview_moveto(0)

    def add_phrase(self, lab, txt):
        cur = self.text.get("1.0", "end-1c")
        self.text.insert("end", (" " if cur and not cur.endswith((" ", "\n")) else "") + txt)
        self.text.see("end")
        self.used.add(txt)
        lab.configure(fg=P["muted"], relief="sunken")
        self.update_counter()

    def _wheel(self, on):
        root = self.winfo_toplevel()
        for ev in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            if on:
                root.bind(ev, self._on_wheel)
            else:
                root.unbind(ev)

    def _on_wheel(self, e):
        self.canvas.yview_scroll(-1 if (e.num == 4 or e.delta > 0) else 1, "units")

    # ---------- texte ----------
    def clear(self):
        self.text.delete("1.0", "end")
        self.used = set()
        self.refresh_suggestions()
        self.update_counter()

    # ---------- aide à la saisie : abréviations et prédiction de mots ----------
    def load_aids(self):
        b = A.bank(self.app.state["settings"])
        self.abbrevs, self.pool = b["abreviations"], A.completion_pool(b)

    def toggle(self, key, var):
        self.app.prefs.set({key: "oui" if var.get() else "non"})
        self.update_strip()

    def on_key(self, e):
        if e.char and e.char in SEPARATORS and self.app.values["appAbreviations"] == "oui":
            before = self.text.get("1.0", "insert-1c")
            r = A.expand_abbreviation(before, self.abbrevs, self.s["prenom"], A.genre_of(self.s), self.word)
            if r:
                n, texte = r
                start = self.text.index(f"insert-1c-{n}c")
                self.text.delete(start, self.text.index("insert-1c"))
                self.text.insert(start, texte)
        self.update_counter()
        self.update_strip()

    def update_strip(self):
        for w in self.strip.winfo_children():
            w.destroy()
        self.sugg = []
        if self.app.values["appPredictif"] != "oui":
            return
        self.sugg = A.complete(self.text.get("1.0", "insert"), self.pool, 4)
        for i, (n, entry) in enumerate(self.sugg):
            lab = tk.Label(self.strip, text=f"⇥ {entry}" if i == 0 else entry, padx=8, pady=2, cursor="hand2",
                           bg=P["accent"] if i == 0 else P["surface2"], fg=P["accent_fg"] if i == 0 else P["text"])
            lab.pack(side="left", padx=(0, 4))
            lab.bind("<Button-1>", lambda e, i=i: self.accept(i))

    def accept(self, i):
        """Remplace le début de mot tapé par la proposition choisie (suivie d'une espace)."""
        n, entry = self.sugg[i]
        start = self.text.index(f"insert-{n}c")
        self.text.delete(start, "insert")
        self.text.insert(start, entry + " ")
        self.text.focus_set()
        self.update_counter()
        self.update_strip()

    def on_tab(self, e):
        if self.sugg:
            self.accept(0)
        else:
            self.text.tk_focusNext().focus_set()
        return "break"

    def update_counter(self):
        v = self.app.values
        n, mx = len(" ".join(self.text.get("1.0", "end-1c").split())), v["appreciationMax"]
        level = A.length_level(n, mx, v["appreciationLimite"])
        self.counter.configure(text=f"{n} / {mx} caractères" + (f" (à ne pas dépasser : {max(v['appreciationLimite'], mx)})" if level == "bad" else ""),
                               foreground=P[level + "_text"] if level else P["muted"])

    def save(self):
        if not self.students:
            return
        s, k = self.s, str(self.t)
        value = " ".join(self.text.get("1.0", "end-1c").split())
        if value != s["comms"].get(k, ""):
            s["comms"][k] = value
            self.app.commit()
            self.app.rebuild_view()
        self.tree.set(s["id"], "etat", "✓" if value else "")

    def save_next(self):
        self.save()
        if self.index + 1 < len(self.students):
            self.show(self.index + 1)

    def close(self):
        self.save()
        self.destroy()
        if self.on_close:
            self.on_close()

    def open_review(self):
        self.save()
        ReviewDialog(self.app, self.cls)

    def import_pronote(self):
        self.save()
        PronoteImportDialog(self.app, self, self.cls, self.t, on_done=self.after_pronote)

    def after_pronote(self):
        """Retour de l'import : la liste (✓) et l'élève affiché reflètent les données reprises."""
        self.fill_tree()
        self.show(self.index)

    def use_pronote(self, text):
        """« Utiliser » : l'appréciation saisie dans PRONOTE remplace le texte en cours (annulable avec Ctrl+Z)."""
        self.text.edit_separator()
        self.text.delete("1.0", "end")
        self.text.insert("1.0", text)
        self.text.edit_separator()
        self.update_counter()
        self.update_strip()
        self.refresh_suggestions()

    def edit_bank(self):
        BankDialog(self.app, self, on_close=self.refresh_all)

    def refresh_all(self):
        self.load_aids()
        self.update_strip()
        self.kwbar.refresh()
        self.refresh_suggestions()


class BankDialog(Dialog):
    """Mots-clés et phrases types : une phrase par ligne, accords avec {sérieux|sérieuse}, {Il}, {prénom}…"""

    def __init__(self, app, parent, on_close=None):
        super().__init__(app, "Phrases types et mots-clés", modal=True, size="940x660", parent=parent)
        self.on_close = on_close
        self.bank = copy.deepcopy(A.bank(app.state["settings"]))
        self.current = None
        self.buttons(("Enregistrer", self.save, "right"), ("Annuler", self.destroy, "right"), ("Ajouter un mot-clé", self.add_keyword, "left"),
                     ("Supprimer ce mot-clé", self.delete_keyword, "left"), ("Rétablir les phrases par défaut", self.reset, "left"),
                     ("Suggérer des abréviations…", self.suggest, "left"))
        body = ttk.Frame(self, padding=10)
        body.pack(fill="both", expand=True)
        left = ttk.Frame(body)
        left.pack(side="left", fill="y")
        self.tree = ttk.Treeview(left, show="tree", selectmode="browse", height=12)
        self.tree.column("#0", width=250)
        vs = ttk.Scrollbar(left, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vs.set)
        self.tree.pack(side="left", fill="y")
        vs.pack(side="left", fill="y")
        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        right = ttk.Frame(body)
        right.pack(side="left", fill="both", expand=True, padx=(12, 0))
        self.title_var, self.emoji_var, self.tone_var = tk.StringVar(), tk.StringVar(), tk.StringVar()
        self.head = ttk.Frame(right)
        self.head.pack(fill="x")
        ttk.Label(self.head, text="Titre").grid(row=0, column=0, sticky="w")
        self.title_entry = ttk.Entry(self.head, textvariable=self.title_var, width=20)
        self.title_entry.grid(row=0, column=1, padx=6, pady=2, sticky="w")
        ttk.Label(self.head, text="Pictogramme").grid(row=0, column=2, sticky="w", padx=(8, 0))
        self.emoji_entry = ttk.Entry(self.head, textvariable=self.emoji_var, width=4)
        self.emoji_entry.grid(row=0, column=3, padx=6, sticky="w")
        ttk.Label(self.head, text="Teinte").grid(row=0, column=4, sticky="w", padx=(10, 0))
        self.tone_box = ttk.Combobox(self.head, state="readonly", width=9, values=["positif", "négatif", "neutre"])
        self.tone_box.grid(row=0, column=5, padx=6, sticky="w")
        ttk.Label(self.head, text="Détection automatique").grid(row=1, column=0, columnspan=2, sticky="w", pady=(4, 0))
        self.auto_box = ttk.Combobox(self.head, state="readonly", width=44, values=["(aucune)"] + [label for _, label in A.AUTO_CHOICES])
        self.auto_box.grid(row=1, column=2, columnspan=4, sticky="w", padx=6, pady=(4, 0))
        self.subtitle = ttk.Label(right, style="Muted.TLabel", wraplength=560, justify="left")
        self.subtitle.pack(anchor="w", pady=(8, 2))
        ttk.Label(right, style="Muted.TLabel", wraplength=640, justify="left", text=(
            "Une phrase par ligne. Accords : {prénom}, {il} / {Il} (il, elle), {masculin|féminin} (ex. {sérieux|sérieuse}, {concentré|concentrée}), "
            "{e} (rien ou « e »), {période} (trimestre ou semestre). Les phrases d'une rubrique « résultats » ou « conclusion » sont proposées selon la "
            "note de l'élève, celles d'« évolution » selon l'écart avec la période précédente.")).pack(side="bottom", anchor="w", pady=(6, 0))
        self.phrases = tk.Text(right, wrap="word", undo=True, font=("TkDefaultFont", 10), padx=6, pady=4)
        self.phrases.pack(fill="both", expand=True)
        self.fill()
        first = self.tree.get_children("mots")
        self.tree.selection_set(first[0] if first else "resultats")

    def fill(self, select=None):
        self.tree.delete(*self.tree.get_children())
        for key, name in (("mots", "Mots-clés"), ("resultats", "Résultats selon la note"), ("evolution", "Évolution depuis la période précédente"),
                          ("pistes", "Pistes de progrès (conseils concrets)"), ("conclusions", "Conclusion selon la note")):
            self.tree.insert("", "end", iid=key, text=name, open=True)
            for r in self.bank[key]:
                label = f"{r.get('emoji', '')} {r['titre']}".strip()
                self.tree.insert(key, "end", iid=f"{key}:{r['id']}", text=label)
        self.tree.insert("", "end", iid="aide", text="Aide à la saisie", open=True)
        self.tree.insert("aide", "end", iid="aide:vocabulaire", text="Mots proposés pendant la frappe")
        self.tree.insert("aide", "end", iid="aide:abreviations", text="Abréviations")
        self.tree.insert("aide", "end", iid="aide:conseils", text="Conseils de rédaction")
        if select:
            self.tree.selection_set(select)

    def rubrique(self, iid):
        if ":" not in iid or iid.startswith("aide:"):
            return None, None
        key, rid = iid.split(":", 1)
        return key, next((r for r in self.bank[key] if r["id"] == rid), None)

    def store(self):
        """Reporte l'éditeur dans la rubrique en cours."""
        if not self.current:
            return
        if self.current == "aide:vocabulaire":
            self.bank["vocabulaire"] = [" ".join(x.split()) for x in self.phrases.get("1.0", "end-1c").splitlines() if x.strip()]
            return
        if self.current == "aide:conseils":
            self.bank["conseils"] = [" ".join(x.split()) for x in self.phrases.get("1.0", "end-1c").splitlines() if x.strip()]
            return
        if self.current == "aide:abreviations":
            out = []
            for line in self.phrases.get("1.0", "end-1c").splitlines():
                abr, sep, texte = line.partition("=")
                if sep and abr.strip() and texte.strip():
                    out.append({"abr": abr.strip(), "texte": texte.strip()})
            self.bank["abreviations"] = out
            return
        key, r = self.rubrique(self.current)
        if r is None:
            return
        r["phrases"] = [" ".join(line.split()) for line in self.phrases.get("1.0", "end-1c").splitlines() if line.strip()]
        if key == "mots":
            r["titre"] = " ".join(self.title_var.get().split())[:40] or r["titre"]
            r["emoji"] = self.emoji_var.get().strip()[:8]
            r["ton"] = {"positif": "+", "négatif": "-", "neutre": "="}.get(self.tone_box.get(), "=")
            r["auto"] = next((k for k, label in A.AUTO_CHOICES if label == self.auto_box.get()), "")
            self.tree.item(self.current, text=f"{r['emoji']} {r['titre']}".strip())

    def on_select(self, e):
        sel = self.tree.selection()
        if not sel:
            return
        self.store()
        self.current = sel[0]
        if sel[0].startswith("aide:"):
            for w in (self.title_entry, self.emoji_entry):
                w.configure(state="disabled")
            self.tone_box.configure(state="disabled")
            self.auto_box.configure(state="disabled")
            self.auto_box.set("")
            self.phrases.configure(state="normal")
            self.phrases.delete("1.0", "end")
            self.title_var.set("")
            self.emoji_var.set("")
            self.tone_box.set("")
            if sel[0] == "aide:conseils":
                self.phrases.insert("1.0", "\n".join(self.bank["conseils"]))
                self.subtitle.configure(text="Conseils de rédaction affichés dans l'assistant (bouton « Conseils de rédaction »), un par ligne. Synthèse de recommandations "
                                             "institutionnelles et académiques : modifiez, supprimez ou ajoutez les vôtres.")
            elif sel[0] == "aide:vocabulaire":
                self.phrases.insert("1.0", "\n".join(self.bank["vocabulaire"]))
                self.subtitle.configure(text="Mots et expressions proposés quand on tape leurs premières lettres dans l'appréciation (un par ligne). "
                                             "Les titres des mots-clés sont proposés aussi. Tab valide la première proposition.")
            else:
                self.phrases.insert("1.0", "\n".join(f"{a['abr']} = {a['texte']}" for a in self.bank["abreviations"]))
                self.subtitle.configure(text="Abréviations remplacées dès qu'on tape une espace ou une ponctuation, une par ligne, sous la forme « tb = très bien ». "
                                             "Le texte peut contenir {prénom}, {il}, {sérieux|sérieuse}…")
            return
        key, r = self.rubrique(sel[0])
        is_kw = key == "mots"
        for w in (self.title_entry, self.emoji_entry):
            w.configure(state="normal" if is_kw else "disabled")
        self.tone_box.configure(state="readonly" if is_kw else "disabled")
        self.auto_box.configure(state="readonly" if is_kw else "disabled")
        self.auto_box.set(next((label for k, label in A.AUTO_CHOICES if r and k == r.get("auto")), "(aucune)") if is_kw else "")
        self.phrases.configure(state="normal" if r else "disabled")
        self.phrases.delete("1.0", "end")
        if r is None:
            self.title_var.set("")
            self.emoji_var.set("")
            self.tone_box.set("")
            self.subtitle.configure(text="Choisissez une rubrique dans la liste.")
            return
        self.title_var.set(r["titre"])
        self.emoji_var.set(r.get("emoji", ""))
        self.tone_box.set({"+": "positif", "-": "négatif", "=": "neutre"}.get(r.get("ton", "="), "neutre"))
        self.phrases.insert("1.0", "\n".join(r["phrases"]))
        self.subtitle.configure(text="Phrases proposées quand ce mot-clé a été noté pour l'élève :" if is_kw else
                                {"resultats": "Phrases proposées pour une note dans cette tranche (ramenée sur 20) :",
                                 "evolution": "Phrases proposées selon l'évolution de la note :",
                                 "pistes": "Pistes de progrès proposées quand la note est inférieure à 14/20 ou qu'un mot-clé négatif est noté (un conseil concret, applicable dès la période suivante) :",
                                 "conclusions": "Phrases de conclusion proposées pour une note dans cette tranche :"}[key])

    def suggest(self):
        """Propose des abréviations d'après les expressions les plus courantes des commentaires déjà enregistrés (25 au plus)."""
        self.store()
        texts = [c for cls in self.app.state["classes"] for s in cls["eleves"] for c in s["comms"].values() if isinstance(c, str) and c.strip()]
        names = [w for cls in self.app.state["classes"] for s in cls["eleves"] for w in (s["nom"] + " " + s["prenom"]).replace("-", " ").split()]
        found = A.suggest_abbreviations(texts, self.bank["abreviations"], names)
        if not found:
            messagebox.showinfo("Suggestions d'abréviations", f"Aucune expression ne revient assez souvent : il en faut au moins {A.SUGGEST_MIN_DOCS} commentaires "
                                f"({len(texts)} commentaire(s) enregistré(s)).", parent=self)
            return
        AbbrevSuggestDialog(self.app, self, found, self.add_abbreviations)

    def add_abbreviations(self, items):
        """Ajoute les abréviations retenues à la liste (rubrique « Abréviations » ; elles sont enregistrées avec « Enregistrer »)."""
        self.tree.selection_set("aide:abreviations")
        self.update_idletasks()
        self.current = "aide:abreviations"
        cur = self.phrases.get("1.0", "end-1c").rstrip("\n")
        self.phrases.insert("end", ("\n" if cur else "") + "\n".join(f"{a} = {t}" for a, t in items))
        self.store()

    def add_keyword(self):
        self.store()
        from tkinter import simpledialog
        titre = simpledialog.askstring("Nouveau mot-clé", "Titre du mot-clé (ex. Oral) :", parent=self)
        titre = " ".join((titre or "").split())[:40]
        if not titre:
            return
        rid = A.new_keyword_id(titre, self.bank)
        self.bank["mots"].append({"id": rid, "titre": titre, "emoji": "", "ton": "=", "auto": "", "phrases": []})
        self.current = None
        self.fill(f"mots:{rid}")

    def delete_keyword(self):
        key, r = self.rubrique(self.tree.selection()[0]) if self.tree.selection() else (None, None)
        if key != "mots" or r is None:
            messagebox.showinfo("Mots-clés", "Sélectionnez un mot-clé dans la liste.", parent=self)
            return
        if messagebox.askyesno("Supprimer le mot-clé", f"Supprimer « {r['titre']} » et ses phrases ?\n(Les mots-clés déjà notés pour des élèves restent dans leur journal.)", parent=self):
            self.bank["mots"].remove(r)
            self.current = None
            self.fill("mots")

    def reset(self):
        if messagebox.askyesno("Phrases par défaut", "Remplacer tous les mots-clés et toutes les phrases par ceux du programme ?", parent=self):
            self.bank = A.default_bank()
            self.current = None
            self.fill("mots")

    def save(self):
        self.store()
        self.app.state["settings"]["appreciation"] = A.sanitize_bank(self.bank)
        self.app.commit()
        cb = self.on_close
        self.destroy()
        if cb:
            cb()


class ReviewDialog(Dialog):
    """Relecture : toutes les appréciations de la classe sur une page, avec les alertes (vide, trop longue, phrase reprise dans plusieurs
    appréciations, prénom d'un autre élève)."""

    def __init__(self, app, cls):
        super().__init__(app, f"Relecture des appréciations — {cls['nom']}", modal=False, size="1020x700")
        self.cls, self.t = cls, app.t
        self.only = tk.BooleanVar(value=False)
        self.buttons(("Fermer", self.destroy, "right"), ("Actualiser", self.refresh, "left"))
        top = ttk.Frame(self, padding=(10, 8))
        top.pack(fill="x")
        self.summary = ttk.Label(top, wraplength=700, justify="left")
        self.summary.pack(side="left")
        ttk.Checkbutton(top, text="Seulement les appréciations à revoir", variable=self.only, command=self.refresh).pack(side="right")
        box = ttk.Frame(self)
        box.pack(fill="both", expand=True, padx=10)
        self.canvas = tk.Canvas(box, highlightthickness=0, bg=P["bg"])
        vsb = ttk.Scrollbar(box, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=vsb.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        vsb.pack(side="left", fill="y")
        self.inner = tk.Frame(self.canvas, bg=P["bg"])
        self.win = self.canvas.create_window(0, 0, window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", self.on_canvas)
        for w in (self.canvas, self.inner):
            w.bind("<Enter>", lambda e: self._wheel(True))
            w.bind("<Leave>", lambda e: self._wheel(False))
        self.refresh()

    def on_canvas(self, e):
        self.canvas.itemconfigure(self.win, width=e.width)
        for lab in getattr(self, "wrapped", []):
            lab.configure(wraplength=max(240, e.width - 40))

    def _wheel(self, on):
        root = self.winfo_toplevel()
        for ev in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            if on:
                root.bind(ev, lambda e: self.canvas.yview_scroll(-1 if (e.num == 4 or e.delta > 0) else 1, "units"))
            else:
                root.unbind(ev)

    def refresh(self):
        mx, lim = self.app.values["appreciationMax"], max(self.app.values["appreciationLimite"], self.app.values["appreciationMax"])
        rows, sm = A.review(self.cls, self.t, mx, lim)
        y = self.canvas.yview()[0]
        for w in self.inner.winfo_children():
            w.destroy()
        self.wrapped = []
        word = self.app.per["prefix"] + str(self.t)
        bits = [f"{sm['total']} élèves ({word})"]
        for n, one, many in ((sm["vides"], "à écrire", "à écrire"), (sm["longues"], "un peu longue", "un peu longues"), (sm["trop_longs"], "trop longue", "trop longues"),
                             (sm["repetees"], "avec une phrase répétée", "avec une phrase répétée"), (sm["prenoms"], "avec un prénom d'un autre élève", "avec un prénom d'un autre élève")):
            if n:
                bits.append(f"{n} {one if n == 1 else many}")
        self.summary.configure(text=" · ".join(bits) if len(bits) > 1 else bits[0] + " · rien à signaler")
        shown = 0
        for r in rows:
            alerts = []
            if r["vide"]:
                alerts.append(("À écrire.", "warn"))
            if r["longue"]:
                alerts.append((f"Un peu longue : {r['longueur']} caractères pour {mx} visés.", "warn"))
            if r["trop_long"]:
                alerts.append((f"Trop longue : {r['longueur']} caractères pour {lim} au plus.", "bad"))
            for sent in r["repetees"]:
                alerts.append((f"Phrase reprise dans plusieurs appréciations : « {sent} »", "warn"))
            if r["autres_prenoms"]:
                alerts.append(("Prénom d'un autre élève dans le texte : " + ", ".join(r["autres_prenoms"]), "bad"))
            if self.only.get() and not alerts:
                continue
            shown += 1
            card = tk.Frame(self.inner, bg=P["surface"], highlightthickness=1, highlightbackground=P["border"])
            card.pack(fill="x", pady=3, padx=1)
            head = tk.Frame(card, bg=P["surface"])
            head.pack(fill="x", padx=8, pady=(6, 0))
            tk.Label(head, text=f"{r['nom']} {r['prenom']}", bg=P["surface"], fg=P["text"], font=("TkDefaultFont", 10, "bold")).pack(side="left")
            note = exchange.note_text(r["note"])
            tk.Label(head, text=f"  {note}" if note else "", bg=P["surface"], fg=P["muted"]).pack(side="left")
            ttk.Button(head, text="Modifier…", command=lambda sid=r["id"]: self.edit(sid)).pack(side="right")
            tk.Label(head, text=f"{r['longueur']} / {mx}", bg=P["surface"], fg=P["bad_text"] if r["trop_long"] else P["warn_text"] if r["longue"] else P["muted"]).pack(side="right", padx=8)
            lab = tk.Label(card, text=r["texte"] or "(pas encore écrite)", bg=P["surface"], fg=P["text"] if r["texte"] else P["muted"], justify="left", anchor="w",
                           wraplength=max(240, self.canvas.winfo_width() - 40), padx=8)
            lab.pack(fill="x", pady=(2, 2))
            self.wrapped.append(lab)
            for text, level in alerts:
                a = tk.Label(card, text="⚠ " + text, bg=P[level], fg=P["text"], justify="left", anchor="w", wraplength=max(240, self.canvas.winfo_width() - 60), padx=8, pady=1)
                a.pack(fill="x", padx=8, pady=(0, 3))
                self.wrapped.append(a)
        if not shown:
            tk.Label(self.inner, text="Rien à revoir." if rows else "Cette classe n'a pas d'élèves.", bg=P["bg"], fg=P["muted"], pady=20).pack()
        self.update_idletasks()
        self.canvas.yview_moveto(y)

    def edit(self, sid):
        s = next(x for x in self.cls["eleves"] if x["id"] == sid)
        AppreciationDialog(self.app, self.cls, s, on_close=self.refresh)


class AdviceDialog(Dialog):
    """Conseils de rédaction d'une appréciation (liste modifiable dans « Phrases types et mots-clés… »)."""

    def __init__(self, app):
        super().__init__(app, "Conseils de rédaction", modal=False, size="720x520")
        self.buttons(("Fermer", self.destroy, "right"))
        body = ttk.Frame(self, padding=14)
        body.pack(fill="both", expand=True)
        conseils = A.bank(app.state["settings"])["conseils"]
        if not conseils:
            ttk.Label(body, style="Muted.TLabel", wraplength=640, text="Aucun conseil enregistré. Vous pouvez en écrire dans « Phrases types et mots-clés… » → « Conseils de rédaction ».").pack(anchor="w")
        for c in conseils:
            row = ttk.Frame(body)
            row.pack(fill="x", pady=3)
            ttk.Label(row, text="•", width=2).pack(side="left", anchor="n")
            ttk.Label(row, text=c, wraplength=640, justify="left").pack(side="left", fill="x", expand=True)
        ttk.Label(body, style="Muted.TLabel", wraplength=640, justify="left", text=(
            "Synthèse établie d'après la page Éduscol « Collège : les bilans » (acquis, progrès, conseils pour progresser, vie scolaire), un guide académique "
            "de rédaction du bulletin (académie de Lyon) et des recommandations de praticiens : voir le README. Modifiable : « Phrases types et mots-clés… » → "
            "« Aide à la saisie » → « Conseils de rédaction ».")).pack(anchor="w", pady=(12, 0))


class AbbrevSuggestDialog(Dialog):
    """Abréviations proposées d'après les commentaires enregistrés : on coche celles à garder (et on peut en modifier la clé ou le texte)."""

    def __init__(self, app, parent, found, on_add):
        super().__init__(app, "Suggestions d'abréviations", modal=True, size="860x640", parent=parent)
        self.on_add, self.rows = on_add, []
        self.buttons(("Ajouter la sélection", self.add, "right"), ("Annuler", self.destroy, "right"), ("Tout cocher / décocher", self.toggle_all, "left"))
        ttk.Label(self, wraplength=800, justify="left", padding=(12, 10, 12, 4), text=(
            f"Mots et expressions qui reviennent dans vos commentaires enregistrés ({len(found)} proposition(s), 25 au plus). Cochez celles à garder ; "
            "vous pouvez modifier l'abréviation et le texte. Elles sont ajoutées à la liste, que vous enregistrez ensuite.")).pack(anchor="w")
        box = ttk.Frame(self, padding=(12, 0))
        box.pack(fill="both", expand=True)
        canvas = tk.Canvas(box, highlightthickness=0, bg=P["bg"])
        vsb = ttk.Scrollbar(box, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=vsb.set)
        canvas.pack(side="left", fill="both", expand=True)
        vsb.pack(side="left", fill="y")
        inner = ttk.Frame(canvas)
        canvas.create_window(0, 0, window=inner, anchor="nw")
        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        for n, f in enumerate(found):
            var, abr, texte = tk.BooleanVar(value=True), tk.StringVar(value=f["abr"]), tk.StringVar(value=f["texte"])
            ttk.Checkbutton(inner, variable=var).grid(row=n, column=0, padx=(0, 4), pady=2)
            ttk.Entry(inner, textvariable=abr, width=8).grid(row=n, column=1, padx=2)
            ttk.Label(inner, text="=").grid(row=n, column=2)
            ttk.Entry(inner, textvariable=texte, width=52).grid(row=n, column=3, padx=2)
            ttk.Label(inner, text=f"{f['docs']} commentaires", style="Muted.TLabel").grid(row=n, column=4, padx=8)
            self.rows.append((var, abr, texte))

    def toggle_all(self):
        on = not all(v.get() for v, _, _ in self.rows)
        for v, _, _ in self.rows:
            v.set(on)

    def add(self):
        items = [(a.get().strip(), t.get().strip()) for v, a, t in self.rows if v.get() and a.get().strip() and t.get().strip()]
        cb = self.on_add
        self.destroy()
        if items:
            cb(items)
