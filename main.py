import tkinter as tk
from tkinter import messagebox
import random
import json
import os
import sys

def get_save_dir():
    if getattr(sys, "frozen", False):
        exe_dir = os.path.dirname(sys.executable)
    else:
        exe_dir = os.path.dirname(os.path.abspath(__file__))
    test_file = os.path.join(exe_dir, ".write_test")
    try:
        with open(test_file, "w") as f:
            f.write("x")
        os.remove(test_file)
        return exe_dir
    except Exception:
        user_dir = os.path.join(os.path.expanduser("~"), ".magyar_kartyajatekok")
        os.makedirs(user_dir, exist_ok=True)
        return user_dir

SAVE_FILE = os.path.join(get_save_dir(), "save.json")

def on_close():
    save_data()
    root.destroy()

def get_save_data():
    global _SAVE_CACHE
    if _SAVE_CACHE is not None:
        return _SAVE_CACHE
    d = default_save()
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            d["chips"] = data.get("chips", 100)
            if "window_size" in data and isinstance(data["window_size"], dict):
                d["window_size"] = {
                    "width":  data["window_size"].get("width", 950),
                    "height": data["window_size"].get("height", 720),
                }
            if "stats" in data:
                for k in d["stats"]:
                    if k in data["stats"]:
                        d["stats"][k] = data["stats"][k]
        except Exception:
            pass
    _SAVE_CACHE = d
    save_data()   # ← ÚJ: első indításkor létrehozza
    return d

# A __main__ blokkban:

RANKS = ["7", "8", "9", "10", "J", "Q", "K", "A"]
SUITS = ["♠", "♥", "♦", "♣"]

SIZES = {"kicsi": (800, 650), "kozepes": (950, 720),
         "nagy": (1150, 850), "extra": (1350, 1000)}
SIZE_LABELS = {"kicsi": "Kicsi", "kozepes": "Közepes",
               "nagy": "Nagy", "extra": "Extra nagy"}

CARD_SUM_VALUES = {"7": 7, "8": 8, "9": 9, "10": 10,
                   "J": 11, "Q": 12, "K": 13, "A": 14}

def card_sum(hand):
    return sum(CARD_SUM_VALUES[c.rank] for c in hand)

# ============================================================
# SKÁLA
# ============================================================
_UI_SCALE = 1.0
_PRE_FS_GEOM = None

def _calc_scale(w, h):
    return max(0.75, min(1.8, min(w / 950, h / 720)))

def sc(v):
    return max(1, int(v * _UI_SCALE))

def fnt(size, bold=False):
    sz = max(8, int(size * _UI_SCALE))
    return ("Segoe UI", sz, "bold") if bold else ("Segoe UI", sz)

# ============================================================
# MENTÉS
# ============================================================
def default_save():
    return {
        "chips": 100,
        "window_size": {"width": 950, "height": 720},
        "stats": {
            "21": {"wins": 0, "losses": 0, "draws": 0},
            "zsir": {"wins": 0, "losses": 0, "draws": 0},
            "snapszer": {"wins": 0, "losses": 0, "draws": 0},
            "ulti": {"wins": 0, "losses": 0, "draws": 0},
            "pirospiros": {"wins": 0, "losses": 0, "draws": 0},
        }
    }

_SAVE_CACHE = None


def save_data():
    if _SAVE_CACHE is not None:
        try:
            with open(SAVE_FILE, "w", encoding="utf-8") as f:
                json.dump(_SAVE_CACHE, f, indent=2, ensure_ascii=False)
        except Exception:
            pass

def get_current_size():
    ws = get_save_data().get("window_size", {})
    return ws.get("width", 950), ws.get("height", 720)

def save_size(w, h):
    get_save_data()["window_size"] = {"width": int(w), "height": int(h)}
    save_data()

def update_result(game_key, result, bet):
    data = get_save_data()
    if result == "win":
        data["chips"] += bet
        data["stats"][game_key]["wins"] += 1
    elif result == "lose":
        data["chips"] = max(0, data["chips"] - bet)
        data["stats"][game_key]["losses"] += 1
    else:
        data["stats"][game_key]["draws"] += 1
    save_data()

# ============================================================
# NÉZET-KÖVETÉS + ÚJRAÉPÍTÉS
# ============================================================
_CURRENT_VIEW = None

def _set_current_view(instance):
    global _CURRENT_VIEW
    _CURRENT_VIEW = instance

def rebuild_view(root):
    """Újraépíti az aktuális nézetet az aktuális skálával. Megőrzi a játék állását."""
    view = _CURRENT_VIEW
    if view is None:
        return
    cls = type(view)
    if cls.__name__ == "MainMenu":
        view.frame.destroy()
        MainMenu(root)
        return
    # Játék: state mentés → törlés → új példány _state-tel
    if hasattr(view, "get_state") and hasattr(view, "_restore"):
        state = view.get_state()
        view.frame.destroy()
        cls(root, _state=state)
    elif hasattr(view, "render"):
        view.render()

def toggle_fullscreen(root):
    global _PRE_FS_GEOM, _UI_SCALE
    is_fs = bool(root.attributes("-fullscreen"))
    if not is_fs:
        try:
            _PRE_FS_GEOM = root.geometry()
        except Exception:
            _PRE_FS_GEOM = None
        root.attributes("-fullscreen", True)
    else:
        root.attributes("-fullscreen", False)
        if _PRE_FS_GEOM:
            root.geometry(_PRE_FS_GEOM)
    root.update_idletasks()
    try:
        w, h = root.winfo_width(), root.winfo_height()
        _UI_SCALE = _calc_scale(w, h)
    except Exception:
        pass
    rebuild_view(root)

