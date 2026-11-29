"""Tableau d'une classe : colonnes configurables, en-têtes fixes, colonnes redimensionnables,
textes qui passent à la ligne, valeurs modifiables en cliquant dessus."""
import math
import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox, ttk

from .. import appreciation, columns, exchange, model
from ..prefs import COLUMN_MIN
from .theme import P

# Dimensions selon la densité : hauteur de ligne, largeur des boutons d'incrément et du total.
LAYOUTS = {
    "compact": {"row_h": 26, "char": 6, "pad": 11, "min_btn": 17, "total": 34, "gap": 6, "avg": 58},
    "normal": {"row_h": 30, "char": 7, "pad": 14, "min_btn": 20, "total": 40, "gap": 8, "avg": 66},
}
# Largeur par défaut (compact, normal) de chaque sorte de colonne
WIDTHS = {"numero": (30, 40), "nom": (108, 150), "prenom": (94, 125), "infos": (104, 150), "note": (46, 64),
          "xnote": (52, 64), "xtext": (150, 200), "xlist": (110, 140), "xcheck": (46, 56), "comment": (280, 340), "fiche": (34, 40), "mots": (170, 220)}
COUNTER_KINDS = ("seance", "counter")


class Col:
    """Spécification d'une colonne : clé (stable, sert à mémoriser sa largeur), type, titre, pictogramme, réglages."""

    def __init__(self, key, kind, title, icon="", cfg=None, event=None, per_period=False):
        self.key, self.kind, self.title, self.icon, self.cfg = key, kind, title, icon, cfg or {}
        self.event = event or key          # type d'entrée du journal (colonnes à compteur)
        self.per_period = per_period       # le titre porte la période affichée : « (T1) »

    @property
    def increments(self):
        return self.cfg.get("increments", [])

    @property
    def levels(self):
        """Niveaux de la colonne (colonne à niveaux), du meilleur au moins bon."""
        return columns.grade_cfg(self.cfg)["niveaux"]


def build_columns(app):
    """Liste ordonnée des colonnes selon la configuration (données) et la période (trimestres / semestres)."""
    settings, per = app.state["settings"], app.per
    compact = app.values["affichage"] == "compact"
    sc = columns.scale(settings)
    note_suffix = f" /{exchange.fmt_num(sc)}" if not compact else ""
    defs = {}  # clé de configuration -> colonnes qu'elle produit (« notes » : une colonne par période)
    for key, kind in (("numero", "num"), ("nom", "nom"), ("prenom", "prenom"), ("infos", "infos")):
        b = columns.base(settings, key, short=compact)
        if b["visible"]:
            defs[key] = [Col(key, kind, b["titre"], b["emoji"])]
    b = columns.base(settings, "notes", short=compact)
    if b["visible"]:
        defs["notes"] = [Col(f"note{k}", "note", f"{per['prefix']}{k}{note_suffix}", b["emoji"]) for k in per["keys"]]
    for key in columns.BUILTIN_ORDER:
        cfg = columns.builtin(settings, key, short=compact)
        if cfg["visible"]:
            kind = "grade" if key in columns.GRADE_KEYS else "seance" if key.startswith("seance") else "counter"
            defs[key] = [Col(key, kind, cfg["titre"], cfg["emoji"], cfg, event=columns.BUILTIN_EVENT[key], per_period=True)]
    customs = columns.customs(settings)
    for c in (c for c in customs if c["visible"]):
        kind = {"compteur": "counter", "note": "xnote", "texte": "xtext", "liste": "xlist", "coche": "xcheck", "niveaux": "grade"}[c["type"]]
        defs[c["id"]] = [Col(c["id"], kind, c["titre"], c["emoji"], c, per_period=True)]
    b = columns.base(settings, "mots", short=compact)
    if b["visible"]:
        defs["mots"] = [Col("mots", "mots", b["titre"], b["emoji"])]
    b = columns.base(settings, "comm", short=compact)
    if b["visible"]:
        defs["comm"] = [Col("comm", "comment", b["titre"], b["emoji"])]
    b = columns.base(settings, "fiche", short=compact)
    if b["visible"]:  # pour la fiche, le pictogramme est celui du bouton de chaque ligne (pas celui de l'en-tête)
        defs["fiche"] = [Col("fiche", "fiche", b["titre"], cfg={"emoji": b["emoji"]})]
    return [col for key in columns.order(settings, [c["id"] for c in customs]) for col in defs.get(key, [])]


def wrapped_lines(text, font, width, cache=None):
    """Nombre de lignes qu'occupe `text` dans `width` pixels (retour à la ligne entre les mots, comme Tk).
    `cache` (dictionnaire facultatif) mémorise la largeur des mots déjà mesurés : chaque mesure est un appel à Tk, et les mêmes mots reviennent sans cesse."""
    if cache is None:
        cache = {}

    def measure(word):
        w = cache.get(word)
        if w is None:
            w = cache[word] = font.measure(word)
        return w

    if "\n" not in text and measure(text) <= width:  # le cas le plus courant : tout tient sur une ligne
        return 1
    space, total = measure(" "), 0
    for paragraph in text.split("\n"):
        lines, used = 1, 0
        for word in paragraph.split(" "):
            w = measure(word)
            if used == 0:
                used = w
            elif used + space + w <= width:
                used += space + w
            else:
                lines, used = lines + 1, w
            if w > width:  # mot plus long que la colonne : Tk le coupe
                lines, used = lines + w // width, w % width
        total += lines
    return total


def counter_state(app, col, student, t):
    """(valeur, niveau d'alerte) d'une colonne à compteur pour un élève et une période. Niveau : 'ok', 'warn', 'bad' ou ''.
    Partagé par le tableau et le plan de classe."""
    v = app.values
    if col.kind == "seance":
        plus, moins = model.seance(student, t)
        if col.key == "seancePlus":
            return plus, "ok" if plus >= v["seancePlusVert"] else ""
        return moins, "bad" if moins <= -v["seanceMoinsRouge"] else "warn" if moins < 0 else ""
    n = model.total(student, col.event, t)
    if col.key in ("travail", "oubli"):
        return n, model.level(n, v[col.key + "Orange"], v[col.key + "Rouge"])
    orange, rouge = col.cfg.get("orange"), col.cfg.get("rouge")  # colonne personnalisée : alerte seulement si des seuils existent
    return n, model.level(n, orange or float("inf"), rouge or float("inf")) if (orange or rouge) else ""


def grade_mean_of(col, student, t):
    """Moyenne (de 1 à n, ou None) d'une colonne à niveaux selon sa règle de calcul."""
    g = columns.grade_cfg(col.cfg)
    return model.grade_mean(student, col.event, t, g["regle"], g["x"], len(g["niveaux"]))


def grade_state(app, col, student, t):
    """(note finale affichée, niveau d'alerte, nombre de notes prises en compte) d'une colonne à niveaux pour un élève et une période."""
    g = columns.grade_cfg(col.cfg)
    mean = grade_mean_of(col, student, t)
    return (model.grade_text(mean, g["niveaux"]), model.grade_level(mean, len(g["niveaux"])),
            len(model.grade_events(student, col.event, t, g["regle"], g["x"])))


def direct_levels(levels):
    """Noms assez courts pour avoir chacun son bouton dans le tableau ; sinon un seul bouton ouvre un menu."""
    return all(len(name) <= 3 for name in levels)


def parse_grade(text, maxi=20):
    """'' -> None ; '14,5' -> 14.5 ; 'a' / 'n' / 'd' (Abs, N.Not, Disp, comme dans PRONOTE) -> 'a' / 'n' / 'd' ;
    texte invalide ou hors de 0..maxi -> ValueError."""
    text = text.strip()
    if not text:
        return None
    code = exchange.note_code(text)
    if code:
        return code
    v = float(text.replace(",", "."))
    if not 0 <= v <= maxi:
        raise ValueError
    return v


ANGLE = 60  # inclinaison des titres (carnet papier)