# ============================================================
# LEÍRÁSOK
# ============================================================
DESCRIPTIONS = {
    "21": (
        "🎯 21 (Huszonegy) – Leírás",
        """Cél: minél közelebb kerülj a 21-hez, de NE lépd túl!

LÉPÉSEK
1. Kapsz 2 lapot, az osztó is kap 2-t (ebből 1 látszik, 1 takarva).
2. Kattints a „🃏 Kérek" gombra új lapért.
3. Ha elég, kattints a „✋ Megállok" gombra.

SZABÁLYOK
• Ha a lapjaid értéke > 21 → bust, azonnal vesztettél.
• Megállás után az osztó addig húz, amíg el nem éri a 17-et.
• A nyertes: akinek nagyobb az értéke, de ≤ 21.
• Ha az osztó túllép (> 21), te nyertél.
• Egyenlőség esetén döntetlen.

LAPÉRTÉKEK
• 7–10 → 7–10 pont
• J = 2, Q = 3, K = 4
• A = 11 (vagy 1, ha ezzel ≤ 21 maradsz)

KÁRTYAÖSSZEG
• A „Kártyaösszeg" a kezed lapjainak face-value összege:
  7=7, 8=8 … J=11, Q=12, K=13, A=14
• Csak tájékoztató adat, nem számít bele a pontozásba."""
    ),
    "zsir": (
        "🎴 Zsír – Leírás",
        """Cél: minél több kombinációt gyűjteni 5 lapból, 2 csere segítségével.

LÉPÉSEK
1. Kapsz 5 lapot. Az ellenfél is kap 5-öt (takarva).
2. Kattints a kidobandó lapokra (arany keret jelzi).
3. Kattints a „🔄 Csere" gombra → új lapokat kapsz.
4. Összesen 2 cseréd van.
5. Ha kész vagy, kattints a „✋ Megállok" gombra.

KOMBINÁCIÓK
• Pár (2 egyforma) → 1 pont
• Hármas (3 egyforma) → 3 pont
• Négyes (4 egyforma) → 5 pont (ZSÍR!)
• Ötös (5 egyforma) → 10 pont (ÓRIÁS ZSÍR!)

NYERÉS
• A nagyobb pontszám nyer.
• Az ellenfél is cserél (max 2-t) a jobb kombinációért.
• Egyenlő pontszám → döntetlen.

KÁRTYAÖSSZEG
• Face-value összeg – tájékoztató adat."""
    ),
    "snapszer": (
        "🃏 Snapszer – Leírás",
        """Cél: több pontot gyűjteni 4 ütésből az osztó ellen.

LÉPÉSEK
1. Kapsz 4 lapot (az osztó is kap 4-et, takarva).
2. Te kezdesz – válassz egy lapot a kezedből.
3. Az osztó válaszol.
4. Aki nyeri az ütést, az kezdi a következőt.
5. 4 ütés után hirdetünk győztest.

SZABÁLYOK
• Kövesd a színt, ha tudod! (ha van azonos színű lapod, azt KELL játszanod)
• Ha nincs színed, bármit játszhatsz.
• A legmagasabb lap nyeri az ütést (ha nem volt tromf).

LAPÉRTÉKEK
• A = 11 pont (és a legerősebb ütésre!)
• 10 = 10 pont (második legerősebb)
• K = 4 pont, Q = 3 pont, J = 2 pont
• 9, 8, 7 = 0 pont

ÜTÉS-SORREND (alacsonytól erősebb felé)
7 < 8 < 9 < J < Q < K < 10 < A

NYERÉS
• Több pont a 4 ütés után nyer."""
    ),
    "ulti": (
        "🎪 Ulti (egyszerűsített) – Leírás",
        """Cél: több ütést nyerni, mint az osztó (5 ütésből).

LÉPÉSEK
1. Kapsz 5 lapot (az osztó is kap 5-öt).
2. Válassz tromf színt (♠ ♥ ♦ ♣) a játék elején.
3. Te kezdesz – válassz egy lapot.
4. Az osztó válaszol.
5. Aki nyeri az ütést, az kezdi a következőt.

SZABÁLYOK
• Kövesd a színt, ha tudod!
• Tromf üti a nem-tromfot.
• Ha nincs tromf: a legmagasabb szín nyer.
• Ha van tromf: a legmagasabb tromf nyer.

ÜTÉS-SORREND
7 < 8 < 9 < J < Q < K < 10 < A

NYERÉS
• Több ütés nyer (5 ütésből ≥ 3 kell a győzelemhez).

MEGJEGYZÉS
• Egyszerűsített verzió: nincs licit, nincs bemondás.
• A teljes Ulti sokkal összetettebb – ez egy gyors, szórakoztató változat."""
    ),
    "pirospiros": (
        "🔴 Piros-piros – Leírás",
        """Cél: elérni a 15 pontot, majd megállni – de ne légy túl mohó!

LÉPÉSEK
1. Kattints a „🃏 Húzás" gombra új lapért.
2. Addig húzol, amíg elég (vagy túl sok).
3. Kattints a „✋ Megállok" gombra → vége.

PONTOZÁS
• 🔴 Piros (♥ ♦): +érték
  7=7, 8=8, 9=9, 10=10, J=11, Q=12, K=13, A=14
• ⚫ Fekete (♠ ♣): -10 pont
• A pontszám nem mehet 0 alá (megáll 0-n).

NYERÉS
• Ha ≥ 15 pont és megállsz → 🎉 NYERTÉL!
• Ha < 15 pont és megállsz → 😢 VESZTETTÉL!

KÁRTYAÖSSZEG
• Face-value összeg – tájékoztató adat.
• A piros/fehér lapok számítanak a pontozásba, nem az összeg.

TIPP
• Ne légy mohó! Ha 14 pontnál vagy, egy fekete lap -10-et ér.
• A pakli 32 lapos: 16 piros, 16 fekete."""
    ),
}

def show_description_dialog(root, key):
    title, text = DESCRIPTIONS[key]
    win = tk.Toplevel(root)
    win.title(title)
    win.geometry(f"{max(720, sc(720))}x{max(620, sc(620))}")
    win.configure(bg="#1a252f")
    win.transient(root)
    win.grab_set()

    tk.Label(win, text=title, font=fnt(18, True),
             bg="#1a252f", fg="#f1c40f").pack(pady=sc(10))

    frame = tk.Frame(win, bg="#2c3e50")
    frame.pack(fill="both", expand=True, padx=sc(20), pady=sc(10))

    scrollbar = tk.Scrollbar(frame)
    scrollbar.pack(side="right", fill="y")

    txt = tk.Text(frame, wrap="word", font=fnt(11),
                  bg="#2c3e50", fg="#ecf0f1", relief="flat",
                  padx=sc(14), pady=sc(14),
                  yscrollcommand=scrollbar.set, spacing1=2, spacing3=2)
    txt.insert("1.0", text)
    txt.config(state="disabled")
    txt.pack(side="left", fill="both", expand=True)
    scrollbar.config(command=txt.yview)

    make_button(win, "Bezárás", win.destroy, "#c0392b",
                font_size=12).pack(pady=sc(10), padx=sc(40),
                                   fill="x", ipady=sc(4))

# ============================================================
# KÁRTYA
# ============================================================
class Card:
    __slots__ = ("rank", "suit")
    def __init__(self, rank, suit):
        self.rank = rank
        self.suit = suit
    def __str__(self):
        return f"{self.rank}{self.suit}"
    def is_red(self):
        return self.suit in ("♥", "♦")

def create_deck():
    deck = [Card(r, s) for r in RANKS for s in SUITS]
    random.shuffle(deck)
    return deck

def draw_card_canvas(parent, card=None, face_down=False, selected=False, bg="#1a252f"):
    w, h = sc(80), sc(112)
    shadow = max(2, sc(4))
    cw, ch = w - shadow, h - shadow
    c = tk.Canvas(parent, width=w, height=h, bg=bg, highlightthickness=0)
    c.create_rectangle(shadow, shadow, w - 1, h - 1,
                       fill="#000000", outline="", stipple="gray50")
    border = "#f39c12" if selected else "#34495e"
    bw = max(2, sc(3)) if selected else max(1, sc(2))
    c.create_rectangle(0, 0, cw, ch, fill="white", outline=border, width=bw)
    if face_down or card is None:
        inset = sc(7)
        c.create_rectangle(inset, inset, cw - inset, ch - inset,
                           fill="#2c3e50", outline="#1a252f")
        inner = inset + max(2, sc(3))
        c.create_rectangle(inner, inner, cw - inner, ch - inner,
                           fill="", outline="#f1c40f", width=max(1, sc(1)))
        cx, cy = cw // 2, ch // 2
        d = sc(14)
        c.create_polygon(cx, cy - d, cx + d, cy, cx, cy + d, cx - d, cy,
                         fill="#f1c40f", outline="#b8860b")
        d2 = sc(6)
        c.create_polygon(cx, cy - d2, cx + d2, cy, cx, cy + d2, cx - d2, cy,
                         fill="#2c3e50", outline="")
    else:
        color = "#c0392b" if card.is_red() else "#2c3e50"
        c.create_text(sc(9), sc(6), text=card.rank,
                      font=("Arial", sc(14), "bold"), fill=color, anchor="nw")
        c.create_text(sc(9), sc(24), text=card.suit,
                      font=("Arial", sc(11)), fill=color, anchor="nw")
        c.create_text(cw // 2, ch // 2 + sc(2), text=card.suit,
                      font=("Arial", sc(34)), fill=color)
        c.create_text(cw - sc(9), ch - sc(6), text=card.rank,
                      font=("Arial", sc(14), "bold"), fill=color, anchor="se")
    return c

def make_button(parent, text, command, bg="#3498db", fg="white",
                width=None, font_size=12):
    b = tk.Button(parent, text=text, command=command, font=fnt(font_size),
                  bg=bg, fg=fg, activebackground="#2980b9",
                  activeforeground="white", relief="flat", bd=0,
                  cursor="hand2", padx=sc(14), pady=sc(5))
    if width:
        b.config(width=width)
    return b

# ============================================================
# 21
# ============================================================
VALUES_21 = {"7": 7, "8": 8, "9": 9, "10": 10, "J": 2, "Q": 3, "K": 4, "A": 11}

def hand_value_21(hand):
    total, aces = 0, 0
    for c in hand:
        if c.rank == "A":
            aces += 1
            total += 11
        else:
            total += VALUES_21[c.rank]
    while total > 21 and aces > 0:
        total -= 10
        aces -= 1
    return total

class Game21:
    def __init__(self, root, _state=None):
        self.root = root
        self.bet = 10
        self.frame = tk.Frame(root, bg="#1a472a")
        self.frame.pack(fill="both", expand=True)

        top = tk.Frame(self.frame, bg="#1a472a")
        top.pack(fill="x", padx=sc(20), pady=sc(10))
        tk.Label(top, text="🎯 21 (Huszonegy)", font=fnt(22, True),
                 bg="#1a472a", fg="white").pack(side="left")
        self.chips_label = tk.Label(top, text="", font=fnt(14, True),
                                    bg="#1a472a", fg="#f1c40f")
        self.chips_label.pack(side="right")
        self.update_chips()

        tk.Label(self.frame, text="Osztó", font=fnt(11),
                 bg="#1a472a", fg="#95a5a6").pack()
        self.dealer_frame = tk.Frame(self.frame, bg="#1a472a")
        self.dealer_frame.pack(pady=sc(5))
        self.dealer_info = tk.Label(self.frame, text="", font=fnt(11, True),
                                    bg="#1a472a", fg="#f1c40f")
        self.dealer_info.pack()

        tk.Label(self.frame, text="Játékos", font=fnt(11),
                 bg="#1a472a", fg="#95a5a6").pack(pady=(sc(10), 0))
        self.player_frame = tk.Frame(self.frame, bg="#1a472a")
        self.player_frame.pack(pady=sc(5))
        self.player_info = tk.Label(self.frame, text="", font=fnt(11, True),
                                    bg="#1a472a", fg="#f1c40f")
        self.player_info.pack()

        self.info_label = tk.Label(self.frame, text="", font=fnt(14),
                                   bg="#1a472a", fg="#f1c40f", wraplength=sc(700))
        self.info_label.pack(pady=sc(15))

        bf = tk.Frame(self.frame, bg="#1a472a")
        bf.pack(pady=sc(10))
        self.hit_btn = make_button(bf, "🃏 Kérek", self.hit, "#27ae60", width=12)
        self.hit_btn.pack(side="left", padx=sc(5))
        self.stand_btn = make_button(bf, "✋ Megállok", self.stand, "#e67e22", width=12)
        self.stand_btn.pack(side="left", padx=sc(5))
        make_button(bf, "🔄 Új", self.new_game, "#3498db", width=12).pack(side="left", padx=sc(5))

        bb = tk.Frame(self.frame, bg="#1a472a")
        bb.pack(pady=sc(10))
        make_button(bb, "← Vissza", self.go_back, "#2c3e50", font_size=10).pack(side="left", padx=sc(3))
        make_button(bb, "❓ Leírás", lambda: show_description_dialog(self.root, "21"),
                    "#16a085", font_size=10).pack(side="left", padx=sc(3))
        make_button(bb, "⛶", lambda: toggle_fullscreen(self.root),
                    "#2c3e50", font_size=10).pack(side="left", padx=sc(3))

        if _state is not None:
            self._restore(_state)
        else:
            self.new_game()
        _set_current_view(self)

    def get_state(self):
        return {
            'deck': self.deck, 'player': self.player, 'dealer': self.dealer,
            'result': self.result, 'info_text': self.info_label.cget('text'),
        }

    def _restore(self, state):
        self.deck = state['deck']
        self.player = state['player']
        self.dealer = state['dealer']
        self.result = state['result']
        self.info_label.config(text=state['info_text'])
        if self.result is not None:
            self.hit_btn.config(state="disabled")
            self.stand_btn.config(state="disabled")
        self.render(show_dealer=(self.result is not None))

    def update_chips(self):
        self.chips_label.config(text=f"💰 {get_save_data()['chips']}")

    def new_game(self):
        self.deck = create_deck()
        self.player = [self.deck.pop(), self.deck.pop()]
        self.dealer = [self.deck.pop(), self.deck.pop()]
        self.hit_btn.config(state="normal")
        self.stand_btn.config(state="normal")
        self.result = None
        self.info_label.config(text="")
        self.render()
        if hand_value_21(self.player) == 21:
            self.info_label.config(text="🎉 21! Blackjack – nyertél!")
            self.result = "win"
            self.finish()

    def render(self, show_dealer=False):
        for w in self.dealer_frame.winfo_children():
            w.destroy()
        for w in self.player_frame.winfo_children():
            w.destroy()
        if show_dealer:
            for c in self.dealer:
                draw_card_canvas(self.dealer_frame, c).pack(side="left", padx=sc(3))
            self.dealer_info.config(
                text=f"Érték: {hand_value_21(self.dealer)}  |  "
                     f"Összeg: {card_sum(self.dealer)}")
        else:
            draw_card_canvas(self.dealer_frame, self.dealer[0]).pack(side="left", padx=sc(3))
            draw_card_canvas(self.dealer_frame, None, face_down=True).pack(side="left", padx=sc(3))
            self.dealer_info.config(text="Érték: ?")
        for c in self.player:
            draw_card_canvas(self.player_frame, c).pack(side="left", padx=sc(3))
        self.player_info.config(
            text=f"Érték: {hand_value_21(self.player)}  |  "
                 f"Összeg: {card_sum(self.player)}")

    def hit(self):
        self.player.append(self.deck.pop())
        self.render()
        if hand_value_21(self.player) > 21:
            self.info_label.config(text="💥 Túllépted! Vesztettél.")
            self.result = "lose"
            self.finish()

    def stand(self):
        while hand_value_21(self.dealer) < 17 and self.deck:
            self.dealer.append(self.deck.pop())
        self.render(show_dealer=True)
        pv, dv = hand_value_21(self.player), hand_value_21(self.dealer)
        if dv > 21:
            msg, self.result = f"🎉 Az osztó túllépett ({dv}) – Nyertél!", "win"
        elif pv > dv:
            msg, self.result = f"🎉 Nyertél! ({pv} vs {dv})", "win"
        elif pv < dv:
            msg, self.result = f"😢 Vesztettél! ({pv} vs {dv})", "lose"
        else:
            msg, self.result = f"🤝 Döntetlen! ({pv} vs {dv})", "draw"
        self.info_label.config(text=msg)
        self.finish()

    def finish(self):
        self.hit_btn.config(state="disabled")
        self.stand_btn.config(state="disabled")
        update_result("21", self.result, self.bet)
        self.update_chips()

    def go_back(self):
        self.frame.destroy()
        MainMenu(self.root)