class Tooltip:
    """Bulle d'aide affichée après un court délai (titre complet d'une colonne dont on ne voit que le pictogramme ou un titre raccourci).
    Avec `text`, elle suit le survol du widget ; sans, on l'appelle à la main (`schedule` / `hide`), par exemple pour les éléments d'un canvas."""

    def __init__(self, widget, text=None):
        self.widget, self.text, self.pos, self.tip, self.job = widget, text, None, None, None
        if text is not None:
            widget.bind("<Enter>", lambda e: self.schedule(self.text), add="+")
            for ev in ("<Leave>", "<ButtonPress>", "<Destroy>"):
                widget.bind(ev, self.hide, add="+")

    def schedule(self, text, pos=None):
        self.hide()
        self.text, self.pos = text, pos
        self.job = self.widget.after(450, self._show)

    def _show(self):
        self.job = None
        try:
            x, y = self.pos or (self.widget.winfo_rootx() + 10, self.widget.winfo_rooty() + self.widget.winfo_height() + 4)
            self.tip = tk.Toplevel(self.widget)
            self.tip.wm_overrideredirect(True)
            self.tip.wm_geometry(f"+{x}+{y}")
            tk.Label(self.tip, text=self.text, bg=P["surface"], fg=P["text"], relief="solid", borderwidth=1, padx=6, pady=2).pack()
        except tk.TclError:
            self.tip = None

    def hide(self, e=None):
        try:
            if self.job:
                self.widget.after_cancel(self.job)
        except tk.TclError:
            pass
        self.job = None
        if self.tip is not None:
            try:
                self.tip.destroy()
            except tk.TclError:
                pass
            self.tip = None