# ============================================================
# Zsír
# ============================================================
class ZsirGame:
    def __init__(self, root, _state=None):
        self.root = root
        self.bet = 10
        self.frame = tk.Frame(root, bg="#2c3e50")
        self.frame.pack(fill="both", expand=True)

        top = tk.Frame(self.frame, bg="#2c3e50")
        top.pack(fill="x", padx=sc(20), pady=sc(10))
        tk.Label(top, text="🎴 Zsír", font=fnt(22, True),
                 bg="#2c3e50", fg="white").pack(side="left")
        self.chips_label = tk.Label(top, text="", font=fnt(14, True),
                                    bg="#2c3e50", fg="#f1c40f")
        self.chips_label.pack(side="right")
        self.update_chips()

        tk.Label(self.frame, text="Párok=1  •  Hármasok=3  •  Négyesek=5 (ZSÍR!)  •  Ötös=10",
                 font=fnt(10), bg="#2c3e50", fg="#95a5a6").pack(pady=sc(3))
        tk.Label(self.frame, text="Kattints a kidobandó kártyákra, majd Cserét. 2 cseréd van.",
                 font=fnt(10), bg="#2c3e50", fg="#95a5a6").pack(pady=sc(3))

        self.ai_label = tk.Label(self.frame, text="", font=fnt(12),
                                 bg="#2c3e50", fg="white")
        self.ai_label.pack(pady=sc(8))
        self.player_label = tk.Label(self.frame, text="", font=fnt(12, True),
                                     bg="#2c3e50", fg="#f1c40f")
        self.player_label.pack(pady=sc(8))
        self.card_frame = tk.Frame(self.frame, bg="#2c3e50")
        self.card_frame.pack(pady=sc(10))
        self.info_label = tk.Label(self.frame, text="", font=fnt(13),
                                   bg="#2c3e50", fg="#f1c40f", wraplength=sc(700))
        self.info_label.pack(pady=sc(10))

        bf = tk.Frame(self.frame, bg="#2c3e50")
        bf.pack(pady=sc(10))
        self.exchange_btn = make_button(bf, "🔄 Csere", self.exchange, "#27ae60", width=10)
        self.exchange_btn.pack(side="left", padx=sc(5))
        self.stand_btn = make_button(bf, "✋ Megállok", self.stand, "#e67e22", width=10)
        self.stand_btn.pack(side="left", padx=sc(5))
        make_button(bf, "🔄 Új", self.new_game, "#3498db", width=10).pack(side="left", padx=sc(5))

        bb = tk.Frame(self.frame, bg="#2c3e50")
        bb.pack(pady=sc(10))
        make_button(bb, "← Vissza", self.go_back, "#2c3e50", font_size=10).pack(side="left", padx=sc(3))
        make_button(bb, "❓ Leírás", lambda: show_description_dialog(self.root, "zsir"),
                    "#16a085", font_size=10).pack(side="left", padx=sc(3))
        make_button(bb, "⛶", lambda: toggle_fullscreen(self.root),
                    "#2c3e50", font_size=10).pack(side="left", padx=sc(3))

        if _state is not None:
            self._restore(_state)
        else:
            self.new_game()
        _set_current_view(self)

    def get_state(self):
        return {
            'deck': self.deck, 'player': self.player, 'ai': self.ai,
            'selected': self.selected, 'exchanges_left': self.exchanges_left,
            'info_text': self.info_label.cget('text'),
            'finished': str(self.exchange_btn['state']) == 'disabled',
        }

    def _restore(self, state):
        self.deck = state['deck']
        self.player = state['player']
        self.ai = state['ai']
        self.selected = state['selected']
        self.exchanges_left = state['exchanges_left']
        self.info_label.config(text=state['info_text'])
        if state['finished']:
            self.exchange_btn.config(state="disabled")
            self.stand_btn.config(state="disabled")
            self.render(show_ai=True)
        else:
            self.render()

    def update_chips(self):
        self.chips_label.config(text=f"💰 {get_save_data()['chips']}")

    def new_game(self):
        self.deck = create_deck()
        self.player = [self.deck.pop() for _ in range(5)]
        self.ai = [self.deck.pop() for _ in range(5)]
        self.selected = []
        self.exchanges_left = 2
        self.exchange_btn.config(state="normal")
        self.stand_btn.config(state="normal")
        self.info_label.config(text="")
        self.render()

    def score_hand(self, hand):
        ranks = {}
        for c in hand:
            ranks[c.rank] = ranks.get(c.rank, 0) + 1
        s = 0
        for n in ranks.values():
            if n == 2: s += 1
            elif n == 3: s += 3
            elif n == 4: s += 5
            elif n == 5: s += 10
        return s

    def describe(self, hand):
        ranks = {}
        for c in hand:
            ranks[c.rank] = ranks.get(c.rank, 0) + 1
        parts = []
        for r, n in ranks.items():
            if n == 2: parts.append(f"{r} pár")
            elif n == 3: parts.append(f"{r} hármas")
            elif n == 4: parts.append(f"{r} ZSÍR!")
            elif n == 5: parts.append(f"{r} ÓRIÁS ZSÍR!")
        return ", ".join(parts) if parts else "nincs kombináció"

    def render(self, show_ai=False):
        if show_ai:
            self.ai_label.config(
                text=f"Ellenfél ({self.score_hand(self.ai)} pont, összeg: {card_sum(self.ai)}) "
                     f"– {self.describe(self.ai)}")
        else:
            self.ai_label.config(text="Ellenfél: ? | ? | ? | ? | ?")
        self.player_label.config(
            text=f"Játékos ({self.score_hand(self.player)} pont, "
                 f"összeg: {card_sum(self.player)}) – {self.describe(self.player)}")
        for w in self.card_frame.winfo_children():
            w.destroy()
        for i, card in enumerate(self.player):
            sel = i in self.selected
            cv = draw_card_canvas(self.card_frame, card, selected=sel, bg="#2c3e50")
            cv.pack(side="left", padx=sc(4))
            cv.bind("<Button-1>", lambda e, idx=i: self.toggle(idx))
            cv.config(cursor="hand2")
        self.info_label.config(
            text=f"Cserék: {self.exchanges_left}  |  Kijelölve: {len(self.selected)}")

    def toggle(self, idx):
        if idx in self.selected:
            self.selected.remove(idx)
        else:
            self.selected.append(idx)
        self.render()

    def exchange(self):
        if self.exchanges_left <= 0 or not self.selected:
            self.info_label.config(text="Jelölj ki legalább 1 kártyát!")
            return
        for idx in sorted(self.selected, reverse=True):
            self.player.pop(idx)
        for _ in range(len(self.selected)):
            self.player.append(self.deck.pop())
        self.selected = []
        self.exchanges_left -= 1
        if self.exchanges_left == 0:
            self.exchange_btn.config(state="disabled")
        self.render()

    def stand(self):
        for _ in range(2):
            if self.score_hand(self.ai) >= 3:
                break
            ranks = {}
            for c in self.ai:
                ranks[c.rank] = ranks.get(c.rank, 0) + 1
            for i, c in enumerate(self.ai):
                if ranks[c.rank] == 1:
                    self.ai.pop(i)
                    self.ai.append(self.deck.pop())
                    break
        ps, as_ = self.score_hand(self.player), self.score_hand(self.ai)
        self.render(show_ai=True)
        msg = (f"Játékos: {ps} pont, összeg {card_sum(self.player)}\n"
               f"Ellenfél: {as_} pont, összeg {card_sum(self.ai)}\n")
        if ps > as_:
            msg += "🎉 Nyertél!"; result = "win"
        elif ps < as_:
            msg += "😢 Vesztettél!"; result = "lose"
        else:
            msg += "🤝 Döntetlen!"; result = "draw"
        self.info_label.config(text=msg)
        self.exchange_btn.config(state="disabled")
        self.stand_btn.config(state="disabled")
        update_result("zsir", result, self.bet)
        self.update_chips()

    def go_back(self):
        self.frame.destroy()
        MainMenu(self.root)

# ============================================================
# Snapszer
# ============================================================
RANK_ORDER = ["7", "8", "9", "J", "Q", "K", "10", "A"]
RANK_POINTS = {"7": 0, "8": 0, "9": 0, "J": 2, "Q": 3, "K": 4, "10": 10, "A": 11}

class SnapszerGame:
    def __init__(self, root, _state=None):
        self.root = root
        self.bet = 20
        self._end_btn = None
        self.frame = tk.Frame(root, bg="#1e3a2f")
        self.frame.pack(fill="both", expand=True)

        top = tk.Frame(self.frame, bg="#1e3a2f")
        top.pack(fill="x", padx=sc(20), pady=sc(10))
        tk.Label(top, text="🃏 Snapszer", font=fnt(22, True),
                 bg="#1e3a2f", fg="white").pack(side="left")
        self.chips_label = tk.Label(top, text="", font=fnt(14, True),
                                    bg="#1e3a2f", fg="#f1c40f")
        self.chips_label.pack(side="right")
        self.update_chips()

        tk.Label(self.frame,
                 text="32 lapos pakli • 4 kártya / játékos • 4 ütés • "
                      "A=11, 10=10, K=4, Q=3, J=2 • Kövesd a színt!",
                 font=fnt(10), bg="#1e3a2f", fg="#95a5a6").pack()

        self.ai_frame = tk.Frame(self.frame, bg="#1e3a2f")
        self.ai_frame.pack(pady=sc(10))
        self.trick_frame = tk.Frame(self.frame, bg="#0f2419", height=sc(130))
        self.trick_frame.pack(pady=sc(15), fill="x", padx=sc(40))
        self.trick_frame.pack_propagate(False)
        self.player_frame = tk.Frame(self.frame, bg="#1e3a2f")
        self.player_frame.pack(pady=sc(10))

        self.info_label = tk.Label(self.frame, text="", font=fnt(13),
                                   bg="#1e3a2f", fg="#f1c40f", wraplength=sc(700))
        self.info_label.pack(pady=sc(10))

        bb = tk.Frame(self.frame, bg="#1e3a2f")
        bb.pack(pady=sc(10))
        make_button(bb, "← Vissza", self.go_back, "#2c3e50", font_size=10).pack(side="left", padx=sc(3))
        make_button(bb, "❓ Leírás", lambda: show_description_dialog(self.root, "snapszer"),
                    "#16a085", font_size=10).pack(side="left", padx=sc(3))
        make_button(bb, "⛶", lambda: toggle_fullscreen(self.root),
                    "#2c3e50", font_size=10).pack(side="left", padx=sc(3))

        if _state is not None:
            self._restore(_state)
        else:
            self.new_game()
        _set_current_view(self)

    def get_state(self):
        return {
            'deck': self.deck, 'player_hand': self.player_hand,
            'ai_hand': self.ai_hand, 'player_points': self.player_points,
            'ai_points': self.ai_points, 'trick': self.trick,
            'turn': self.turn, 'phase': self.phase, 'result': self.result,
            'info_text': self.info_label.cget('text'),
        }

    def _restore(self, state):
        self.deck = state['deck']
        self.player_hand = state['player_hand']
        self.ai_hand = state['ai_hand']
        self.player_points = state['player_points']
        self.ai_points = state['ai_points']
        self.trick = state['trick']
        self.turn = state['turn']
        self.phase = state['phase']
        self.result = state['result']
        self.info_label.config(text=state['info_text'])
        self.render(reveal_ai=(self.phase == 'done'))
        if self.phase == 'done':
            self._end_btn = make_button(self.frame, "🔄 Új játszma",
                                        self.new_game, "#27ae60", font_size=12)
            self._end_btn.pack(pady=sc(5))

    def update_chips(self):
        self.chips_label.config(text=f"💰 {get_save_data()['chips']}")

    def new_game(self):
        if self._end_btn is not None:
            try: self._end_btn.destroy()
            except Exception: pass
            self._end_btn = None
        self.deck = create_deck()
        self.player_hand = [self.deck.pop() for _ in range(4)]
        self.ai_hand = [self.deck.pop() for _ in range(4)]
        self.player_points = 0
        self.ai_points = 0
        self.trick = []
        self.turn = "player"
        self.phase = "playing"
        self.result = None
        self.info_label.config(text="Te kezdesz! Válassz kártyát.")
        self.render()

    def render(self, reveal_ai=False):
        for w in self.ai_frame.winfo_children():
            w.destroy()
        if reveal_ai:
            tk.Label(self.ai_frame,
                     text=f"Osztó ({self.ai_points} pont, összeg: {card_sum(self.ai_hand)})",
                     font=fnt(11), bg="#1e3a2f", fg="#bdc3c7").pack()
            hf = tk.Frame(self.ai_frame, bg="#1e3a2f")
            hf.pack()
            for c in self.ai_hand:
                draw_card_canvas(hf, c, bg="#1e3a2f").pack(side="left", padx=sc(3))
        else:
            tk.Label(self.ai_frame, text=f"Osztó ({self.ai_points} pont)",
                     font=fnt(11), bg="#1e3a2f", fg="#bdc3c7").pack()
            hf = tk.Frame(self.ai_frame, bg="#1e3a2f")
            hf.pack()
            for _ in self.ai_hand:
                draw_card_canvas(hf, None, face_down=True, bg="#1e3a2f").pack(side="left", padx=sc(3))
        for w in self.trick_frame.winfo_children():
            w.destroy()
        for owner, card in self.trick:
            fr = tk.Frame(self.trick_frame, bg="#0f2419")
            fr.pack(side="left", padx=sc(15))
            tk.Label(fr, text=("Te" if owner == "player" else "Osztó"),
                     font=fnt(9), bg="#0f2419", fg="#bdc3c7").pack()
            draw_card_canvas(fr, card, bg="#0f2419").pack()
        for w in self.player_frame.winfo_children():
            w.destroy()
        tk.Label(self.player_frame,
                 text=f"Te ({self.player_points} pont, összeg: {card_sum(self.player_hand)})",
                 font=fnt(11), bg="#1e3a2f", fg="#bdc3c7").pack()
        hf = tk.Frame(self.player_frame, bg="#1e3a2f")
        hf.pack()
        for i, card in enumerate(self.player_hand):
            cv = draw_card_canvas(hf, card, bg="#1e3a2f")
            cv.pack(side="left", padx=sc(3))
            if self.phase == "playing" and self.turn == "player":
                cv.bind("<Button-1>", lambda e, idx=i: self.player_play(idx))
                cv.config(cursor="hand2")

    def player_play(self, idx):
        if self.phase != "playing" or self.turn != "player":
            return
        if self.trick:
            led = self.trick[0][1].suit
            playable = [i for i, c in enumerate(self.player_hand) if c.suit == led]
            if playable and idx not in playable:
                self.info_label.config(text="⚠️ Kövesd a színt!")
                return
        card = self.player_hand.pop(idx)
        self.trick.append(("player", card))
        self.turn = "ai"
        self.render()
        self.root.after(700, self.ai_play)

    def ai_play(self):
        if self.turn != "ai":
            return
        if self.trick:
            led = self.trick[0][1].suit
            follow = [c for c in self.ai_hand if c.suit == led]
            playable = follow if follow else self.ai_hand
            card = max(playable, key=lambda c: RANK_ORDER.index(c.rank))
        else:
            card = min(self.ai_hand, key=lambda c: RANK_ORDER.index(c.rank))
        self.ai_hand.remove(card)
        self.trick.append(("ai", card))
        self.render()
        self.root.after(500, self.resolve_trick)

    def resolve_trick(self):
        led = self.trick[0][1].suit
        followers = [(o, c) for o, c in self.trick if c.suit == led]
        winner = max(followers, key=lambda x: RANK_ORDER.index(x[1].rank))[0]
        for owner, card in self.trick:
            pts = RANK_POINTS[card.rank]
            if owner == "player":
                self.player_points += pts
            else:
                self.ai_points += pts
        self.trick = []
        self.turn = winner
        if not self.player_hand:
            self.end_game()
        else:
            self.info_label.config(
                text=f"{'Te nyerted' if winner == 'player' else 'Az osztó nyerte'} az ütést!")
            self.render()

    def end_game(self):
        self.phase = "done"
        self.render(reveal_ai=True)
        if self.player_points > self.ai_points:
            result = "win"; msg = f"🎉 Nyertél! ({self.player_points} – {self.ai_points})"
        elif self.player_points < self.ai_points:
            result = "lose"; msg = f"😢 Vesztettél! ({self.player_points} – {self.ai_points})"
        else:
            result = "draw"; msg = f"🤝 Döntetlen! ({self.player_points} – {self.ai_points})"
        self.info_label.config(text=msg)
        self.result = result
        update_result("snapszer", result, self.bet)
        self.update_chips()
        self._end_btn = make_button(self.frame, "🔄 Új játszma",
                                    self.new_game, "#27ae60", font_size=12)
        self._end_btn.pack(pady=sc(5))

    def go_back(self):
        self.frame.destroy()
        MainMenu(self.root)