class ClassTable(ttk.Frame):
    def __init__(self, parent, app, cls):
        super().__init__(parent)
        self.app, self.cls = app, cls
        self.rows = []
        self.mode = app.values["affichage"] if app.values["affichage"] in LAYOUTS else "compact"
        self.layout = LAYOUTS[self.mode]
        self.row_h = self.layout["row_h"]
        self.per = app.per
        self.scale = columns.scale(app.state["settings"])
        self.cols = build_columns(app)
        self.titres = app.values["titresColonnes"]  # « texte », « icones » ou « inclines »
        self.icon_only = set(columns.icon_only_keys(app.state["settings"]))  # colonnes dont le titre est remplacé par leur pictogramme
        self._init_fonts()
        self.word_widths = {}  # largeur des mots déjà mesurés (police du tableau)
        self.defaults = [self.default_width(c) for c in self.cols]
        saved = app.prefs.widths(self.mode)  # largeurs réglées à la souris, par clé de colonne
        self.widths = [saved.get(c.key, d) for c, d in zip(self.cols, self.defaults)]
        self.index = {c.key: i for i, c in enumerate(self.cols)}
        self.total_w = sum(self.widths)
        self.head_h = self.row_h
        self._drag = None
        self._cdrag = None  # déplacement d'une colonne par glisser-déposer de son titre
        self.guide = tk.Frame(self, width=2, bg=P["accent"])  # repère affiché pendant le redimensionnement d'une colonne
        # Deux zones côte à côte : les colonnes figées (à gauche, ne défilent pas horizontalement) et les autres (à droite).
        # Le défilement vertical est commun ; seules les colonnes de droite défilent vers la gauche ou la droite.
        self.nfix, self.fix_w, self.head_extra, self._region_h = 0, 0, 0, 0
        self._tips = {}
        self.hdrL = tk.Canvas(self, height=self.row_h, width=1, highlightthickness=0, bg=P["surface2"])
        self.bodyL = tk.Canvas(self, width=1, highlightthickness=0, bg=P["surface"])
        self.sep = tk.Frame(self, width=2, bg=P["border"])  # trait entre les colonnes figées et les autres
        self.hdr = tk.Canvas(self, height=self.row_h, highlightthickness=0, bg=P["surface2"])
        self.body = tk.Canvas(self, highlightthickness=0, bg=P["surface"])
        self.vsb = ttk.Scrollbar(self, orient="vertical", command=self._yview)
        self.hsb = ttk.Scrollbar(self, orient="horizontal", command=self._xview)
        self.body.configure(yscrollcommand=self._yset, xscrollcommand=self._xset)
        self.hdr.grid(row=0, column=2, sticky="ew")
        self.body.grid(row=1, column=2, sticky="nsew")
        self.vsb.grid(row=1, column=3, sticky="ns")
        self.hsb.grid(row=2, column=2, sticky="ew")
        self.rowconfigure(1, weight=1)
        self.columnconfigure(2, weight=1)
        self.hfL = tk.Frame(self.hdrL, bg=P["surface2"])
        self.bfL = tk.Frame(self.bodyL, bg=P["surface"])
        self.hf = tk.Frame(self.hdr, bg=P["surface2"])
        self.bf = tk.Frame(self.body, bg=P["surface"])
        for canvas, frame in ((self.hdrL, self.hfL), (self.bodyL, self.bfL), (self.hdr, self.hf), (self.body, self.bf)):
            canvas.create_window(0, 0, window=frame, anchor="nw")
        self.bf.bind("<Configure>", lambda e: self._set_regions())
        self.bfL.bind("<Configure>", lambda e: self._set_regions())
        # la molette est captée dès que le pointeur est n'importe où dans le tableau (colonnes figées, autres colonnes, cases…)
        self.bind("<Enter>", lambda e: self._pointer(e, True))
        self.bind("<Leave>", lambda e: self._pointer(e, False))
        self._resize_job = None
        self.bind("<Configure>", self._on_resize)
        self.build()

    def _init_fonts(self):
        base = tkfont.nametofont("TkDefaultFont")
        size = base.actual("size")
        size = size + 1 if size < 0 else size - 1  # un point de moins que la police par défaut
        self.font, self.bold = (base.actual("family"), size), (base.actual("family"), size, "bold")
        self.measure = tkfont.Font(font=self.font)
        self.head_font = tkfont.Font(family=self.font[0], size=self.font[1] - 1, weight="bold")
        self.icon_font = tkfont.Font(family="Segoe UI Emoji" if "Segoe UI Emoji" in tkfont.families() else self.font[0], size=self.font[1] + 4)
        self.linespace = self.measure.metrics("linespace")
        probe = ttk.Button(self, text="A", style="Letter.Mini.TButton")  # largeur réelle d'un bouton de lettre
        probe.update_idletasks()
        self.letter_w = probe.winfo_reqwidth()
        probe.destroy()

    # ---------- dimensions ----------
    def button_width(self, label):
        lay = self.layout
        return max(lay["min_btn"], lay["char"] * len(label) + lay["pad"])

    def counter_labels(self, col):
        symbolic = col.key in ("travail", "oubli")
        return [(v, columns.increment_label(v, symbolic)) for v in col.increments]

    def default_width(self, col):
        """Largeur par défaut : celle de la sorte de colonne, mais assez pour que le plus long mot du titre ne soit pas coupé."""
        i = 0 if self.mode == "compact" else 1
        if col.kind == "note":
            width = WIDTHS["note"][i]
        elif col.kind == "grade":  # un bouton par niveau (ou « Noter ▾ »), puis la note finale
            width = sum(self.grade_button_widths(col)) + self.grade_avg_width(col) + self.layout["gap"]
        elif col.kind in COUNTER_KINDS:
            labels = [lab for _, lab in self.counter_labels(col)]
            width = sum(self.button_width(x) for x in labels) + self.layout["total"] + self.layout["gap"] + 2 * len(labels)
        else:
            width = WIDTHS[{"num": "numero"}.get(col.kind, col.kind)][i]
        if col.kind == "xlist":  # assez large pour le plus long choix, flèche du menu comprise
            width = max(width, max((self.measure.measure(c) for c in col.cfg.get("choix", [])), default=0) + 44)
        if self.rotated(col) or self.iconic(col):  # le titre n'impose plus sa largeur
            return width
        title = col.title + (f" ({self.per['prefix']}{self.app.t})" if col.per_period else "")
        whole = self.head_font.measure(title.upper()) + 16
        longest = max((self.head_font.measure(w) for w in title.upper().split()), default=0) + 16
        # titre court : tenir sur une ligne ; titre long : au moins son plus long mot (le reste passe à la ligne)
        return max(width, whole if whole <= 130 else min(longest, 220))

    def rotated(self, col):
        """Titre incliné ? (mode « inclinés » : toutes les colonnes qui ont un titre, donc pas « fiche »)"""
        return self.titres == "inclines" and bool(col.title) and not self.iconic(col)

    def iconic(self, col):
        """Pictogramme seul ? (les colonnes qui n'ont pas de pictogramme gardent leur titre)"""
        return bool(col.icon) and (self.titres == "icones" or self.config_key(col) in self.icon_only)

    def rotated_text(self, col):
        """Titre incliné, raccourci (…) pour tenir sous la hauteur maximale ; (texte, longueur en pixels).
        Il peut déborder sur les colonnes voisines, comme sur un carnet papier."""
        text = col.title.upper()
        t = self.head_font.metrics("linespace")
        room = (self.head_cap() - t * math.cos(math.radians(ANGLE)) - 10) / math.sin(math.radians(ANGLE))
        if self.head_font.measure(text) > room:
            while text and self.head_font.measure(text + "…") > room:
                text = text[:-1]
            text = text.rstrip() + "…"
        return text, self.head_font.measure(text)

    def head_cap(self):
        return 150 if self.mode == "compact" else 180

    def _slanted_head(self, pre, t):
        """En-tête « carnet papier » : un seul dessin par zone (colonnes figées / défilantes). Chaque titre de données est incliné à 60°,
        centré entre deux traits inclinés."""
        sin, cos, tan = (f(math.radians(ANGLE)) for f in (math.sin, math.cos, math.tan))
        lh = self.head_font.metrics("linespace")
        items, need, longest = [], self.row_h, 0
        for i, col in enumerate(self.cols):
            title = col.title + (f" ({pre}{t})" if col.per_period else "")
            if self.iconic(col):
                need = max(need, self.icon_font.metrics("linespace") + 14)
                items.append((i, "icon", col.icon, title))
            elif self.rotated(col):
                text, length = self.rotated_text(col)
                need, longest = max(need, math.ceil(length * sin + lh * cos + 4 + 6)), max(longest, length)
                items.append((i, "rot", text, title))
            else:
                text = title.upper()
                need = max(need, wrapped_lines(text, self.head_font, max(10, self.widths[i] - 14)) * lh + 14)
                items.append((i, "flat", text, title))
        self.head_h = H = need
        self.head_extra = int(longest * cos / 1 + lh) + 10  # place pour le débordement du dernier titre incliné
        edges = {self.hdrL: [], self.hdr: []}
        for i, kind, text, title in items:
            rot = kind == "rot"
            cv = self.hdrL if i < self.nfix else self.hdr
            x = sum(self.widths[:i]) if i < self.nfix else sum(self.widths[self.nfix:i])
            w = self.widths[i]
            edges[cv].append((x + w, i))
            if rot:
                cv.create_line(x, H, x + H / tan, 0, fill=P["border"], tags="head")
                px = x + w / 2 + (lh / 2) / sin + 4 / tan  # la ligne médiane du titre passe par le milieu de la colonne
                cv.create_text(px, H - 4, text=text, angle=ANGLE, anchor="sw", font=self.head_font, fill=P["muted"], tags=("head", f"t{i}"))
                self._canvas_tip(cv, f"t{i}", title)
            elif kind == "icon":
                cv.create_text(x + w / 2, H - 6, text=text, anchor="s", font=self.icon_font, fill=P["text"], tags=("head", f"t{i}"))
                cv.create_line(x + w - 1, H - lh - 10, x + w - 1, H - 4, fill=P["border"], tags="head")
                self._canvas_tip(cv, f"t{i}", title)
            else:
                cv.create_text(x + w / 2, H - 6, text=text, anchor="s", width=max(10, w - 14), justify="center", font=self.head_font,
                               fill=P["muted"], tags="head")
                cv.create_line(x + w - 1, H - lh - 10, x + w - 1, H - 4, fill=P["border"], tags="head")
        for cv, lst in edges.items():
            self._bind_edges(cv, lst, H)

    def _canvas_tip(self, cv, tag, title):
        tip = self._tips.setdefault(cv, Tooltip(cv))
        cv.tag_bind(tag, "<Enter>", lambda e: tip.schedule(title, (e.x_root + 10, e.y_root + 16)))
        cv.tag_bind(tag, "<Leave>", lambda e: tip.hide())

    def _bind_edges(self, cv, edges, H):
        """Poignées de redimensionnement d'un en-tête dessiné : bord droit de chaque colonne, dans la bande du bas (là où commencent les traits)."""
        def hit(e):
            x = cv.canvasx(e.x)
            if e.y < H - 30:
                return None
            for edge, i in edges:
                if abs(x - edge) <= 4 and self.cols[i].kind != "fiche":
                    return i
            return None

        def motion(e):
            cv.configure(cursor="sb_h_double_arrow" if hit(e) is not None else "")

        def press(e):
            i = hit(e)
            if i is not None:
                self._drag_start(i, e)
            else:
                self._col_press(e, self._col_at(e.x_root)[0])

        def double(e):
            i = hit(e)
            if i is not None:
                self._drag = None
                self.reset_width(i)

        cv.bind("<Motion>", motion)
        cv.bind("<Button-3>", lambda e: self.column_menu(self._col_at(e.x_root)[0], e))
        cv.bind("<ButtonPress-1>", press)
        cv.bind("<B1-Motion>", self._drag_move)
        cv.bind("<ButtonRelease-1>", self._drag_end)
        cv.bind("<Double-Button-1>", double)

    def use_buttons(self, col):
        """Un bouton par niveau ? Seulement si le réglage « Un bouton par niveau » est choisi et que les noms sont courts."""
        return self.app.values["niveauxAffichage"] == "boutons" and direct_levels(col.levels)

    def grade_button_widths(self, col):
        """Largeur de chaque bouton d'une colonne à niveaux (un par niveau, ou un seul « Noter ▾ » ouvrant le menu des niveaux)."""
        names = col.levels
        if self.use_buttons(col):
            return [max(self.letter_w, self.measure.measure(n) + 12) + 2 for n in names]
        return [self.measure.measure("Noter ▾") + 16]

    def grade_avg_width(self, col):
        """Largeur de la note finale : « non noté » ou le plus long niveau avec son + ou −."""
        widest = max(self.measure.measure(n + "−") for n in col.levels) + 14
        return max(self.layout["avg"], widest)

    def cell(self, parent, row, col, bg=None):
        """Case de largeur fixe : garantit l'alignement des en-têtes avec les lignes."""
        f = tk.Frame(parent, width=self.widths[col], height=self.row_h, bg=bg or P["surface"], highlightthickness=0)
        f.grid(row=row, column=col)
        f.pack_propagate(False)
        return f

    # ---------- défilement ----------
    def _xview(self, *args):
        self.body.xview(*args)
        self.hdr.xview(*args)

    def _xset(self, lo, hi):
        self.hsb.set(lo, hi)
        self.hdr.xview_moveto(lo)

    def reveal(self, w):
        """Fait défiler le tableau verticalement pour que la case `w` soit entièrement visible."""
        self.update_idletasks()
        top = self.body.winfo_rooty()
        bottom = top + self.body.winfo_height()
        y0 = w.winfo_rooty()
        y1 = y0 + w.winfo_height()
        total, first = max(1, self.bf.winfo_reqheight()), self.body.yview()[0]
        if y1 > bottom:
            self._yview("moveto", first + (y1 - bottom + 4) / total)
        elif y0 < top:
            self._yview("moveto", max(0.0, first - (top - y0 + 4) / total))

    def _yview(self, *args):
        """Défilement vertical : les deux volets (colonnes figées et autres) se déplacent toujours ensemble, de la même hauteur."""
        self.body.yview(*args)
        self._sync_y()

    def _yset(self, lo, hi):
        self.vsb.set(lo, hi)
        self._sync_y()

    def _sync_y(self):
        """Aligne verticalement le volet des colonnes figées sur l'autre, en pixels (et non en fraction) : les lignes ne se décalent jamais."""
        h = self._region_h
        if h > 0:
            top = self.body.canvasy(0)
            self.bodyL.yview_moveto(top / h)

    def _set_regions(self):
        # même hauteur de zone défilante pour les deux volets, quel que soit l'ordre dans lequel leurs mises en page se terminent
        self._region_h = h = max(self.bf.winfo_reqheight(), self.bfL.winfo_reqheight() if self.nfix else 0)
        self.body.configure(scrollregion=(0, 0, self.total_w - self.fix_w + self.head_extra, h))
        self.bodyL.configure(scrollregion=(0, 0, self.fix_w, h), width=max(1, self.fix_w))
        self._sync_y()

    # ---------- colonnes figées ----------
    def frozen_count(self):
        """Nombre de colonnes figées à gauche : les colonnes maintenues au début (clic droit sur un titre ; à défaut, le réglage des préférences).
        Aucune si elles occuperaient plus de la moitié de la largeur disponible (il ne resterait plus de place pour défiler)."""
        allowed = set(columns.pinned_keys(self.app.state["settings"], self.app.values["colonneFigee"]))
        n = 0
        for c in self.cols:
            if self.config_key(c) not in allowed:
                break
            n += 1
        avail = self.winfo_width()
        if avail <= 1:
            avail = self.winfo_toplevel().winfo_width()
        if n >= len(self.cols) or (avail > 1 and sum(self.widths[:n]) > avail * 0.5):
            return 0
        return n

    def _on_resize(self, e):
        if e.widget is self:
            if self._resize_job:
                self.after_cancel(self._resize_job)
            self._resize_job = self.after(250, self._resized)

    def _resized(self):
        self._resize_job = None
        if self.winfo_exists() and self.frozen_count() != self.nfix:
            self.build()

    def hparent(self, i):
        return self.hfL if i < self.nfix else self.hf

    def bparent(self, i):
        return self.bfL if i < self.nfix else self.bf

    def _pointer(self, e, entering):
        """Active la molette quand le pointeur entre dans le tableau, la désactive quand il en sort réellement
        (passer sur une case enfant génère aussi un « Leave » sur le tableau : on l'ignore)."""
        if not entering:
            try:
                under = self.winfo_containing(e.x_root, e.y_root)
            except (KeyError, tk.TclError):
                under = None
            if under is not None and str(under).startswith(str(self)):
                return
        root = self.winfo_toplevel()
        for ev in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            if entering:
                root.bind_all(ev, self._wheel)
            else:
                root.unbind_all(ev)

    def _wheel(self, e):
        delta = -1 if (e.num == 4 or e.delta > 0) else 1
        self.body.yview_scroll(delta * 2, "units")
        self._sync_y()

    # ---------- construction ----------
    def build(self):
        y = self.body.yview()[0]
        for w in self.hf.winfo_children() + self.bf.winfo_children() + self.hfL.winfo_children() + self.bfL.winfo_children():
            w.destroy()
        self.rows = []
        t, pre = self.app.t, self.per["prefix"]
        self.total_w = sum(self.widths)
        self.nfix = self.frozen_count()
        self.fix_w = sum(self.widths[:self.nfix])
        if self.nfix:
            self.hdrL.grid(row=0, column=0, sticky="nsew")
            self.bodyL.grid(row=1, column=0, sticky="nsew")
            self.sep.grid(row=0, column=1, rowspan=2, sticky="ns")
        else:
            for w in (self.hdrL, self.bodyL, self.sep):
                w.grid_remove()
        self.head_extra = 0
        self.hdr.delete("head")
        self.hdrL.delete("head")
        if self.titres == "inclines":
            self._slanted_head(pre, t)
        else:
            self._framed_head(pre, t)
        self.hdr.configure(height=self.head_h, scrollregion=(0, 0, self.total_w - self.fix_w + self.head_extra, self.head_h))
        self.hdrL.configure(height=self.head_h, width=max(1, self.fix_w), scrollregion=(0, 0, self.fix_w, self.head_h))
        q = exchange.norm(self.app.search.get())
        r = 0
        for s in self.cls["eleves"]:
            if q and q not in exchange.norm(f"{s['nom']} {s['prenom']} {s['infos']}"):
                continue
            self.rows.append(Row(self, s, r))
            r += 1
        if not self.rows:
            msg = "Aucun élève ne correspond à la recherche." if self.cls["eleves"] else "Aucun élève. Utilisez « Importer / ajouter des élèves… »."
            tk.Label(self.bf, text=msg, bg=P["surface"], fg=P["muted"], pady=30).grid(row=0, column=0, columnspan=len(self.cols), sticky="w", padx=20)
            r = 1
        self.footer = [self.cell(self.bparent(i), r, i, P["surface2"]) for i in range(len(self.cols))]
        tk.Label(self.footer[self.index["nom"]], text="Moy. classe" if self.mode == "compact" else "Moyenne de la classe",
                 bg=P["surface2"], fg=P["text"], font=self.bold).pack(side="left", padx=4)
        self.footer_labels = {}
        for col in self.cols:
            if col.kind in ("note", "xnote"):
                lab = tk.Label(self.footer[self.index[col.key]], bg=P["surface2"], fg=P["text"], font=self.bold)
                lab.pack(expand=True)
                self.footer_labels[col.key] = lab
        self.refresh_footer()
        self.update_idletasks()
        self._set_regions()
        self.body.yview_moveto(y)
        self._sync_y()

    # ---------- redimensionnement des colonnes ----------
    def _framed_head(self, pre, t):
        """En-tête classique : une case par colonne (pictogramme au-dessus du titre, ou pictogramme seul)."""
        heads = []
        head_font = self.head_font
        icons = self.app.values["pictogrammes"] == "oui"
        for i, col in enumerate(self.cols):
            title = col.title + (f" ({pre}{t})" if col.per_period else "")
            c = self.cell(self.hparent(i), 0, i, P["surface2"])
            text = title.upper()
            if self.iconic(col):  # pictogramme seul ; le titre complet s'affiche au survol
                lab = tk.Label(c, text=col.icon, bg=P["surface2"], fg=P["text"], font=self.icon_font)
                lab.pack(fill="both", expand=True)
                Tooltip(lab, title)
                Tooltip(c, title)
            else:
                fits = head_font.measure(text) <= self.widths[i] - 12
                if icons and col.icon and self.titres == "texte":  # le pictogramme est placé au-dessus du titre
                    tk.Label(c, text=col.icon, bg=P["surface2"], fg=P["text"], font=self.icon_font).pack(side="top", pady=(3, 0))
                lab = tk.Label(c, text=text, bg=P["surface2"], fg=P["muted"], font=head_font, justify="center", anchor="center",
                               wraplength=0 if fits else max(10, self.widths[i] - 10))  # titre centré, à la ligne s'il est trop long
                lab.pack(fill="both", expand=True, padx=2)
            for w in [c] + [x for x in c.winfo_children() if isinstance(x, tk.Label)]:
                self._bind_col_drag(w, i)
            if col.kind != "fiche":
                self._add_handle(c, i)
            heads.append(c)
        # hauteur de l'en-tête : celle du titre le plus haut (pictogramme + titre sur plusieurs lignes)
        self.head_h = max(self.row_h, max(sum(w.winfo_reqheight() for w in c.winfo_children() if isinstance(w, tk.Label)) for c in heads) + 8)
        for c in heads:
            c.configure(height=self.head_h)

    def _add_handle(self, cell, i):
        """Poignée sur le bord droit d'un titre : glisser pour élargir/rétrécir, double-clic pour la largeur par défaut."""
        handle = tk.Frame(cell, width=6, bg=P["surface2"], cursor="sb_h_double_arrow")
        handle.place(relx=1.0, x=-6, y=0, relheight=1.0)
        line = tk.Frame(handle, width=1, bg=P["border"])
        line.place(relx=1.0, x=-1, rely=0.2, relheight=0.6)
        for w in (handle, line):
            w.bind("<ButtonPress-1>", lambda e, i=i: self._drag_start(i, e))
            w.bind("<B1-Motion>", self._drag_move)
            w.bind("<ButtonRelease-1>", self._drag_end)
            w.bind("<Double-Button-1>", lambda e, i=i: self.reset_width(i))
        handle.bind("<Enter>", lambda e: handle.configure(bg=P["border"]))
        handle.bind("<Leave>", lambda e: handle.configure(bg=P["surface2"]))

    def _drag_start(self, i, e):
        self._drag = {"i": i, "x0": e.x_root, "w0": self.widths[i], "w": self.widths[i]}

    # ---------- réorganiser les colonnes : glisser un titre et le déposer entre deux colonnes ----------
    def config_key(self, col):
        """Clé de la colonne dans la configuration (les colonnes T1, T2, T3 forment un seul groupe : « notes »)."""
        return "notes" if col.kind == "note" else col.key

    def _bind_col_drag(self, widget, i):
        widget.bind("<Button-3>", lambda e, i=i: self.column_menu(i, e), add="+")
        widget.bind("<ButtonPress-1>", lambda e, i=i: self._col_press(e, i), add="+")
        widget.bind("<B1-Motion>", self._col_motion, add="+")
        widget.bind("<ButtonRelease-1>", self._col_release, add="+")

    # ---------- menu d'un titre de colonne (clic droit) ----------
    def column_texts(self, col):
        """Contenu de la colonne pour la période affichée : une valeur par élève, dans l'ordre de la classe (une ligne chacune)."""
        t, out = self.app.t, []
        titles = {m["id"]: m["titre"] for m in appreciation.bank(self.app.state["settings"])["mots"]}
        for s in self.cls["eleves"]:
            k = col.kind
            if k == "num":
                v = "" if s.get("numero") is None else str(s["numero"])
            elif k in ("nom", "prenom"):
                v = s[k]
            elif k == "infos":
                v = " · ".join(x.strip() for x in s["infos"].splitlines() if x.strip())
            elif k == "note":
                v = exchange.note_text(s["notes"][col.key[4:]])
            elif k == "xnote":
                v = exchange.note_text(model.extra_value(s, col.cfg, t))
            elif k in ("xtext", "xlist"):
                v = model.extra_value(s, col.cfg, t) or ""
            elif k == "xcheck":
                v = "oui" if model.extra_value(s, col.cfg, t) else ""
            elif k in COUNTER_KINDS:
                v = exchange.fmt_num(counter_state(self.app, col, s, t)[0])
            elif k == "grade":
                text, _, n = grade_state(self.app, col, s, t)
                v = text if n else ""
            elif k == "comment":
                v = s["comms"].get(str(t), "")
            elif k == "mots":
                v = "; ".join(titles.get(m, m) + (f" ×{n}" if n > 1 else "") for m, n in appreciation.keywords(s, t))
            else:
                v = ""
            out.append(" ".join(str(v).split()))
        return out

    def copy_column(self, col, with_names):
        """Copie la colonne dans le presse-papiers : une valeur par ligne (« Coller » les notes dans PRONOTE), ou « NOM Prénom ⇥ valeur »."""
        values = self.column_texts(col)
        if with_names:
            values = [f"{s['nom']} {s['prenom']}\t{v}" for s, v in zip(self.cls["eleves"], values)]
        self.clipboard_clear()
        self.clipboard_append("\r\n".join(values))
        self.update()
        self.app.status.set(f"Colonne « {col.title or col.key} » copiée : {len(values)} lignes" + (" avec les noms" if with_names else ""))

    def column_menu(self, i, e):
        col, settings = self.cols[i], self.app.state["settings"]
        key = self.config_key(col)
        pref = self.app.values["colonneFigee"]
        pinned = key in columns.pinned_keys(settings, pref)
        menu = tk.Menu(self, tearoff=0)
        if col.kind != "fiche":
            menu.add_command(label="Copier la colonne (une valeur par ligne)", command=lambda: self.copy_column(col, False))
            menu.add_command(label="Copier la colonne avec les noms des élèves", command=lambda: self.copy_column(col, True))
            menu.add_separator()
        menu.add_command(label="Ne plus maintenir au début du tableau" if pinned else "Maintenir au début du tableau (à gauche)",
                         command=lambda: self.pin_column(key, not pinned))
        if col.kind != "fiche":
            if key in self.icon_only:
                menu.add_command(label="Changer le pictogramme…", command=lambda: self.pick_icon(col, key))
                menu.add_command(label="Rétablir le titre", command=lambda: self.set_icon_only(key, False))
            else:
                menu.add_command(label="Remplacer le titre par un pictogramme…", command=lambda: self.pick_icon(col, key))
        menu.add_command(label="Cacher la colonne", state="disabled" if key in columns.ALWAYS_VISIBLE else "normal", command=lambda: self.hide_column(key))
        hidden = columns.hidden_columns(settings)
        if hidden:
            sub = tk.Menu(menu, tearoff=0)
            for hk, title in hidden:
                sub.add_command(label=title, command=lambda hk=hk: self.show_column(hk))
            menu.add_cascade(label="Réafficher une colonne cachée", menu=sub)
        menu.add_separator()
        menu.add_command(label="Largeur par défaut", command=lambda: self.reset_width(i))
        menu.add_command(label="Réglages des colonnes…", command=lambda: self.app.show_prefs())
        menu.tk_popup(e.x_root, e.y_root)

    def pin_column(self, key, on):
        settings, pref = self.app.state["settings"], self.app.values["colonneFigee"]
        (columns.pin if on else columns.unpin)(settings, key, pref)
        self.commit_columns()

    def hide_column(self, key):
        if columns.set_visible(self.app.state["settings"], key, False):
            self.commit_columns()

    def show_column(self, key):
        if columns.set_visible(self.app.state["settings"], key, True):
            self.commit_columns()

    def set_icon_only(self, key, on):
        columns.set_icon_only(self.app.state["settings"], key, on)
        self.commit_columns()

    def pick_icon(self, col, key):
        from .columns_dialog import EmojiPicker

        def chosen(emoji):
            settings = self.app.state["settings"]
            columns.set_emoji(settings, key, emoji)
            columns.set_icon_only(settings, key, bool(emoji))
            self.commit_columns()
        EmojiPicker(self.app, None, col.icon, chosen)

    def _col_press(self, e, i):
        self._cdrag = {"i": i, "x0": e.x_root, "on": False}

    def _col_at(self, x_root):
        """(colonne sous le pointeur, True si le pointeur est dans sa moitié droite) ; les colonnes figées et les autres sont deux zones."""
        n = len(self.cols)
        if self.nfix and x_root < self.hdr.winfo_rootx():
            x, start, stop = x_root - self.hdrL.winfo_rootx(), 0, self.nfix
        else:
            x, start, stop = self.hdr.canvasx(x_root - self.hdr.winfo_rootx()), self.nfix, n
        acc = 0
        for j in range(start, stop):
            w = self.widths[j]
            if x < acc + w or j == stop - 1:
                return j, x > acc + w / 2
            acc += w
        return start, False

    def _boundary_x(self, j, after):
        """Abscisse (dans ce tableau) du bord gauche ou droit de la colonne j."""
        if j < self.nfix:
            x = self.hdrL.winfo_rootx() + sum(self.widths[:j])
        else:
            x = self.hdr.winfo_rootx() + sum(self.widths[self.nfix:j]) - self.hdr.canvasx(0)
        return x + (self.widths[j] if after else 0) - self.winfo_rootx()

    def _col_motion(self, e):
        d = self._cdrag
        if not d or (not d["on"] and abs(e.x_root - d["x0"]) < 6):
            return
        d["on"] = True
        self.configure(cursor="fleur")
        j, after = self._col_at(e.x_root)
        self.guide.place(x=self._boundary_x(j, after), y=0, relheight=1.0)
        self.guide.lift()

    def _col_release(self, e):
        d, self._cdrag = self._cdrag, None
        self.configure(cursor="")
        self.guide.place_forget()
        if d and d["on"]:
            j, after = self._col_at(e.x_root)
            self.move_column(d["i"], j, after)

    def move_column(self, i, j, after):
        """Place la colonne affichée i avant (ou après) la colonne affichée j ; l'ordre est enregistré avec les données (comme « Monter / Descendre »)."""
        src, dst = self.config_key(self.cols[i]), self.config_key(self.cols[j])
        if src == dst:
            return
        settings = self.app.state["settings"]
        current = columns.order(settings, [c["id"] for c in columns.customs(settings)])
        order = [k for k in current if k != src]
        order.insert(order.index(dst) + (1 if after else 0), src)
        if order != current:
            columns.apply_move(settings, order, src, self.app.values["colonneFigee"])
            self.commit_columns()

    def commit_columns(self):
        """Enregistre un changement de configuration des colonnes (annulable) et reconstruit le tableau à la même position de défilement."""
        x, y = self.body.xview()[0], self.body.yview()[0]
        self.app.commit()
        self.app.render()  # nouvelle liste de colonnes : le tableau est reconstruit
        t = self.app.table
        if t is not None:
            t.update_idletasks()
            t._xview("moveto", x)
            t.body.yview_moveto(y)

    def _drag_move(self, e):
        if self._cdrag:
            return self._col_motion(e)
        d = self._drag
        if not d:
            return
        d["w"] = max(COLUMN_MIN, d["w0"] + e.x_root - d["x0"])
        i = d["i"]
        if i < self.nfix:
            x = sum(self.widths[:i]) + d["w"] + self.hdrL.winfo_x()
        else:
            x = sum(self.widths[self.nfix:i]) + d["w"] - self.hdr.canvasx(0) + self.hdr.winfo_x()
        self.guide.place(x=x, y=0, relheight=1.0)
        self.guide.lift()

    def _drag_end(self, e):
        if self._cdrag:
            return self._col_release(e)
        d, self._drag = self._drag, None
        self.guide.place_forget()
        if d and d["w"] != self.widths[d["i"]]:
            self.set_width(d["i"], d["w"])

    def set_width(self, i, width):
        if width != self.widths[i]:
            self.widths[i] = width
            self.app.prefs.set_width(self.mode, self.cols[i].key, width)
            self.build()

    def reset_width(self, i):
        self.widths[i] = self.defaults[i]
        self.app.prefs.forget_width(self.mode, self.cols[i].key)
        self.build()

    # ---------- mises à jour ----------
    def refresh_numbers(self):
        """Repeint les n° (ceux en double dans la classe sont surlignés en rouge)."""
        dups = model.duplicate_numbers(self.cls)
        for row in self.rows:
            row.paint_number(dups)

    def refresh_footer(self):
        t = str(self.app.t)
        for col in self.cols:
            lab = self.footer_labels.get(col.key)
            if lab is None:
                continue
            if col.kind == "note":
                vals = [s["notes"][col.key[4:]] for s in self.cls["eleves"] if exchange.is_number(s["notes"][col.key[4:]])]
            else:  # Abs, Disp et N.Not ne comptent pas dans la moyenne
                vals = [v for v in (model.extra_value(s, col.cfg, t) for s in self.cls["eleves"]) if exchange.is_number(v)]
            lab.configure(text=exchange.fmt_num(sum(vals) / len(vals)) if vals else "")

    def refresh_student(self, student):
        for row in self.rows:
            if row.s is student:
                row.refresh()