# ============================================================
# Ulti
# ============================================================
class UltiGame:
    def __init__(self, root, _state=None):
        self.root = root
        self.bet = 20
        self._end_btn = None
        self.frame = tk.Frame(root, bg="#3d1f5c")
        self.frame.pack(fill="both", expand=True)

        top = tk.Frame(self.frame, bg="#3d1f5c")
        top.pack(fill="x", padx=sc(20), pady=sc(10))
        tk.Label(top, text="🎪 Ulti (egyszerű)", font=fnt(22, True),
                 bg="#3d1f5c", fg="white").pack(side="left")
        self.chips_label = tk.Label(top, text="", font=fnt(14, True),
                                    bg="#3d1f5c", fg="#f1c40f")
        self.chips_label.pack(side="right")
        self.update_chips()

        tk.Label(self.frame,
                 text="5 kártya / játékos • 5 ütés • Válassz tromfot • "
                      "Tromf üti a nem-tromfot • Többség nyer",
                 font=fnt(10), bg="#3d1f5c", fg="#bdc3c7").pack()

        self.ai_frame = tk.Frame(self.frame, bg="#3d1f5c")
        self.ai_frame.pack(pady=sc(10))
        self.trick_frame = tk.Frame(self.frame, bg="#241233", height=sc(130))
        self.trick_frame.pack(pady=sc(15), fill="x", padx=sc(40))
        self.trick_frame.pack_propagate(False)
        self.player_frame = tk.Frame(self.frame, bg="#3d1f5c")
        self.player_frame.pack(pady=sc(10))
        self.trump_frame = tk.Frame(self.frame, bg="#3d1f5c")
        self.trump_frame.pack(pady=sc(10))
        self.info_label = tk.Label(self.frame, text="", font=fnt(13),
                                   bg="#3d1f5c", fg="#f1c40f", wraplength=sc(700))
        self.info_label.pack(pady=sc(10))

        bb = tk.Frame(self.frame, bg="#3d1f5c")
        bb.pack(pady=sc(10))
        make_button(bb, "← Vissza", self.go_back, "#2c3e50", font_size=10).pack(side="left", padx=sc(3))
        make_button(bb, "❓ Leírás", lambda: show_description_dialog(self.root, "ulti"),
                    "#16a085", font_size=10).pack(side="left", padx=sc(3))
        make_button(bb, "⛶", lambda: toggle_fullscreen(self.root),
                    "#2c3e50", font_size=10).pack(side="left", padx=sc(3))

        if _state is not None:
            self._restore(_state)
        else:
            self.new_game()
        _set_current_view(self)

    def get_state(self):
        return {
            'deck': self.deck, 'player_hand': self.player_hand,
            'ai_hand': self.ai_hand, 'player_tricks': self.player_tricks,
            'ai_tricks': self.ai_tricks, 'trick': self.trick,
            'turn': self.turn, 'trump': self.trump, 'phase': self.phase,
            'info_text': self.info_label.cget('text'),
        }

    def _restore(self, state):
        self.deck = state['deck']
        self.player_hand = state['player_hand']
        self.ai_hand = state['ai_hand']
        self.player_tricks = state['player_tricks']
        self.ai_tricks = state['ai_tricks']
        self.trick = state['trick']
        self.turn = state['turn']
        self.trump = state['trump']
        self.phase = state['phase']
        self.info_label.config(text=state['info_text'])
        self.render(reveal_ai=(self.phase == 'done'))
        if self.phase == 'done':
            self._end_btn = make_button(self.frame, "🔄 Új játszma",
                                        self.new_game, "#27ae60", font_size=12)
            self._end_btn.pack(pady=sc(5))

    def update_chips(self):
        self.chips_label.config(text=f"💰 {get_save_data()['chips']}")

    def new_game(self):
        if self._end_btn is not None:
            try: self._end_btn.destroy()
            except Exception: pass
            self._end_btn = None
        self.deck = create_deck()
        self.player_hand = [self.deck.pop() for _ in range(5)]
        self.ai_hand = [self.deck.pop() for _ in range(5)]
        self.player_tricks = 0
        self.ai_tricks = 0
        self.trick = []
        self.turn = "player"
        self.trump = None
        self.phase = "trump_select"
        self.info_label.config(text="Válassz tromf színt:")
        self.render()

    def render(self, reveal_ai=False):
        for w in self.ai_frame.winfo_children():
            w.destroy()
        if reveal_ai:
            tk.Label(self.ai_frame,
                     text=f"Osztó ({self.ai_tricks} ütés, összeg: {card_sum(self.ai_hand)})",
                     font=fnt(11), bg="#3d1f5c", fg="#bdc3c7").pack()
            hf = tk.Frame(self.ai_frame, bg="#3d1f5c")
            hf.pack()
            for c in self.ai_hand:
                draw_card_canvas(hf, c, bg="#3d1f5c").pack(side="left", padx=sc(3))
        else:
            tk.Label(self.ai_frame, text=f"Osztó ({self.ai_tricks} ütés)",
                     font=fnt(11), bg="#3d1f5c", fg="#bdc3c7").pack()
            hf = tk.Frame(self.ai_frame, bg="#3d1f5c")
            hf.pack()
            for _ in self.ai_hand:
                draw_card_canvas(hf, None, face_down=True, bg="#3d1f5c").pack(side="left", padx=sc(3))
        for w in self.trick_frame.winfo_children():
            w.destroy()
        for owner, card in self.trick:
            fr = tk.Frame(self.trick_frame, bg="#241233")
            fr.pack(side="left", padx=sc(15))
            tk.Label(fr, text=("Te" if owner == "player" else "Osztó"),
                     font=fnt(9), bg="#241233", fg="#bdc3c7").pack()
            draw_card_canvas(fr, card, bg="#241233").pack()
        for w in self.player_frame.winfo_children():
            w.destroy()
        tk.Label(self.player_frame,
                 text=f"Te ({self.player_tricks} ütés, összeg: {card_sum(self.player_hand)})",
                 font=fnt(11), bg="#3d1f5c", fg="#bdc3c7").pack()
        hf = tk.Frame(self.player_frame, bg="#3d1f5c")
        hf.pack()
        for i, card in enumerate(self.player_hand):
            cv = draw_card_canvas(hf, card, bg="#3d1f5c")
            cv.pack(side="left", padx=sc(3))
            if self.phase == "playing" and self.turn == "player":
                cv.bind("<Button-1>", lambda e, idx=i: self.player_play(idx))
                cv.config(cursor="hand2")
        for w in self.trump_frame.winfo_children():
            w.destroy()
        if self.phase == "trump_select":
            tk.Label(self.trump_frame, text="Tromf:", font=fnt(11),
                     bg="#3d1f5c", fg="white").pack(side="left", padx=sc(5))
            for s in SUITS:
                col = "#c0392b" if s in ("♥", "♦") else "#2c3e50"
                tk.Button(self.trump_frame, text=s, font=("Arial", sc(22), "bold"),
                          fg=col, bg="white", relief="flat", cursor="hand2",
                          padx=sc(8), width=3,
                          command=lambda suit=s: self.select_trump(suit)
                          ).pack(side="left", padx=sc(3))
        elif self.trump:
            tk.Label(self.trump_frame, text=f"Tromf: {self.trump}",
                     font=fnt(14, True), bg="#3d1f5c",
                     fg="#c0392b" if self.trump in ("♥", "♦") else "white").pack()

    def select_trump(self, suit):
        self.trump = suit
        self.phase = "playing"
        self.turn = "player"
        self.info_label.config(text="Te kezdesz!")
        self.render()

    def player_play(self, idx):
        if self.phase != "playing" or self.turn != "player":
            return
        if self.trick:
            led = self.trick[0][1].suit
            playable = [i for i, c in enumerate(self.player_hand) if c.suit == led]
            if playable and idx not in playable:
                self.info_label.config(text="⚠️ Kövesd a színt!")
                return
        card = self.player_hand.pop(idx)
        self.trick.append(("player", card))
        self.turn = "ai"
        self.render()
        self.root.after(700, self.ai_play)

    def ai_play(self):
        if self.turn != "ai":
            return
        if self.trick:
            led = self.trick[0][1].suit
            follow = [c for c in self.ai_hand if c.suit == led]
            playable = follow if follow else self.ai_hand
            card = max(playable, key=lambda c: (c.suit == self.trump,
                                                RANK_ORDER.index(c.rank)))
        else:
            card = min(self.ai_hand, key=lambda c: (c.suit == self.trump,
                                                    RANK_ORDER.index(c.rank)))
        self.ai_hand.remove(card)
        self.trick.append(("ai", card))
        self.render()
        self.root.after(500, self.resolve_trick)

    def resolve_trick(self):
        led = self.trick[0][1].suit
        trumps = [(o, c) for o, c in self.trick if c.suit == self.trump]
        if trumps:
            winner = max(trumps, key=lambda x: RANK_ORDER.index(x[1].rank))[0]
        else:
            followers = [(o, c) for o, c in self.trick if c.suit == led]
            winner = max(followers, key=lambda x: RANK_ORDER.index(x[1].rank))[0]
        if winner == "player":
            self.player_tricks += 1
        else:
            self.ai_tricks += 1
        self.trick = []
        self.turn = winner
        if not self.player_hand:
            self.end_game()
        else:
            self.render()

    def end_game(self):
        self.phase = "done"
        self.render(reveal_ai=True)
        if self.player_tricks > self.ai_tricks:
            result = "win"; msg = f"🎉 Nyertél! ({self.player_tricks} – {self.ai_tricks})"
        elif self.player_tricks < self.ai_tricks:
            result = "lose"; msg = f"😢 Vesztettél! ({self.player_tricks} – {self.ai_tricks})"
        else:
            result = "draw"; msg = f"🤝 Döntetlen! ({self.player_tricks} – {self.ai_tricks})"
        self.info_label.config(text=msg)
        update_result("ulti", result, self.bet)
        self.update_chips()
        self._end_btn = make_button(self.frame, "🔄 Új játszma",
                                    self.new_game, "#27ae60", font_size=12)
        self._end_btn.pack(pady=sc(5))

    def go_back(self):
        self.frame.destroy()
        MainMenu(self.root)

# ============================================================
# Piros-piros
# ============================================================
class PirosPirosGame:
    def __init__(self, root, _state=None):
        self.root = root
        self.bet = 10
        self.target = 15
        self.frame = tk.Frame(root, bg="#4a1f1f")
        self.frame.pack(fill="both", expand=True)

        top = tk.Frame(self.frame, bg="#4a1f1f")
        top.pack(fill="x", padx=sc(20), pady=sc(10))
        tk.Label(top, text="🔴 Piros-piros", font=fnt(22, True),
                 bg="#4a1f1f", fg="white").pack(side="left")
        self.chips_label = tk.Label(top, text="", font=fnt(14, True),
                                    bg="#4a1f1f", fg="#f1c40f")
        self.chips_label.pack(side="right")
        self.update_chips()

        tk.Label(self.frame,
                 text=f"Cél: {self.target} pont, majd állj meg!\n"
                      "🔴 Piros = +érték (A=14, K=13, Q=12, J=11, 10-7=10-7)\n"
                      "⚫ Fekete = -10 pont (nem mehet 0 alá)",
                 font=fnt(10), bg="#4a1f1f", fg="#bdc3c7").pack(pady=sc(5))

        self.points_label = tk.Label(self.frame, text="Pont: 0",
                                     font=fnt(20, True),
                                     bg="#4a1f1f", fg="#f1c40f")
        self.points_label.pack(pady=sc(6))
        self.sum_label = tk.Label(self.frame, text="Kártyaösszeg: 0",
                                  font=fnt(12),
                                  bg="#4a1f1f", fg="#ecf0f1")
        self.sum_label.pack(pady=sc(2))
        self.cards_frame = tk.Frame(self.frame, bg="#4a1f1f")
        self.cards_frame.pack(pady=sc(10))
        self.info_label = tk.Label(self.frame, text="", font=fnt(13),
                                   bg="#4a1f1f", fg="#f1c40f", wraplength=sc(700))
        self.info_label.pack(pady=sc(10))

        bf = tk.Frame(self.frame, bg="#4a1f1f")
        bf.pack(pady=sc(10))
        self.draw_btn = make_button(bf, "🃏 Húzás", self.draw_card, "#27ae60", width=10)
        self.draw_btn.pack(side="left", padx=sc(5))
        self.stop_btn = make_button(bf, "✋ Megállok", self.stop, "#e67e22", width=10)
        self.stop_btn.pack(side="left", padx=sc(5))
        make_button(bf, "🔄 Új", self.new_game, "#3498db", width=10).pack(side="left", padx=sc(5))

        bb = tk.Frame(self.frame, bg="#4a1f1f")
        bb.pack(pady=sc(10))
        make_button(bb, "← Vissza", self.go_back, "#2c3e50", font_size=10).pack(side="left", padx=sc(3))
        make_button(bb, "❓ Leírás", lambda: show_description_dialog(self.root, "pirospiros"),
                    "#16a085", font_size=10).pack(side="left", padx=sc(3))
        make_button(bb, "⛶", lambda: toggle_fullscreen(self.root),
                    "#2c3e50", font_size=10).pack(side="left", padx=sc(3))

        if _state is not None:
            self._restore(_state)
        else:
            self.new_game()
        _set_current_view(self)

    def get_state(self):
        return {
            'deck': self.deck, 'drawn': self.drawn, 'points': self.points,
            'phase': self.phase, 'info_text': self.info_label.cget('text'),
            'stopped': str(self.draw_btn['state']) == 'disabled',
        }

    def _restore(self, state):
        self.deck = state['deck']
        self.drawn = state['drawn']
        self.points = state['points']
        self.phase = state['phase']
        self.info_label.config(text=state['info_text'])
        if state['stopped']:
            self.draw_btn.config(state="disabled")
            self.stop_btn.config(state="disabled")
        self.render()

    def update_chips(self):
        self.chips_label.config(text=f"💰 {get_save_data()['chips']}")

    def new_game(self):
        self.deck = create_deck()
        self.drawn = []
        self.points = 0
        self.phase = "playing"
        self.draw_btn.config(state="normal")
        self.stop_btn.config(state="normal")
        self.info_label.config(text="Húzz egy kártyát!")
        self.render()

    def render(self):
        self.points_label.config(text=f"Pont: {self.points}")
        self.sum_label.config(text=f"Kártyaösszeg: {card_sum(self.drawn)}")
        for w in self.cards_frame.winfo_children():
            w.destroy()
        for card in self.drawn[-8:]:
            draw_card_canvas(self.cards_frame, card, bg="#4a1f1f").pack(side="left", padx=sc(2))

    def draw_card(self):
        if self.phase != "playing" or not self.deck:
            return
        card = self.deck.pop()
        self.drawn.append(card)
        if card.is_red():
            val = {"7": 7, "8": 8, "9": 9, "10": 10,
                   "J": 11, "Q": 12, "K": 13, "A": 14}[card.rank]
            self.points += val
            self.info_label.config(text=f"🔴 {card} → +{val} pont!")
        else:
            self.points = max(0, self.points - 10)
            self.info_label.config(text=f"⚫ {card} → -10 pont!")
        self.render()
        if self.points >= self.target:
            self.info_label.config(text=self.info_label.cget("text") +
                                   f"\n🎉 Elérted a célt ({self.target})! Nyomd meg a Megállok-ot!")
        if not self.deck:
            self.info_label.config(text="Elfogyott a pakli!")
            self.stop_btn.config(state="disabled")

    def stop(self):
        if self.phase != "playing":
            return
        self.phase = "done"
        self.draw_btn.config(state="disabled")
        self.stop_btn.config(state="disabled")
        if self.points >= self.target:
            result = "win"; msg = f"🎉 Nyertél! {self.points} pont (cél: {self.target})"
        else:
            result = "lose"; msg = f"😢 Vesztettél! {self.points} pont (cél: {self.target})"
        self.info_label.config(text=msg)
        update_result("pirospiros", result, self.bet)
        self.update_chips()

    def go_back(self):
        self.frame.destroy()
        MainMenu(self.root)

# ============================================================
# STATISZTIKA
# ============================================================
def show_stats_dialog(root):
    win = tk.Toplevel(root)
    win.title("📊 Statisztika")
    dw = max(720, sc(700))
    dh = max(560, sc(560))
    win.geometry(f"{dw}x{dh}")
    win.configure(bg="#1a252f")
    win.transient(root)
    win.grab_set()
    win.resizable(False, False)

    tk.Label(win, text="📊 Játék statisztika", font=fnt(22, True),
             bg="#1a252f", fg="#ecf0f1").pack(pady=(sc(15), sc(8)))

    container = tk.Frame(win, bg="#1a252f")
    container.pack(fill="both", expand=True, padx=sc(30), pady=sc(5))

    header = tk.Frame(container, bg="#2c3e50")
    header.pack(fill="x", pady=(0, sc(2)))
    tk.Label(header, text="Játék", font=fnt(10, True),
             bg="#2c3e50", fg="#f1c40f", width=22, anchor="w"
             ).pack(side="left", padx=sc(4), pady=sc(8))
    for label in ["Győzelem", "Vereség", "Döntetlen", "Arány"]:
        tk.Label(header, text=label, font=fnt(10, True),
                 bg="#2c3e50", fg="#f1c40f", width=10
                 ).pack(side="left", padx=sc(2), pady=sc(8))

    data = get_save_data()
    names = [("21", "🎯 21 (Huszonegy)"), ("zsir", "🎴 Zsír"),
             ("snapszer", "🃏 Snapszer"), ("ulti", "🎪 Ulti"),
             ("pirospiros", "🔴 Piros-piros")]

    total_w = total_l = total_d = 0
    for i, (k, name) in enumerate(names):
        s = data["stats"][k]
        total_w += s["wins"]; total_l += s["losses"]; total_d += s["draws"]
        total = s["wins"] + s["losses"] + s["draws"]
        if total == 0:
            rate, rate_color = "—", "#7f8c8d"
        else:
            pct = s["wins"] / total * 100
            rate = f"{pct:.0f}%"
            if pct >= 60: rate_color = "#2ecc71"
            elif pct >= 40: rate_color = "#f39c12"
            else: rate_color = "#e74c3c"
        row_bg = "#2c3e50" if i % 2 == 0 else "#34495e"
        row = tk.Frame(container, bg=row_bg)
        row.pack(fill="x", pady=sc(1))
        tk.Label(row, text=name, font=fnt(11, True),
                 bg=row_bg, fg="white", width=22, anchor="w"
                 ).pack(side="left", padx=sc(4), pady=sc(7))
        tk.Label(row, text=str(s["wins"]), font=fnt(11),
                 bg=row_bg, fg="#2ecc71", width=10).pack(side="left", padx=sc(2))
        tk.Label(row, text=str(s["losses"]), font=fnt(11),
                 bg=row_bg, fg="#e74c3c", width=10).pack(side="left", padx=sc(2))
        tk.Label(row, text=str(s["draws"]), font=fnt(11),
                 bg=row_bg, fg="#f39c12", width=10).pack(side="left", padx=sc(2))
        tk.Label(row, text=rate, font=fnt(11, True),
                 bg=row_bg, fg=rate_color, width=10).pack(side="left", padx=sc(2))

    tk.Frame(container, bg="#f1c40f", height=max(2, sc(2))).pack(fill="x", pady=sc(8))

    total = total_w + total_l + total_d
    if total == 0:
        total_rate, total_color = "—", "#7f8c8d"
    else:
        pct = total_w / total * 100
        total_rate = f"{pct:.0f}%"
        if pct >= 60: total_color = "#2ecc71"
        elif pct >= 40: total_color = "#f39c12"
        else: total_color = "#e74c3c"

    total_row = tk.Frame(container, bg="#1a252f")
    total_row.pack(fill="x")
    tk.Label(total_row, text="ÖSSZESEN", font=fnt(12, True),
             bg="#1a252f", fg="#f1c40f", width=22, anchor="w"
             ).pack(side="left", padx=sc(4), pady=sc(8))
    tk.Label(total_row, text=str(total_w), font=fnt(12, True),
             bg="#1a252f", fg="#2ecc71", width=10).pack(side="left", padx=sc(2))
    tk.Label(total_row, text=str(total_l), font=fnt(12, True),
             bg="#1a252f", fg="#e74c3c", width=10).pack(side="left", padx=sc(2))
    tk.Label(total_row, text=str(total_d), font=fnt(12, True),
             bg="#1a252f", fg="#f39c12", width=10).pack(side="left", padx=sc(2))
    tk.Label(total_row, text=total_rate, font=fnt(12, True),
             bg="#1a252f", fg=total_color, width=10).pack(side="left", padx=sc(2))

    make_button(win, "Bezárás", win.destroy, "#c0392b",
                font_size=12).pack(pady=sc(15), padx=sc(40), fill="x", ipady=sc(4))