class Row:
    """Une ligne du tableau. Elle garde ses widgets pour mettre à jour compteurs et couleurs sans tout reconstruire.
    Chaque valeur se modifie en cliquant dessus (Entrée ou clic ailleurs valide, Échap annule)."""

    def __init__(self, table, s, r):
        self.table, self.s, self.app = table, s, table.app
        self.font, self.bold = table.font, table.bold
        self.bg = P["surface"] if r % 2 == 0 else P["zebra"]  # lignes alternées
        self.cells, self.height = [], table.row_h
        self.note_vars, self.xvars, self.seance, self.counters, self.checks, self.grades = {}, {}, [], {}, {}, {}
        self.texts = []  # zones de texte à hauteur variable : (colonne, widget)
        self.fields = {}  # champs de saisie par clé de colonne (notes, commentaires…) : Entrée passe au champ du dessous
        self.comm = self.num = self.name = self.prenom = self.infos = None  # restent None si la colonne est masquée
        self.mots = None  # pastilles des mots-clés (colonne « Mots-clés »)
        for i, col in enumerate(table.cols):
            parent = self._cell(r, i)
            getattr(self, "_build_" + col.kind)(col, parent, i)
        self.refresh()
        for col, box in self.texts:
            self.color_text(col, box)
        self.paint_number(model.duplicate_numbers(table.cls))

    def _cell(self, r, i):
        c = self.table.cell(self.table.bparent(i), r, i, self.bg)
        self.cells.append(c)
        return c

    def _editable(self, widget, command):
        """Clic sur la valeur (ou sur sa case) = modification sur place."""
        widget.configure(cursor="xterm")
        widget.bind("<Button-1>", lambda e: command())
        widget.master.bind("<Button-1>", lambda e: command())

    # ---------- construction des cases, selon le type de colonne ----------
    def _build_num(self, col, parent, i):
        self.num = tk.Label(parent, fg=P["muted"], bg=self.bg, font=self.font)
        self.num.pack(fill="both", expand=True)
        self._editable(self.num, self.edit_number)

    def _build_nom(self, col, parent, i):
        self.name = tk.Label(parent, text=self.s["nom"], font=self.bold, anchor="w", justify="left",
                             wraplength=max(10, self.table.widths[i] - 10), bg=self.bg, fg=P["text"])
        self.name.pack(fill="both", expand=True, padx=4)
        self._editable(self.name, lambda: self.edit_text(self.name, "nom"))

    def _build_prenom(self, col, parent, i):
        self.prenom = tk.Label(parent, text=self.s["prenom"], anchor="w", justify="left",
                               wraplength=max(10, self.table.widths[i] - 10), bg=self.bg, fg=P["text"], font=self.font)
        self.prenom.pack(fill="both", expand=True, padx=4)
        self._editable(self.prenom, lambda: self.edit_text(self.prenom, "prenom"))

    def _build_infos(self, col, parent, i):
        f = self.font
        self.infos = tk.Label(parent, anchor="w", justify="left", wraplength=max(10, self.table.widths[i] - 10),
                              font=(f[0], f[1] - 1), bg=self.bg, fg=P["text"])
        self.infos.pack(fill="x", expand=True, padx=3, pady=3)
        self._editable(self.infos, self.edit_infos)

    def _entry(self, parent, var, commit, key):
        e = ttk.Entry(parent, textvariable=var, justify="center", font=self.font, style="Cell.TEntry")
        e.pack(fill="x", expand=True, padx=2, pady=2)
        e.bind("<FocusOut>", lambda ev: commit())
        e.bind("<Return>", lambda ev: self.enter(key, commit))
        self.fields[key] = e
        return e

    def enter(self, key, commit):
        """Entrée : valide la saisie puis passe à la même colonne de la ligne affichée en dessous (le tableau défile au besoin)."""
        if commit() is False:  # saisie refusée (message affiché) : on reste sur place
            return "break"
        rows = self.table.rows
        i = rows.index(self)
        nxt = rows[i + 1].fields.get(key) if i + 1 < len(rows) else None
        if nxt is not None:
            self.table.reveal(nxt)
            nxt.focus_set()
            if isinstance(nxt, tk.Text):
                nxt.mark_set("insert", "end-1c")
            else:
                nxt.select_range(0, "end")
                nxt.icursor("end")
        return "break"

    def _build_note(self, col, parent, i):
        k = col.key[4:]
        v = self.s["notes"][k]
        var = tk.StringVar(value=exchange.note_text(v))
        self._entry(parent, var, lambda k=k: self.commit_note(k), col.key)
        self.note_vars[k] = var

    def _button(self, parent, text, command, side):
        ttk.Button(parent, text=text, style="Mini.TButton", command=command).pack(side=side, padx=1, pady=2)

    def _counter_cell(self, col, parent, total_label):
        """Boutons d'incrément : les négatifs à gauche du total, les positifs à droite (si tous du même signe : à gauche)."""
        incs = self.table.counter_labels(col)
        neg = [x for x in incs if x[0] < 0]
        pos = [x for x in incs if x[0] > 0]
        mixed = bool(neg and pos)
        for v, label in sorted(neg, key=lambda x: x[0]) if mixed else sorted(incs, key=lambda x: abs(x[0])):
            self._button(parent, label, lambda v=v: self.add(col.event, v), "left")
        if mixed:
            for v, label in sorted(pos, key=lambda x: -x[0]):
                self._button(parent, label, lambda v=v: self.add(col.event, v), "right")
        total_label.pack(side="left", fill="both", expand=True, padx=(2, 1), pady=2)

    def _build_seance(self, col, parent, i):
        total = tk.Label(parent, font=self.bold, fg=P["text"])
        self._counter_cell(col, parent, total)
        bucket = "plus" if col.key == "seancePlus" else "moins"
        self._editable(total, lambda total=total, bucket=bucket: self.edit_seance(total, bucket))
        self.seance.append(total)
        self.counters[col.key] = (parent, total)

    def _build_counter(self, col, parent, i):
        total = tk.Label(parent, font=self.bold, fg=P["text"])
        self._counter_cell(col, parent, total)
        self._editable(total, lambda total=total, col=col: self.edit_count(total, col.key))
        self.counters[col.key] = (parent, total)

    def _build_grade(self, col, parent, i):
        """« Noter ▾ » qui ouvre le menu des niveaux (colonne étroite ; réglage par défaut), ou un bouton par niveau (un clic = une note pour la séance)
        si les noms sont courts et que ce réglage est choisi, puis la note finale ; un clic sur la note finale propose d'annuler la dernière note
        ou d'ouvrir l'historique."""
        names = col.levels
        n = len(names)
        if self.table.use_buttons(col):
            for i, name in enumerate(names):
                ttk.Button(parent, text=name, style="Letter.Mini.TButton",
                           command=lambda v=n - i, col=col: self.add(col.event, v)).pack(side="left", padx=1, pady=2)
        else:
            btn = ttk.Button(parent, text="Noter ▾", style="Letter.Mini.TButton")
            btn.configure(command=lambda b=btn, col=col: self.level_menu(col, b))
            btn.pack(side="left", padx=1, pady=2)
        label = tk.Label(parent, font=self.bold, fg=P["text"], cursor="hand2")
        label.pack(side="left", fill="both", expand=True, padx=(2, 1), pady=2)
        label.bind("<Button-1>", lambda e, col=col: self.grade_menu(col, e))
        self.grades[col.key] = (parent, label)

    def _build_mots(self, col, parent, i):
        """Mots-clés notés pour l'appréciation : pastilles (clic = une fois de plus, clic droit = en retirer une) et « ＋ » pour en ajouter."""
        btn = ttk.Button(parent, text="＋", style="Mini.TButton", width=2, command=lambda: self.mots_menu(btn))
        btn.pack(side="right", padx=2)
        self.mots = tk.Frame(parent, bg=self.bg)
        self.mots.pack(side="left", fill="both", expand=True, padx=(3, 0))

    def _paint_mots(self):
        for w in self.mots.winfo_children():
            w.destroy()
        if not appreciation.keywords(self.s, self.app.t):
            return
        by_id = {m["id"]: m for m in appreciation.bank(self.app.state["settings"])["mots"]}
        tone = {"+": "ok", "-": "warn", "=": "surface2"}
        for k, n in appreciation.keywords(self.s, self.app.t):
            m = by_id.get(k, {"titre": k, "emoji": "", "ton": "="})
            text = (m["emoji"] or m["titre"][:3]) + (f"×{n}" if n > 1 else "")
            lab = tk.Label(self.mots, text=text, bg=P[tone[m["ton"]]], fg=P["text"], font=self.font, padx=3, cursor="hand2")
            lab.pack(side="left", padx=(0, 2), pady=3)
            lab.bind("<Button-1>", lambda e, k=k: self.mot_add(k))
            lab.bind("<Button-3>", lambda e, k=k: self.mot_remove(k))
            Tooltip(lab, f"{m['titre']} ×{n} — clic : une fois de plus · clic droit : en retirer une")

    def mots_menu(self, button):
        t = self.app.t
        bank = appreciation.bank(self.app.state["settings"])
        menu = tk.Menu(button, tearoff=0)
        for m in bank["mots"]:
            menu.add_command(label=f"{m['emoji']} {m['titre']}".strip(), command=lambda k=m["id"]: self.mot_add(k))
        noted = appreciation.keywords(self.s, t)
        if noted:
            menu.add_separator()
            titles = {m["id"]: m["titre"] for m in bank["mots"]}
            for k, n in noted:
                menu.add_command(label=f"Retirer une fois : {titles.get(k, k)} (×{n})", command=lambda k=k: self.mot_remove(k))
        menu.tk_popup(button.winfo_rootx(), button.winfo_rooty() + button.winfo_height())

    def mot_add(self, k):
        appreciation.add_keyword(self.s, k, self.app.t)
        self.app.commit()
        self._paint_mots()

    def mot_remove(self, k):
        if appreciation.remove_keyword(self.s, k, self.app.t):
            self.app.commit()
            self._paint_mots()

    def _build_xnote(self, col, parent, i):
        v = model.extra_value(self.s, col.cfg, self.app.t)
        var = tk.StringVar(value=exchange.note_text(v))
        self._entry(parent, var, lambda col=col: self.commit_xnote(col), col.key)
        self.xvars[col.key] = var

    def _text_box(self, col, parent, text, commit):
        """Zone de texte qui passe à la ligne ; la ligne du tableau grandit avec elle."""
        box = tk.Text(parent, font=self.font, wrap="word", height=1, padx=3, pady=2)
        box.pack(fill="both", expand=True, padx=2, pady=2)
        box.insert("1.0", text)
        box.bind("<KeyRelease>", lambda e: self._text_changed(col, box))
        box.bind("<FocusOut>", lambda e: commit())
        box.bind("<Return>", lambda e: self.enter(col.key, commit))  # une saisie tient sur un paragraphe : Entrée valide et descend
        self.fields[col.key] = box
        box.bind("<Tab>", lambda e: (e.widget.tk_focusNext().focus_set(), "break")[1])
        self.texts.append((col, box))
        return box

    def _text_changed(self, col, box):
        """Texte tapé ou collé : il s'affiche tout de suite ; la couleur et la hauteur de la ligne sont recalculées juste après, une seule fois
        même pour une rafale de frappes (la mise en page du tableau est la partie coûteuse)."""
        if getattr(box, "_fit_job", None):
            box.after_cancel(box._fit_job)

        def later():
            box._fit_job = None
            if box.winfo_exists():
                self.color_text(col, box)
                self.fit()
        box._fit_job = box.after(40, later)

    def _build_comment(self, col, parent, i):
        self.comm = self._text_box(col, parent, self.s["comms"][str(self.app.t)], self.commit_comment)

    def _build_xtext(self, col, parent, i):
        self._text_box(col, parent, model.extra_value(self.s, col.cfg, self.app.t) or "", lambda col=col: self.commit_xtext(col))

    def _build_xlist(self, col, parent, i):
        """Menu déroulant : une valeur parmi les choix définis dans la configuration de la colonne."""
        var = tk.StringVar(value=model.extra_value(self.s, col.cfg, self.app.t) or "")
        box = ttk.Combobox(parent, state="readonly", textvariable=var, values=[""] + list(col.cfg.get("choix", [])), font=self.font)
        box.pack(fill="x", expand=True, padx=2, pady=2)
        box.bind("<<ComboboxSelected>>", lambda e, col=col: (self.commit_xlist(col), box.selection_clear()))
        # la molette fait défiler le tableau (au lieu de changer, sans le vouloir, le choix du menu survolé)
        for ev in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            box.bind(ev, lambda e: (self.table._wheel(e), "break")[1])
        self.xvars[col.key] = var

    def _build_xcheck(self, col, parent, i):
        lab = tk.Label(parent, bg=self.bg, fg=P["text"], font=(self.font[0], self.font[1] + 3), cursor="hand2")
        lab.pack(fill="both", expand=True)
        lab.bind("<Button-1>", lambda e, col=col: self.toggle_check(col))
        self.checks[col.key] = lab

    def _build_fiche(self, col, parent, i):
        """En bout de ligne : un pictogramme (clic) qui ouvre la fiche de l'élève."""
        if self.app.values["pictogrammes"] == "oui":
            icon = tk.Label(parent, text=col.cfg.get("emoji") or "📝", bg=self.bg, fg=P["text"], cursor="hand2", font=self.table.icon_font)
            icon.pack(fill="both", expand=True)
            icon.bind("<Button-1>", lambda e: self.open())
            icon.bind("<Enter>", lambda e: icon.configure(bg=P["hover"]))
            icon.bind("<Leave>", lambda e: icon.configure(bg=self.bg))
        else:
            ttk.Button(parent, text="Fiche", style="Mini.TButton", command=self.open).pack(expand=True)

    # ---------- affichage ----------
    def color(self, level):
        """Couleur de fond d'un compteur selon son niveau d'alerte ('ok', 'warn', 'bad' ou '' = couleur de la ligne)."""
        return P[level] if level else self.bg

    def paint_number(self, dups):
        if self.num is None:
            return
        n = self.s.get("numero")
        dup = n in dups
        self.num.configure(text="" if n is None else str(n), bg=P["bad"] if dup else self.bg,
                           fg=P["bad_text"] if dup else P["muted"], font=(self.font[0], self.font[1], "bold") if dup else self.font)
        self.num.master.configure(bg=P["bad"] if dup else self.bg)

    def fit(self):
        """Hauteur de la ligne : celle du contenu le plus haut (noms, infos ou zones de texte à la ligne)."""
        tb = self.table
        need = tb.row_h
        for widget in (self.name, self.prenom, self.infos):
            if widget is not None:
                need = max(need, widget.winfo_reqheight() + 6)
        for col, box in self.texts:
            width = tb.widths[tb.index[col.key]]
            need = max(need, wrapped_lines(box.get("1.0", "end-1c"), tb.measure, max(10, width - 18), tb.word_widths) * tb.linespace + 12)
        if need != self.height:
            self.height = need
            for c in self.cells:
                c.configure(height=need)

    def refresh(self):
        s, t, v = self.s, self.app.t, self.app.values
        if self.infos is not None:
            infos = " · ".join(x.strip() for x in s["infos"].splitlines() if x.strip())
            self.infos.configure(text=infos, bg=P["bad"] if infos else self.bg, fg=P["text"])
            self.infos.master.configure(bg=self.bg)
        for col in self.table.cols:
            if col.kind in COUNTER_KINDS:
                value, level = counter_state(self.app, col, s, t)
                self._paint_counter(col, value, level)
            elif col.kind == "grade":
                text, level, n = grade_state(self.app, col, s, t)
                cell, label = self.grades[col.key]
                color = self.color(level)
                cell.configure(bg=color)
                label.configure(text=text, bg=color, fg=P["text"] if n else P["muted"], font=self.bold if n else self.font)
            elif col.kind == "xcheck":
                done = bool(model.extra_value(s, col.cfg, t))
                self.checks[col.key].configure(text="☑" if done else "☐", bg=P["ok"] if done else self.bg)
        if self.mots is not None:
            self._paint_mots()
        self.fit()

    def _paint_counter(self, col, value, level):
        cell, label = self.counters[col.key]
        color = self.color(level)
        cell.configure(bg=color)
        label.configure(text=exchange.fmt_num(value), bg=color)

    def color_text(self, col, box):
        if col.kind != "comment":
            return
        v = self.app.values
        level = appreciation.length_level(len(box.get("1.0", "end-1c")), v["appreciationMax"], v["appreciationLimite"])
        box.configure(bg=P[level] if level else P["surface"], fg=P[level + "_text"] if level else P["text"])

    # ---------- modification sur place ----------
    def _inline(self, widget, text, commit, multiline=False):
        """Remplace la valeur affichée par un champ de saisie ; Entrée ou clic ailleurs valide, Échap annule."""
        cell = widget.master
        if getattr(cell, "_editing", False):
            return
        cell._editing = True
        if multiline:
            box = tk.Text(cell, font=self.font, wrap="word", height=1, padx=3, pady=2)
            box.insert("1.0", text)
            get = lambda: box.get("1.0", "end-1c")
        else:
            box = tk.Entry(cell, font=self.font, justify="left")
            box.insert(0, text)
            box.select_range(0, "end")
            get = box.get
        box.place(x=1, y=1, relwidth=1.0, width=-2, relheight=1.0, height=-2)
        box.focus_set()
        state = {"done": False}

        def finish(save):
            if state["done"]:
                return
            state["done"] = True
            value = get()
            cell._editing = False
            box.destroy()
            if save:
                commit(value)

        box.bind("<Return>", lambda e: (finish(True), "break")[1])
        box.bind("<Escape>", lambda e: (finish(False), "break")[1])
        box.bind("<FocusOut>", lambda e: finish(True))
        if multiline:
            box.bind("<Shift-Return>", lambda e: None)  # Maj+Entrée : retour à la ligne dans les infos

    def _warn(self, message):
        messagebox.showwarning("Valeur invalide", message, parent=self.app.root)

    def edit_text(self, widget, key):
        def commit(value):
            value = " ".join(value.split())
            if key == "nom" and not value:
                return self._warn("Le nom ne peut pas être vide.")
            if value != self.s[key]:
                self.s[key] = value
                model.sort_students(self.table.cls)
                self.app.commit()
                self.app.close_student_window()
                self.table.after_idle(self.table.build)  # l'ordre alphabétique peut changer
        self._inline(widget, self.s[key], commit)

    def edit_infos(self):
        def commit(value):
            value = value.strip()
            if value != self.s["infos"]:
                self.s["infos"] = value
                self.after_change()
        self._inline(self.infos, self.s["infos"], commit, multiline=True)

    def edit_number(self):
        def commit(value):
            try:
                n = int(value.strip())
                if n < 0:
                    raise ValueError
            except ValueError:
                return self._warn("Le n° doit être un nombre entier positif.")
            if n == self.s.get("numero"):
                return
            others = [e for e in self.table.cls["eleves"] if e is not self.s and e.get("numero") == n]
            if others:
                who = ", ".join(f"{e['nom']} {e['prenom']}" for e in others)
                if not messagebox.askyesno("N° déjà attribué", f"Le n° {n} est déjà attribué dans cette classe à : {who}.\n\n"
                                           "Garder ce doublon ? (les n° en double sont surlignés en rouge)", icon="warning", default="no", parent=self.app.root):
                    return
            self.s["numero"] = n
            self.app.commit()
            self.table.refresh_numbers()
        self._inline(self.num, str(self.s.get("numero") or ""), commit)

    def edit_seance(self, label, bucket):
        def commit(value):
            try:
                target = abs(float(value.strip().replace(",", ".")))
            except ValueError:
                return self._warn("Entrez un nombre (par exemple 2,5).")
            model.set_seance_total(self.s, self.app.t, bucket, target)
            self.after_change()
        plus, moins = model.seance(self.s, self.app.t)
        self._inline(label, exchange.fmt_num(plus if bucket == "plus" else abs(moins)), commit)

    def edit_count(self, label, key):
        col = self.table.cols[self.table.index[key]]

        def commit(value):
            try:
                target = float(value.strip().replace(",", "."))
                if target < 0 and key in ("travail", "oubli"):
                    raise ValueError
            except ValueError:
                return self._warn("Entrez un nombre positif ou nul." if key in ("travail", "oubli") else "Entrez un nombre (par exemple 2,5).")
            model.set_total(self.s, col.event, self.app.t, target)
            self.after_change()
        self._inline(label, exchange.fmt_num(model.total(self.s, col.event, self.app.t)), commit)

    # ---------- actions ----------
    def open(self):
        from .dialogs import StudentWindow
        StudentWindow(self.app, self.table.cls, self.s)

    def add(self, event, value):
        model.add_event(self.s, event, self.app.t, value)
        self.after_change()

    def level_menu(self, col, button):
        """Menu des niveaux d'une colonne dont les noms sont trop longs pour avoir chacun son bouton."""
        names = col.levels
        menu = tk.Menu(self.table, tearoff=0)
        for i, name in enumerate(names):
            menu.add_command(label=name, command=lambda v=len(names) - i: self.add(col.event, v))
        menu.tk_popup(button.winfo_rootx(), button.winfo_rooty() + button.winfo_height())

    def grade_menu(self, col, e):
        """Menu de la note finale : règle de calcul, notes prises en compte, annuler la dernière note, historique (fiche de l'élève)."""
        g = columns.grade_cfg(col.cfg)
        names, t = g["niveaux"], self.app.t
        used = model.grade_events(self.s, col.event, t, g["regle"], g["x"])
        menu = tk.Menu(self.table, tearoff=0)
        menu.add_command(label=columns.rule_label(g["regle"], g["x"], self.app.per["word"]), state="disabled")
        if used:
            letters = [model.grade_letter(x["v"], names) for x in used]
            shown = ("… " if len(letters) > 10 else "") + " · ".join(letters[-10:])
            mean = grade_mean_of(col, self.s, t)
            menu.add_command(label=f"{len(letters)} note(s) prise(s) en compte : {shown}", state="disabled")
            menu.add_command(label=f"Moyenne : {model.grade_text(mean, names)} ({exchange.fmt_num(mean)} sur {len(names)})", state="disabled")
        else:
            menu.add_command(label="Aucune note prise en compte", state="disabled")
        period = model.grade_events(self.s, col.event, t)
        if period:
            last = period[-1]
            menu.add_command(label=f"Annuler la dernière note ({model.grade_letter(last['v'], names)} du {model.event_datetime(last):%d/%m})",
                             command=lambda: self.remove_last_grade(col))
        menu.add_separator()
        menu.add_command(label="Historique des notes (fiche de l'élève)…", command=self.open)
        menu.tk_popup(e.x_root, e.y_root)

    def remove_last_grade(self, col):
        model.remove_last(self.s, col.event, self.app.t)
        self.after_change()

    def after_change(self):
        self.app.commit()
        self.refresh()
        self._refresh_window()

    def _refresh_window(self):
        w = self.app.student_window
        if w is not None and w.winfo_exists() and w.s is self.s:
            w.refresh()

    def commit_note(self, k):
        var, old = self.note_vars[k], self.s["notes"][k]
        sc = self.table.scale
        try:
            value = parse_grade(var.get(), sc)
        except ValueError:
            messagebox.showwarning("Note invalide", f"Entrez un nombre entre 0 et {exchange.fmt_num(sc)}, ou a (absent), n (non noté), d (dispensé).",
                                   parent=self.app.root)
            var.set(exchange.note_text(old))
            return False
        if value != old:
            self.s["notes"][k] = value
            self.app.commit()
            self.table.refresh_footer()
            self._refresh_window()
        var.set(exchange.note_text(value))

    def commit_xnote(self, col):
        var, old = self.xvars[col.key], model.extra_value(self.s, col.cfg, self.app.t)
        maxi = col.cfg.get("echelle", 10)
        try:
            value = parse_grade(var.get(), maxi)
        except ValueError:
            messagebox.showwarning("Note invalide", f"Entrez un nombre entre 0 et {exchange.fmt_num(maxi)}, ou a (absent), n (non noté), d (dispensé).",
                                   parent=self.app.root)
            var.set(exchange.note_text(old))
            return False
        if value != old:
            model.set_extra(self.s, col.key, self.app.t, value)
            self.app.commit()
            self.table.refresh_footer()
        var.set(exchange.note_text(value))

    def commit_comment(self):
        text, t = " ".join(self.comm.get("1.0", "end-1c").split()), str(self.app.t)
        if text != self.s["comms"][t]:
            self.s["comms"][t] = text
            self.app.commit()

    def commit_xlist(self, col):
        value = self.xvars[col.key].get() or None
        if value != model.extra_value(self.s, col.cfg, self.app.t):
            model.set_extra(self.s, col.key, self.app.t, value)
            self.app.commit()
            self._refresh_window()

    def commit_xtext(self, col):
        box = next(b for c, b in self.texts if c is col)
        text = " ".join(box.get("1.0", "end-1c").split())
        if text != (model.extra_value(self.s, col.cfg, self.app.t) or ""):
            model.set_extra(self.s, col.key, self.app.t, text)
            self.app.commit()

    def toggle_check(self, col):
        model.set_extra(self.s, col.key, self.app.t, None if model.extra_value(self.s, col.cfg, self.app.t) else True)
        self.after_change()