# ============================================================
# MÉRET DIALÓGUS
# ============================================================
def apply_size(root, w, h, dialog=None, on_apply=None):
    global _UI_SCALE
    root.geometry(f"{w}x{h}")
    save_size(w, h)
    root.update_idletasks()
    _UI_SCALE = _calc_scale(w, h)
    if dialog:
        dialog.destroy()
    if on_apply:
        on_apply(root)

def save_current_size(root, dialog, on_apply=None):
    global _UI_SCALE
    root.update_idletasks()
    w, h = root.winfo_width(), root.winfo_height()
    save_size(w, h)
    _UI_SCALE = _calc_scale(w, h)
    dialog.destroy()
    if on_apply:
        on_apply(root)
    messagebox.showinfo("Mentve", f"UI méret mentve: {w}×{h}")

def open_size_dialog(root, on_apply=None):
    win = tk.Toplevel(root)
    win.title("🔧 UI méret")
    win.geometry(f"{max(420, sc(420))}x{max(520, sc(520))}")
    win.configure(bg="#1a252f")
    win.transient(root)
    win.grab_set()
    win.resizable(False, False)

    tk.Label(win, text="🔧 UI méret", font=fnt(18, True),
             bg="#1a252f", fg="white").pack(pady=(sc(15), sc(10)))
    tk.Label(win, text="Válassz méretet (kártyák és betűk is skálázódnak):",
             font=fnt(10), bg="#1a252f", fg="#bdc3c7").pack(pady=(0, sc(8)))

    cur_w, cur_h = get_current_size()
    for key, (w, h) in SIZES.items():
        is_cur = (w == cur_w and h == cur_h)
        txt = f"{'✓ ' if is_cur else '   '}{SIZE_LABELS[key]}  ({w}×{h})"
        bg = "#27ae60" if is_cur else "#34495e"
        tk.Button(win, text=txt, font=fnt(11, is_cur),
                  bg=bg, fg="white", activebackground="#2980b9",
                  activeforeground="white", relief="flat", cursor="hand2",
                  command=lambda w=w, h=h: apply_size(root, w, h, win, on_apply)
                  ).pack(fill="x", padx=sc(30), pady=sc(4), ipady=sc(6))

    tk.Label(win, text="— vagy —", font=fnt(10),
             bg="#1a252f", fg="#7f8c8d").pack(pady=sc(8))

    tk.Button(win, text="💾 Jelenlegi méret mentése",
              font=fnt(11), bg="#e67e22", fg="white",
              activebackground="#d35400", activeforeground="white",
              relief="flat", cursor="hand2",
              command=lambda: save_current_size(root, win, on_apply)
              ).pack(fill="x", padx=sc(30), pady=sc(4), ipady=sc(6))

    tk.Label(win, text=f"Mostani méret: {cur_w}×{cur_h}",
             font=fnt(10), bg="#1a252f", fg="#7f8c8d").pack(pady=(sc(10), sc(5)))

    make_button(win, "Bezárás", win.destroy, "#2c3e50",
                font_size=11).pack(fill="x", padx=sc(30), pady=sc(10), ipady=sc(4))

# ============================================================
# FŐMENÜ
# ============================================================
class MainMenu:
    def __init__(self, root):
        self.root = root
        self.frame = tk.Frame(root, bg="#1a252f")
        self.frame.pack(fill="both", expand=True)

        tk.Label(self.frame, text="🃏 Magyar Kártyajátékok",
                 font=fnt(28, True), bg="#1a252f", fg="#ecf0f1"
                 ).pack(pady=(sc(25), sc(8)))

        data = get_save_data()
        chip_frame = tk.Frame(self.frame, bg="#2c3e50")
        chip_frame.pack(padx=sc(60), pady=sc(10), fill="x")
        tk.Label(chip_frame, text=f"💰 Zsetonok: {data['chips']}",
                 font=fnt(18, True), bg="#2c3e50", fg="#f1c40f"
                 ).pack(pady=sc(12))

        games = [
            ("🎯 21 (Huszonegy)", "bet 10", Game21),
            ("🎴 Zsír", "bet 10", ZsirGame),
            ("🃏 Snapszer", "bet 20", SnapszerGame),
            ("🎪 Ulti (egyszerű)", "bet 20", UltiGame),
            ("🔴 Piros-piros", "bet 10", PirosPirosGame),
        ]
        for label, bet, cls in games:
            row = tk.Frame(self.frame, bg="#1a252f")
            row.pack(padx=sc(60), pady=sc(3), fill="x")
            make_button(row, label, lambda c=cls: self.start_game(c),
                        "#3498db", font_size=14).pack(fill="x", ipady=sc(6))
            tk.Label(row, text=f"({bet} zseton)", font=fnt(9),
                     bg="#1a252f", fg="#7f8c8d").pack()

        bottom = tk.Frame(self.frame, bg="#1a252f")
        bottom.pack(padx=sc(60), pady=sc(20), fill="x")
        make_button(bottom, "📊 Statisztika", self.show_stats, "#2c3e50",
                    font_size=11).pack(side="left", padx=sc(5))
        make_button(bottom, "🔧 Méret", self.open_size, "#8e44ad",
                    font_size=11).pack(side="left", padx=sc(5))
        make_button(bottom, "⛶ Teljes", self.toggle_fs, "#16a085",
                    font_size=11).pack(side="left", padx=sc(5))
        make_button(bottom, "🔄 Reset", self.reset_chips, "#2c3e50",
                    font_size=11).pack(side="left", padx=sc(5))
        make_button(bottom, "❌ Kilépés", self.root.destroy, "#c0392b",
                    font_size=11).pack(side="right", padx=sc(5))

        _set_current_view(self)

    def start_game(self, game_class):
        if get_save_data()["chips"] < 10:
            messagebox.showwarning("Nincs elég zseton!",
                                   "Nincs elég zsetonod. Nyomd meg a 'Reset'-et!")
            return
        self.frame.destroy()
        game_class(self.root)

    def open_size(self):
        open_size_dialog(self.root, on_apply=rebuild_view)

    def toggle_fs(self):
        toggle_fullscreen(self.root)

    def show_stats(self):
        show_stats_dialog(self.root)

    def reset_chips(self):
        if messagebox.askyesno("Reset", "Visszaállítod a zsetonokat 100-ra?"):
            data = get_save_data()
            data["chips"] = 100
            save_data()
            self.frame.destroy()
            MainMenu(self.root)

# ============================================================
# MAIN
# ============================================================
if __name__ == "__main__":
    root = tk.Tk()
    root.title("Magyar Kártyajátékok")
    w, h = get_current_size()
    root.geometry(f"{w}x{h}")
    root.minsize(760, 600)
    root.configure(bg="#1a252f")
    root.update_idletasks()
    _UI_SCALE = _calc_scale(root.winfo_width(), root.winfo_height())

    # ← IDE KERÜL:
    root.protocol("WM_DELETE_WINDOW", on_close)

    # F11 billentyű -> teljes képernyő
    root.bind("<F11>", lambda e: toggle_fullscreen(root))
    def _esc(e):
        if root.attributes("-fullscreen"):
            toggle_fullscreen(root)
    root.bind("<Escape>", _esc)

    MainMenu(root)
    root.mainloop()
