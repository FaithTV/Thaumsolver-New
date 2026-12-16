"""
ThaumSolver window: a small control panel for the research-table solver.

Keep it open beside Minecraft. With the Research Table open in the game, press the solve hotkey
(F8 by default; click a key cap in the window to change any hotkey), or use the buttons here
(they give you 3 s to click back into Minecraft).

The banner at the top is pure decoration: bouncing aspects (click them), Farmer Joe hopping
toward your mouse (drawn from a Minecraft skin; put a mascot_skin.png next to the program to
change it), and a wobbly title. "Calm mode" switches all of it off.
"""
import base64
import json
import math
import os
import queue
import random
import threading
import time
import traceback
import tkinter as tk
from tkinter import filedialog, font as tkfont, scrolledtext

import tc_achievements as ACH
import tc_auto as A
import tc_data as D
from tc_paths import APP_DIR

TITLE = "ThaumSolver"

# ------------------------------------------------------------------ theme: night-time Thaumonomicon
BG = "#140d24"
PANEL = "#1f1536"
PANEL_HI = "#2e2050"
GOLD = "#e9c46a"
GOLD_HI = "#ffe08a"
GOLD_DIM = "#9c7d42"
TEXT = "#e8e0f5"
MUTED = "#9d8fc0"
PARCH = "#efe3c2"
INK = "#3b2a1a"
RED = "#c2384f"
GREEN = "#3f9e62"
AMBER = "#e0a43a"
WISP = "#bff4ff"
SERIF = "Georgia"
SANS = "Segoe UI"

PRIMAL_HEX = ["#%06x" % D.ASPECTS[a][2] for a in D.PRIMALS]
SPARKLE = ["#ffffff", GOLD_HI, "#bff4ff", "#ffc0ff", "#ffff7e"]

TIPS = [
    "Click a key cap above to change a hotkey. Ctrl/Shift/Alt combos work.",
    "Farmer Joe knows GregTech. Poke him and he'll tell you about voltage tiers.",
    "The bouncing aspects can be clicked. They're fine with it. Mostly.",
    "Farmer Joe is watching you. He means well.",
    "Calm mode switches off all of this nonsense.",
    "Bonus-point sparkles over an aspect are fine now.",
    "If something misreads, press the capture hotkey and keep the debug folder.",
    "Shove the mouse into a screen corner to abort a solve.",
    "Grey aspects in the pool are used up - combine more first.",
    "Avoid an aspect: add it to \"avoid\" in config.json.",
]
QUIPS = ["boing!", "hi!!", "hello :)", "*bonk*", "vis!", "wheee", "hiya", "o/"]
# Farmer Joe has played a lot of GregTech
GT_QUOTES = [
    "Normal overclock: 4x the EU for 2x the speed. My hops get a perfect overclock.",
    "32 V machine on a 128 V cable? Instant fireworks. Check your voltage tiers.",
    "Did you tape the maintenance hatch? Duct tape fixes all six problems at once.",
    "Wrench, screwdriver, soft mallet, hammer, crowbar, solder. For ONE maintenance hatch.",
    "Your Large Combustion Engine wants lubricant. I want aspects. We all want something.",
    "Cupronickel coils: 1800 K. Kanthal: 2700 K. Nichrome: 3600 K. My glow: priceless.",
    "Leaving a machine out in the rain? Bold strategy. Let's see if it explodes.",
    "This note has 17 steps. A GT circuit recipe has 17 steps and two of them are lies.",
    "Bronze age: 9 hours for one ingot of steel. Totally balanced.",
    "Your EBF needs more heat. Maybe a hotter coil. Maybe a 4x4 of Nichrome. Maybe both.",
    "Pro tip: an Electric Blast Furnace running at 1801 K is a 1800 K furnace with ambition.",
    "Sticky resin farm status: three rubber trees, two treetaps, one broken dream.",
    "I could solve this faster if you gave me a Processing Array of 16 Farmer Joes.",
    "Tin cable loses 1 EU per block. I lose 0 EU per hop. Superconductor-tier farmer.",
    "Have you checked NEI? There's a 14-step chain for that. There's always a 14-step chain.",
    "Placing aspects at one every 2 ticks. That's 10 per second. Server lag not included.",
    "Fun fact: you need an Assembler to make an Assembler. Recursion, but GregTech.",
    "Thaumium in GTNH: iron, essentia, an infusion and 3 days of setup. Reasonable.",
    "If this note were a multiblock it'd need a muffler hatch. Look at the pollution.",
    "Mined ore by hand? Crushed it with a hammer? Washed it in a cauldron? Peak tech.",
    "Hand-wiring a 4x4 battery buffer: 16 batteries, 1 amp each, 0 regrets.",
    "Distillation tower, 11 outputs, and you only wanted the ethanol.",
    "Remember: steam machines vent. Don't face the vent into the wall. Ask me how I know.",
    "Multiblock not forming? It's always the last casing. It's always the last casing.",
    "Circuit Assembler + Assembly Line + Cleanroom, just to make the next circuit. Bliss.",
    "One input bus per recipe or the Processing Array gets confused. Same, honestly.",
    "Oxygen from centrifuging dirt. Hydrogen from electrolysing water. Farmers from vibes.",
    "Your power line is only 1 A? Cute. The Assembly Line wants a word.",
    "Nebrisum means 'cheatiness'. I recognise it now. No cheating detected.",
    "Every hex I fill saves you one trip to the Thaumonomicon. That's 0.5 EU of walking.",
    "IC2 crops: keep growth at 23 or below or your crop starts acting like a weed. Ask my field.",
    "Crop sticks, a cross-breeding grid and 400 bonemeal. That's my retirement plan.",
    "Stickreed farm: harvest the top, leave the base. Sticky resin forever. Farmer Joe approved.",
    "Fertiliser AND a crop-matron AND a water hydration slot. My wheat has a better setup than you.",
    "Why mine for Thaumium when you can breed it? Okay, you can't. But imagine.",
]
# Joe occasionally gives a speech. These are John F. Kennedy's own words (public domain:
# his 1961 inaugural address and the 1962 "We choose to go to the Moon" speech at Rice University).
JFK_SPEECHES = [
    ["*taps microphone* ahem. My fellow farmers...",
     "Let the word go forth from this time and place, to friend and foe alike, "
     "that the torch has been passed to a new generation of Americans.",
     "Let every nation know, whether it wishes us well or ill, that we shall pay any price, "
     "bear any burden, meet any hardship, support any friend, oppose any foe, "
     "in order to assure the survival and the success of liberty.",
     "And so, my fellow Americans: ask not what your country can do for you, "
     "ask what you can do for your country.",
     "My fellow citizens of the world: ask not what America will do for you, "
     "but what together we can do for the freedom of man.",
     "...and ask not what your research table can do for you. Thank you. Back to the crops."],
    ["*adjusts hat* I'd like to say a few words.",
     "We set sail on this new sea because there is new knowledge to be gained, and new rights "
     "to be won, and they must be won and used for the progress of all people.",
     "But why, some say, the Moon? Why choose this as our goal? And they may well ask, "
     "why climb the highest mountain?",
     "We choose to go to the Moon in this decade and do the other things, "
     "not because they are easy, but because they are hard,",
     "because that goal will serve to organize and measure the best of our energies and skills,",
     "because that challenge is one that we are willing to accept, one we are unwilling to postpone, "
     "and one which we intend to win.",
     "And that, folks, is why I'm going for the Space Elevator. Thank you, thank you."],
]
IP_LINES = [
    "Your IP is {ip}. Just saying.",
    "{ip}... nice. I'll remember that.",
    "Pinging {ip}... 4 ms. Lovely internet you've got there.",
    "Fun fact: you're {ip}. I'm 127.0.0.1. We're basically neighbours.",
    "I have your IP: {ip}. I'm going to use it to send you crops.",
    "{ip}? That's a great IP. Very GregTech of you.",
]

BUSY_QUIPS = ["reading runes...", "consulting the aspects...", "connecting hexes...", "hmmm...",
              "running at 32 EU/t, please hold...", "checking NEI: 4,312 recipes found...",
              "calculating optimal hex throughput...", "waiting on the input bus..."]
HAPPY_QUIPS = ["solved!!", "research get!", "we did it!", "research complete. 0 maintenance issues.",
               "solved at 100% efficiency. No duct tape required.", "note crafted. Output bus clear."]
SAD_QUIPS = ["uh oh", "hmph.", ":(", "machine exploded. Probably rain.", "insufficient EU. And aspects.",
             "recipe not found. Check NEI?", "maintenance required: all six tools."]


def hexmix(c1, c2, t):
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def aspect_icon_pngs(assets, size=32):
    """{aspect: base64 PNG} of the real in-game icons, tinted like Thaumcraft draws them."""
    import cv2
    import numpy as np
    out = {}
    for name, (_, _, color, textures) in D.ASPECTS.items():
        for res in textures:
            try:
                if not assets.has(res):
                    continue
                img = np.array(assets.load(res), dtype=np.float32)
                tint = np.array([(color & 255), (color >> 8) & 255, (color >> 16) & 255], np.float32) / 255
                img[..., :3] *= tint
                img = cv2.resize(img, (size, size), interpolation=cv2.INTER_NEAREST)
                ok, buf = cv2.imencode(".png", np.clip(img * 255 + 0.5, 0, 255).astype(np.uint8))
                if ok:
                    out[name] = base64.b64encode(buf.tobytes()).decode()
                    break
            except Exception:
                continue
    return out


# ------------------------------------------------------------------ Joe's voice and IP
class Voice:
    """Reads lines aloud with the Windows speech synthesizer (one hidden PowerShell process)."""

    def __init__(self):
        self.proc = None
        self.lock = threading.Lock()

    def say(self, text):
        threading.Thread(target=self._say, args=(text,), daemon=True).start()

    def _say(self, text):
        import subprocess
        line = " ".join(text.replace("*", " ").split()) + "\n"
        with self.lock:
            try:
                if self.proc is None or self.proc.poll() is not None:
                    script = ("Add-Type -AssemblyName System.Speech; "
                              "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                              "while (($l = [Console]::In.ReadLine()) -ne $null) { $s.Speak($l) }")
                    self.proc = subprocess.Popen(
                        ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
                        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), text=True)
                self.proc.stdin.write(line)
                self.proc.stdin.flush()
            except (OSError, ValueError):
                self.proc = None

    def stop(self):
        with self.lock:
            if self.proc is not None:
                try:
                    self.proc.kill()
                except OSError:
                    pass
                self.proc = None


def find_ip():
    """Public IP (asks api.ipify.org), or this PC's address on the local network if that fails."""
    import socket
    import urllib.request
    try:
        with urllib.request.urlopen("https://api.ipify.org", timeout=5) as r:
            ip = r.read(64).decode().strip()
        socket.inet_aton(ip)
        return ip
    except Exception:
        pass
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))           # picks the outgoing interface; sends nothing
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return None


# ------------------------------------------------------------------ Farmer Joe (the mascot)
SKIN_FILE = "mascot_skin.png"           # next to the program: use your own skin instead
JOE_NAME = "Farmer Joe"
JOE_S = 2                               # screen px per skin px
JOE_ANGLES = list(range(-60, 61, 10))


def _png_b64(img):
    import cv2
    ok, buf = cv2.imencode(".png", img)
    return base64.b64encode(buf.tobytes()).decode()


def load_skin():
    """64x64 (or old 64x32) skin as BGRA uint8."""
    import cv2
    import numpy as np
    import tc_skin
    img = None
    path = os.path.join(APP_DIR, SKIN_FILE)
    if os.path.exists(path):
        img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if img is None or img.shape[1] != 64 or img.shape[0] not in (32, 64):
        img = cv2.imdecode(np.frombuffer(base64.b64decode(tc_skin.FARMER_JOE), np.uint8),
                           cv2.IMREAD_UNCHANGED)
    if img.ndim == 2:
        img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGRA)
    elif img.shape[2] == 3:
        img = cv2.cvtColor(img, cv2.COLOR_BGR2BGRA)
    return img


def joe_parts(skin):
    """Front view of each body part, outer layer on top, scaled up: {part: BGRA}."""
    import cv2
    import numpy as np
    legacy = skin.shape[0] == 32
    slim = not legacy and skin[20:32, 47, 3].max() == 0 and skin[20:32, 44, 3].max() > 0
    aw = 3 if slim else 4
    spec = {  # base (x, y, w, h), outer layer (x, y) or None
        "head": ((8, 8, 8, 8), (40, 8)),
        "body": ((20, 20, 8, 12), None if legacy else (20, 36)),
        "rarm": ((44, 20, aw, 12), None if legacy else (44, 36)),
        "larm": ((44, 20, aw, 12) if legacy else (36, 52, aw, 12), None if legacy else (52, 52)),
        "rleg": ((4, 20, 4, 12), None if legacy else (4, 36)),
        "lleg": ((4, 20, 4, 12) if legacy else (20, 52, 4, 12), None if legacy else (4, 52)),
    }
    out = {}
    for name, ((x, y, w, h), over) in spec.items():
        part = skin[y:y + h, x:x + w].astype(np.float32)
        part[..., 3] = 255                                   # the base layer is always opaque
        if over:
            o = skin[over[1]:over[1] + h, over[0]:over[0] + w].astype(np.float32)
            a = o[..., 3:4] / 255
            part[..., :3] = o[..., :3] * a + part[..., :3] * (1 - a)
        out[name] = cv2.resize(part.astype(np.uint8), (w * JOE_S, h * JOE_S),
                               interpolation=cv2.INTER_NEAREST)
    return out, aw


def limb_rotations(part):
    """A limb turned about the middle of its top edge, for each angle in JOE_ANGLES.
    Returns ({angle: BGRA}, pivot) - the pivot is the centre of each square image."""
    import cv2
    import numpy as np
    h, w = part.shape[:2]
    r = int(math.ceil(math.hypot(h, w / 2))) + 2
    canvas = np.zeros((2 * r, 2 * r, 4), np.uint8)
    canvas[r:r + h, r - w // 2:r - w // 2 + w] = part
    return {a: cv2.warpAffine(canvas, cv2.getRotationMatrix2D((r, r), a, 1.0), (2 * r, 2 * r),
                              flags=cv2.INTER_NEAREST, borderValue=(0, 0, 0, 0))
            for a in JOE_ANGLES}


def name_tag_png(width, height):
    """Minecraft's name plate: black at 25 % opacity."""
    import numpy as np
    img = np.zeros((height, width, 4), np.uint8)
    img[..., 3] = 64
    return _png_b64(img)


# ------------------------------------------------------------------ bouncy decorations
class Banner(tk.Canvas):
    H = 150
    G = 0.45                    # gravity, px/frame^2

    def __init__(self, master, app):
        super().__init__(master, height=self.H, bg=BG, highlightthickness=0, cursor="hand2")
        self.app = app
        self.t = 0.0
        self.w = 700
        self.icons = {}         # aspect -> PhotoImage
        self.orbs = []
        self.parts = []
        self.stars = []
        self.letters = []
        self.mood = "idle"
        self.mood_until = 0
        self.bubble = None
        self.bubble_until = 0
        self.wisp = dict(x=80.0, y=self.H - 6.0, vx=0.0, vy=0.0, squash=0.0, hop=30, cool=0, items=[],
                         walk=0.0, face=0.0)
        self.joe_img = {}       # keep PhotoImages alive
        self.title_font = tkfont.Font(family=SERIF, size=26, weight="bold")
        self.bind("<Configure>", self.on_resize)
        self.bind("<Button-1>", self.on_click)
        self.quotes = random.sample(GT_QUOTES, len(GT_QUOTES))
        self.next_quote = time.time() + random.uniform(6, 12)
        self.speech = []        # lines of the speech Joe is giving
        self.speech_next = 0.0
        self.speech_id = None
        self.chats = 0
        self.ip = None

    # ---------------- setup
    def on_resize(self, ev):
        self.w = max(ev.width, 300)
        self.delete("bg")
        steps = 22
        for i in range(steps):
            y0 = i * self.H / steps
            self.create_rectangle(0, y0, self.w, y0 + self.H / steps + 1, width=0, tags="bg",
                                  fill=hexmix("#0b0618", "#2a1650", i / (steps - 1)))
        self.create_line(0, self.H - 1, self.w, self.H - 1, fill=GOLD_DIM, tags="bg")
        self.tag_lower("bg")
        if not self.stars:
            self.build()
        else:
            for s in self.stars:
                self.coords(s["id"], *self.star_box(s))
        self.place_title()

    def star_box(self, s):
        x, y, r = s["fx"] * self.w, s["y"], s["r"]
        return x - r, y - r, x + r, y + r

    def build(self):
        rng = random.Random()
        for _ in range(46):
            s = dict(fx=rng.random(), y=rng.uniform(4, self.H - 30), r=rng.choice((0.8, 1, 1, 1.4)),
                     ph=rng.uniform(0, 6.3), sp=rng.uniform(0.5, 2.5))
            s["id"] = self.create_oval(*self.star_box(s), width=0, fill="#ffffff", tags="star")
            self.stars.append(s)
        for i in range(7):
            self.add_orb(random.choice(list(D.ASPECTS)) if self.icons else None, i)
        self.build_joe()

    def build_joe(self):
        """Farmer Joe, drawn from a Minecraft skin: legs and arms swing, the head follows you."""
        parts, aw = joe_parts(load_skin())
        self.joe_aw = aw
        P = lambda img: tk.PhotoImage(data=_png_b64(img))
        self.joe_img = {"head": P(parts["head"]), "body": P(parts["body"])}
        for limb in ("rarm", "larm", "rleg", "lleg"):
            rots = limb_rotations(parts[limb])
            self.joe_img[limb] = {a: P(im) for a, im in rots.items()}
        f = tkfont.Font(family=next((n for n in ("Minecraft", "Minecraftia", "Fixedsys")
                                     if n in tkfont.families()), "Consolas"), size=9)
        tw, th = f.measure(JOE_NAME) + 6, f.metrics("linespace") + 2
        self.joe_img["tag"] = tk.PhotoImage(data=name_tag_png(tw, th))
        self.joe_tag_h = th
        w = self.wisp
        w["shadow"] = self.create_oval(0, 0, 0, 0, width=0, fill="#0d0820", tags="joe")
        w["items"] = {k: self.create_image(0, 0, image=self.joe_img[k][0] if isinstance(self.joe_img[k], dict)
                                           else self.joe_img[k], tags="joe")
                      for k in ("rleg", "lleg", "body", "rarm", "larm", "head", "tag")}
        w["text_shadow"] = self.create_text(0, 0, text=JOE_NAME, font=f, fill="#3f3f3f", tags="joe")
        w["text"] = self.create_text(0, 0, text=JOE_NAME, font=f, fill="#ffffff", tags="joe")
        self.tag_bind("joe", "<Button-1>", lambda e: self.poke_wisp())

    def place_title(self):
        for it in self.letters:
            self.delete(it["id"])
            self.delete(it["sh"])
        self.letters = []
        text = "ThaumSolver"
        total = self.title_font.measure(text)
        x = (self.w - total) / 2
        for i, ch in enumerate(text):
            cw = self.title_font.measure(ch)
            cx = x + cw / 2
            sh = self.create_text(cx + 2, 44, text=ch, font=self.title_font, fill="#3b1d6e", tags="title")
            tid = self.create_text(cx, 42, text=ch, font=self.title_font, fill=GOLD, tags="title")
            self.letters.append(dict(id=tid, sh=sh, x=cx, i=i))
            x += cw
        self.tag_raise("title")

    def set_icons(self, icons):
        self.icons = icons
        for o in list(self.orbs):
            self.remove_orb(o)
        for i in range(9):
            self.add_orb(random.choice(list(icons)), i)

    # ---------------- orbs
    def add_orb(self, aspect, i=0, x=None, y=None):
        aspect = aspect or random.choice(D.PRIMALS)
        color = "#%06x" % D.ASPECTS[aspect][2]
        r = 18 if aspect in self.icons else 11
        o = dict(a=aspect, r=r, x=x if x is not None else random.uniform(r, self.w - r),
                 y=y if y is not None else random.uniform(-60, 20) - i * 10,
                 vx=random.choice((-1, 1)) * random.uniform(1.2, 3.2), vy=random.uniform(-2, 2))
        o["ring"] = self.create_oval(0, 0, 0, 0, fill="#2b1f4a", outline=hexmix(color, "#ffffff", 0.3),
                                     width=2, tags="orb")
        o["img"] = (self.create_image(0, 0, image=self.icons[aspect], tags="orb")
                    if aspect in self.icons else
                    self.create_oval(0, 0, 0, 0, fill=color, width=0, tags="orb"))
        for it in (o["ring"], o["img"]):
            self.tag_bind(it, "<Button-1>", lambda e, o=o: self.pop(o))
        self.orbs.append(o)
        self.draw_orb(o)
        return o

    def remove_orb(self, o):
        self.delete(o["ring"])
        self.delete(o["img"])
        self.orbs.remove(o)

    def draw_orb(self, o):
        x, y, r = o["x"], o["y"], o["r"]
        self.coords(o["ring"], x - r, y - r, x + r, y + r)
        if o["a"] in self.icons:
            self.coords(o["img"], x, y)
        else:
            k = r * 0.55
            self.coords(o["img"], x - k, y - k, x + k, y + k)

    def pop(self, o):
        color = "#%06x" % D.ASPECTS[o["a"]][2]
        self.burst(o["x"], o["y"], 14, [color, hexmix(color, "#ffffff", 0.5), GOLD_HI], speed=5)
        eng = D.ENGLISH.get(o["a"], "")
        self.say(f"{o['a'].capitalize()}!" + (f" ({eng})" if eng else ""), 2.2)
        self.remove_orb(o)
        self.event("bump", "pops")
        self.after(700, lambda: self.add_orb(random.choice(list(self.icons)) if self.icons else None,
                                             y=-30))
        return "break"

    def event(self, kind, *args):
        """Tell the app's achievement tracker (if there is one)."""
        tracker = getattr(self.app, "ach", None)
        if tracker is not None:
            return getattr(tracker, kind)(*args)

    def on_click(self, ev):
        # click on empty sky: everything jumps
        hit = self.find_overlapping(ev.x - 1, ev.y - 1, ev.x + 1, ev.y + 1)
        if any(t in ("orb", "joe", "toast") for i in hit for t in self.gettags(i)):
            return                                     # that was an aspect or Joe, not the sky
        self.event("bump", "sky")
        for o in self.orbs:
            o["vy"] = -random.uniform(7, 12)
            o["vx"] += (o["x"] - ev.x) * 0.02
        self.burst(ev.x, ev.y, 8, SPARKLE, speed=3)

    # ---------------- achievement toasts
    def toast(self, aid):
        self.toast_queue = getattr(self, "toast_queue", [])
        self.toast_queue.append(aid)
        if len(self.toast_queue) == 1:
            self._show_toast()

    def _show_toast(self):
        if not self.toast_queue:
            return
        title, _, _, _, _, icon = ACH.ACHIEVEMENTS[self.toast_queue[0]]
        W, Hh = 250, 42
        x1 = self.w - 8
        items = [self.create_rectangle(0, 0, W, Hh, fill="#212121", outline="#555555", width=2, tags="toast"),
                 self.create_rectangle(3, 3, W - 3, Hh - 3, fill="", outline="#000000", width=1, tags="toast")]
        if icon in self.icons:
            items.append(self.create_image(22, Hh / 2, image=self.icons[icon], tags="toast"))
        else:
            items.append(self.create_text(22, Hh / 2, text="★", fill=GOLD_HI, font=(SANS, 16), tags="toast"))
        font = next((n for n in ("Minecraft", "Minecraftia", "Fixedsys") if n in tkfont.families()), "Consolas")
        items.append(self.create_text(44, 13, text="Achievement get!", fill="#ffff55", anchor="w",
                                      font=(font, 9), tags="toast"))
        items.append(self.create_text(44, 29, text=title, fill="#ffffff", anchor="w", font=(font, 9),
                                      tags="toast"))
        base = [self.coords(i) for i in items]

        def place(dy):
            for i, c in zip(items, base):
                c2 = [(v + x1 - W) if k % 2 == 0 else (v + dy) for k, v in enumerate(c)]
                self.coords(i, *c2)
                self.tag_raise(i)

        calm = getattr(self.app, "calm", lambda: False)()
        steps = 1 if calm else 12

        def slide(n, down):
            t = n / steps
            dy = (-Hh - 4) * (1 - t) + 6 * t if down else 6 * (1 - t) + (-Hh - 4) * t
            place(dy)
            if n < steps:
                self.after(16, lambda: slide(n + 1, down))
            elif down:
                self.after(4200, lambda: slide(0 if not calm else steps, False))
            else:
                for i in items:
                    self.delete(i)
                self.toast_queue.pop(0)
                self.after(200, self._show_toast)
        slide(0 if not calm else steps, True)
        if not calm:
            self.burst(x1 - W / 2, 30, 20, [GOLD_HI, "#ffff55", "#ffffff"], speed=4, up=2)
            self.say(random.choice(["nice!", "achievement get!", "look at you go", "ding!",
                                    "that's going on the fridge"]), 2)

    # ---------------- particles
    def burst(self, x, y, n, colors, speed=4.0, up=0.0, life=40):
        for _ in range(n):
            a = random.uniform(0, 2 * math.pi)
            v = random.uniform(0.4, 1) * speed
            r = random.choice((1.5, 2, 2.5, 3))
            pid = self.create_oval(x - r, y - r, x + r, y + r, width=0, fill=random.choice(colors))
            self.parts.append(dict(id=pid, x=x, y=y, vx=math.cos(a) * v, vy=math.sin(a) * v - up,
                                   life=life + random.randint(-8, 12), r=r))
        if len(self.parts) > 260:                       # keep it cheap
            for p in self.parts[:-260]:
                self.delete(p["id"])
            self.parts = self.parts[-260:]

    # ---------------- wisp
    def say(self, text, secs=2.5, speak=False):
        if speak and getattr(self.app, "voice_on", lambda: False)():
            self.app.voice.say(text)
        if self.bubble:
            for it in self.bubble:
                self.delete(it)
        tid = self.create_text(0, 0, text=text, font=(SANS, 9, "bold"), fill=INK, width=250,
                               justify=tk.CENTER)
        x0, y0, x1, y1 = self.bbox(tid)
        bid = self.create_rectangle(x0 - 7, y0 - 4, x1 + 7, y1 + 4, fill=PARCH, outline=GOLD_DIM)
        tail = self.create_polygon(0, 0, 0, 0, 0, 0, fill=PARCH, outline=GOLD_DIM)
        self.tag_raise(tid)
        self.bubble = [bid, tid, tail]
        self.bubble_w = x1 - x0 + 14
        self.bubble_until = time.time() + secs

    def poke_wisp(self):
        w = self.wisp
        w["vy"] = -11
        w["vx"] = random.choice((-4, 4))
        self.burst(w["x"], w["y"] - 40, 10, ["#ffffff", GOLD_HI, "#c8a060"], speed=4)
        self.event("bump", "pokes")
        if self.speech:
            self.speech = []
            self.say(random.choice(["how rude, I was giving a speech!", "fine. no speech for you.",
                                    "heckler!"]), 2.5)
            self.next_quote = time.time() + random.uniform(20, 40)
            return "break"
        if random.random() < 0.5:
            self.say(random.choice(["hey!", "oi, I'm farming here", "that tickles", "rude.",
                                    "careful, my crops!", "howdy"]))
        else:
            self.gt_quote()
        return "break"

    def chatter(self):
        """Joe's idle talk: mostly GregTech tips, now and then your IP or a whole speech."""
        self.chats += 1
        r = random.random()
        if self.chats >= 3 and r < 0.15:
            self.start_speech()
        elif r < 0.30 and self.ip and getattr(self.app, "cfg", {}).get("joe_ip_jokes", True):
            self.say(random.choice(IP_LINES).format(ip=self.ip), 4.5, speak=True)
            self.next_quote = time.time() + random.uniform(25, 50)
        else:
            self.gt_quote()

    def start_speech(self, which=None):
        which = random.randrange(len(JFK_SPEECHES)) if which is None else which
        self.speech = list(JFK_SPEECHES[which])
        self.speech_id = which
        self.speech_next = 0.0
        self.chats = 0

    def speech_line(self):
        line = self.speech.pop(0)
        secs = len(line.split()) / 2.6 + 1.0          # about how long the voice takes
        self.say(line, secs + 0.3, speak=True)
        self.speech_next = time.time() + secs + 0.6
        if not self.speech:
            self.next_quote = self.speech_next + random.uniform(30, 60)
            self.event("unlock", "jfk")

    def gt_quote(self):
        if not self.quotes:
            self.quotes = random.sample(GT_QUOTES, len(GT_QUOTES))
        q = self.quotes.pop()
        self.say(q, 3 + len(q) / 18)
        self.event("heard_quote", q, len(GT_QUOTES))
        self.next_quote = time.time() + random.uniform(25, 50)

    def set_mood(self, mood, secs=0.0):
        self.mood = mood
        self.mood_until = time.time() + secs if secs else 0
        w = self.wisp
        if mood == "happy":
            self.say(random.choice(HAPPY_QUIPS), 2.5)
            for k in range(3):
                self.after(k * 260, lambda: self.burst(w["x"], w["y"] - 50, 26,
                                                        PRIMAL_HEX + SPARKLE, speed=6, up=4, life=55))
            for o in self.orbs:
                o["vy"] = -random.uniform(9, 14)
        elif mood == "sad":
            self.say(random.choice(SAD_QUIPS), 2.5)
        elif mood == "busy":
            self.say(random.choice(BUSY_QUIPS), 30)

    def pointer(self):
        px, py = self.winfo_pointerxy()
        return px - self.winfo_rootx(), py - self.winfo_rooty()

    def step_wisp(self, px, py):
        w, H, now = self.wisp, self.H, time.time()
        floor = H - 6
        if self.mood_until and now > self.mood_until:
            self.mood, self.mood_until = "idle", 0
            if self.bubble and self.bubble_until - now > 3:
                self.bubble_until = now
        if self.mood == "busy":                       # float in a little circle, thinking hard
            tx = self.w - 90 + 22 * math.cos(self.t * 3)
            ty = H - 16 + 6 * math.sin(self.t * 3)
            w["x"] += (tx - w["x"]) * 0.15
            w["y"] += (ty - w["y"]) * 0.15
            w["vx"] = w["vy"] = 0
            return
        w["vy"] += self.G
        w["x"] += w["vx"]
        w["y"] += w["vy"]
        if w["x"] < 20 or w["x"] > self.w - 20:
            w["vx"] = -w["vx"] * 0.7
            w["x"] = min(max(w["x"], 20), self.w - 20)
        on_floor = w["y"] >= floor
        if on_floor:
            if w["vy"] > 3:
                w["squash"] = min(1.0, w["vy"] / 10)
            w["y"], w["vy"] = floor, 0
            w["vx"] *= 0.6
            w["cool"] -= 1
            w["hop"] -= 1
            near = 0 <= px <= self.w and -40 <= py <= H + 60
            dx, dy = px - w["x"], py - (w["y"] - 40)
            if self.mood == "happy" and w["hop"] <= 0:
                w["vy"], w["hop"] = -9, 14
            elif near and w["cool"] <= 0 and math.hypot(dx, dy) < 220 and py < floor - 80:
                # he leaps at you
                h = max(20, min(floor - 40 - py, H - 80))
                w["vy"] = -math.sqrt(2 * self.G * h)
                t = -w["vy"] / self.G
                w["vx"] = max(-12, min(12, dx / t))
                w["cool"] = 40
                if random.random() < 0.35:
                    self.say(random.choice(QUIPS), 1.4)
            elif self.speech and self.mood == "idle":
                pass                                  # stands still for his speech
            elif w["hop"] <= 0 and abs(dx) > 30 and -200 < py < H + 400:
                w["vy"] = -random.uniform(4, 6.5)
                w["vx"] = max(-5, min(5, dx * 0.03))
                w["hop"] = random.randint(18, 40)
            elif w["hop"] <= 0:
                w["vy"] = -random.uniform(2, 4)       # idle bounce
                w["hop"] = random.randint(40, 90)
        w["squash"] *= 0.8

    def draw_wisp(self, px, py):
        w, u = self.wisp, JOE_S
        x, y = w["x"], w["y"] + w["squash"] * 4           # feet; dips a little on landing
        if self.mood == "sad":
            x += 3 * math.sin(self.t * 40)
        on_floor = w["y"] >= self.H - 6.5
        moving = abs(w["vx"]) > 0.4
        w["walk"] += abs(w["vx"]) * 0.35 + (0.25 if self.mood == "busy" else 0)
        swing = math.sin(w["walk"])
        if self.mood == "happy":                           # waving both arms
            arms = (-50 - 30 * math.sin(self.t * 14), 50 + 30 * math.sin(self.t * 14))
            legs = (-15 * swing, 15 * swing)
        elif self.speech and self.mood == "idle" and on_floor:   # orating: grand gestures
            arms = (-15 - 25 * abs(math.sin(self.t * 1.6)), 10 + 35 * abs(math.sin(self.t * 1.1 + 1)))
            legs = (0, 0)
        elif self.mood == "busy":                          # arms out, pondering
            arms = (-30 - 8 * math.sin(self.t * 4), 30 + 8 * math.sin(self.t * 4))
            legs = (10 * swing, -10 * swing)
        elif not on_floor:                                 # mid-jump: flail
            arms = (-45, 45)
            legs = (-20, 20)
        elif moving:
            arms, legs = (35 * swing, -35 * swing), (-35 * swing, 35 * swing)
        else:                                              # standing: arms sway a little
            b = 4 * math.sin(self.t * 1.7)
            arms, legs = (-3 - b, 3 + b), (0, 0)
        snap = lambda a: max(JOE_ANGLES[0], min(JOE_ANGLES[-1], int(round(a / 10.0)) * 10))
        it, img = w["items"], self.joe_img
        hip, shoulder = y - 12 * u, y - 24 * u
        aw = self.joe_aw
        for key, ang, dx, py_ in (("rleg", legs[0], -2, hip), ("lleg", legs[1], 2, hip),
                                  ("rarm", arms[0], -(4 + aw / 2), shoulder),
                                  ("larm", arms[1], 4 + aw / 2, shoulder)):
            self.itemconfigure(it[key], image=img[key][snap(ang)])
            self.coords(it[key], x + dx * u, py_)
        self.coords(it["body"], x, y - 18 * u)
        # the head turns a little toward you
        w["face"] += (max(-1.0, min(1.0, (px - x) / 150)) - w["face"]) * 0.2
        hx, hy = x + w["face"] * u, y - 28 * u + (u if (self.t % 4.0) < 0.12 else 0)
        self.coords(it["head"], hx, hy)
        ty = y - 32 * u - 4 - self.joe_tag_h / 2
        self.coords(it["tag"], x, ty)
        self.coords(w["text_shadow"], x + 1, ty + 1)
        self.coords(w["text"], x, ty)
        lift = max(0.0, (self.H - 6) - w["y"])
        sw = max(6, 14 - lift / 6) * u / 2
        self.coords(w["shadow"], x - sw, self.H - 7, x + sw, self.H - 3)
        self.tag_raise("joe")
        for k in ("rleg", "lleg", "body", "rarm", "larm", "head", "tag"):
            self.tag_raise(it[k])
        self.tag_raise(w["text_shadow"])
        self.tag_raise(w["text"])
        head_top = ty - self.joe_tag_h / 2
        if self.bubble:
            if time.time() > self.bubble_until:
                for b in self.bubble:
                    self.delete(b)
                self.bubble = None
            else:
                bid, tid, tail = self.bubble
                bw = self.bubble_w
                th = self.bbox(tid)[3] - self.bbox(tid)[1]
                by = head_top - 10 - th / 2
                if by - th / 2 - 4 >= 2:                   # room above his name tag
                    bx = min(max(x, bw / 2 + 4), self.w - bw / 2 - 4)
                    self.coords(tid, bx, by)
                    x0, y0, x1, y1 = self.bbox(tid)
                    self.coords(tail, x - 4, y1 + 3, x + 4, y1 + 3, x, head_top - 2)
                else:                                      # beside his head
                    side = 1 if x + 30 + bw < self.w else -1
                    bx = x + side * (24 + bw / 2)
                    by = min(max(hy - 6, th / 2 + 6), self.H - th / 2 - 8)
                    self.coords(tid, bx, by)
                    x0, y0, x1, y1 = self.bbox(tid)
                    ex = x0 - 7 if side > 0 else x1 + 7
                    self.coords(tail, ex, by - 4, ex, by + 4, x + side * 10, hy)
                self.coords(bid, x0 - 7, y0 - 4, x1 + 7, y1 + 4)
                for b in (bid, tail, tid):
                    self.tag_raise(b)

    # ---------------- frame
    def tick(self, calm):
        self.t += 1 / 30
        if calm:
            return
        H = self.H
        px, py = self.pointer()
        for s in self.stars:
            b = 0.5 + 0.5 * math.sin(self.t * s["sp"] + s["ph"])
            self.itemconfigure(s["id"], fill=hexmix("#3d2a66", "#ffffff", b))
        for L in self.letters:
            dy = 4 * math.sin(self.t * 3 + L["i"] * 0.55)
            self.coords(L["id"], L["x"], 42 + dy)
            self.coords(L["sh"], L["x"] + 2, 44 + dy)
            self.itemconfigure(L["id"], fill=hexmix(GOLD, GOLD_HI, 0.5 + 0.5 * math.sin(self.t * 2 + L["i"])))
        for o in self.orbs:
            o["vy"] += self.G
            # orbs shy away from the pointer
            dx, dy = o["x"] - px, o["y"] - py
            d2 = dx * dx + dy * dy
            if d2 < 60 * 60:
                f = 0.9 * (1 - math.sqrt(d2) / 60)
                d = math.sqrt(d2) or 1
                o["vx"] += dx / d * f
                o["vy"] += dy / d * f
            o["x"] += o["vx"]
            o["y"] += o["vy"]
            r = o["r"]
            if o["x"] < r:
                o["x"], o["vx"] = r, abs(o["vx"])
            elif o["x"] > self.w - r:
                o["x"], o["vx"] = self.w - r, -abs(o["vx"])
            if o["y"] > H - 2 - r:
                o["y"] = H - 2 - r
                o["vy"] = -abs(o["vy"]) * 0.82
                if abs(o["vy"]) < 4.5:
                    o["vy"] = -random.uniform(6, 10)          # never let them rest
                o["vx"] = max(-5, min(5, o["vx"] * 0.98 + random.uniform(-0.4, 0.4)))
            self.draw_orb(o)
        alive = []
        for p in self.parts:
            p["vy"] += 0.18
            p["vx"] *= 0.98
            p["x"] += p["vx"]
            p["y"] += p["vy"]
            p["life"] -= 1
            if p["life"] <= 0 or p["y"] > H + 10:
                self.delete(p["id"])
                continue
            r = p["r"] * min(1, p["life"] / 15)
            self.coords(p["id"], p["x"] - r, p["y"] - r, p["x"] + r, p["y"] + r)
            alive.append(p)
        self.parts = alive
        self.step_wisp(px, py)
        self.draw_wisp(px, py)
        self.tag_raise("toast")
        now = time.time()
        if self.speech and self.mood == "idle" and now > self.speech_next:
            self.speech_line()
        elif self.mood == "idle" and now > self.next_quote and not self.bubble and not self.speech:
            self.chatter()
        if random.random() < 0.02:                           # ambient twinkle near the title
            self.burst(random.uniform(self.w * 0.3, self.w * 0.7), random.uniform(25, 60), 2,
                       SPARKLE, speed=1, life=25)


class BouncyButton(tk.Frame):
    """A flat themed button that hops when you hover it and squishes when clicked."""

    def __init__(self, master, text, command, accent=False, small=False):
        super().__init__(master, bg=PANEL)
        self.command = command
        self.base = PANEL_HI if not accent else "#5a3d12"
        self.hover = "#46327a" if not accent else "#80581a"
        self.fg = GOLD if accent else TEXT
        f = (SERIF if accent else SANS, 11 if accent else 9, "bold")
        self.lbl = tk.Label(self, text=text, bg=self.base, fg=self.fg, font=f, cursor="hand2",
                            padx=12 if not small else 8, pady=5, bd=1, relief=tk.SOLID,
                            highlightthickness=0)
        self.lbl.configure(highlightbackground=GOLD_DIM)
        w, h = self.lbl.winfo_reqwidth(), self.lbl.winfo_reqheight()
        self.configure(width=w, height=h + 9)
        self.lbl.place(x=0, y=7)
        self.anim = None
        self.lbl.bind("<Enter>", self.enter)
        self.lbl.bind("<Leave>", lambda e: self.lbl.configure(bg=self.base))
        self.lbl.bind("<ButtonPress-1>", lambda e: self.lbl.place_configure(y=9))
        self.lbl.bind("<ButtonRelease-1>", self.release)

    def enter(self, _e):
        self.lbl.configure(bg=self.hover)
        if getattr(self.master, "calm", lambda: False)() or self.anim:
            return
        self.bounce(0)

    def bounce(self, n):
        y = 7 - 7 * abs(math.sin(n * 0.45)) * math.exp(-n * 0.12)
        self.lbl.place_configure(y=round(y))
        if n < 28:
            self.anim = self.after(16, lambda: self.bounce(n + 1))
        else:
            self.anim = None
            self.lbl.place_configure(y=7)

    def release(self, e):
        self.lbl.place_configure(y=7)
        if 0 <= e.x < self.lbl.winfo_width() and 0 <= e.y < self.lbl.winfo_height():
            self.command()


class KeyCap(tk.Frame):
    """Shows one hotkey; click it, then press the new key combination."""

    def __init__(self, master, app, job, label):
        super().__init__(master, bg=PANEL)
        self.app, self.job = app, job
        tk.Label(self, text=label, bg=PANEL, fg=MUTED, font=(SANS, 9)).pack(side=tk.LEFT, padx=(0, 5))
        self.cap = tk.Label(self, bg="#0f0a1d", fg=GOLD, font=("Consolas", 10, "bold"), padx=9, pady=2,
                            relief=tk.RAISED, bd=2, cursor="hand2", width=12)
        self.cap.pack(side=tk.LEFT)
        self.cap.bind("<Button-1>", lambda e: app.start_rebind(self))
        self.refresh()

    def refresh(self, text=None, waiting=False):
        if text is None:
            text = A.pretty_hotkey(self.app.cfg, self.job)
        self.cap.configure(text=text, fg=AMBER if waiting else GOLD,
                           bg="#2a1a08" if waiting else "#0f0a1d",
                           relief=tk.SUNKEN if waiting else tk.RAISED)


TK_KEYS = {"Return": "enter", "Prior": "page_up", "Next": "page_down", "BackSpace": "backspace",
           "Delete": "delete", "Insert": "insert", "Home": "home", "End": "end", "Pause": "pause",
           "Scroll_Lock": "scroll_lock", "Print": "print_screen", "space": "space", "Tab": "tab",
           "Up": "up", "Down": "down", "Left": "left", "Right": "right"}
TK_MODS = {"Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R", "Win_L", "Win_R",
           "Caps_Lock", "Num_Lock", "App"}


def tk_event_hotkey(ev):
    """Tk key event -> (mods, key) in the same naming the global listener uses, or None."""
    if ev.keysym in TK_MODS:
        return None
    mods = set()
    if ev.state & 0x1:
        mods.add("shift")
    if ev.state & 0x4:
        mods.add("ctrl")
    if ev.state & 0x20000:
        mods.add("alt")
    vk = ev.keycode                                # on Windows this is the virtual-key code
    if 0x30 <= vk <= 0x39 or 0x41 <= vk <= 0x5A:
        key = chr(vk).lower()
    elif 0x60 <= vk <= 0x69:
        key = f"num{vk - 0x60}"
    elif 0x70 <= vk <= 0x87:
        key = f"f{vk - 0x6F}"
    elif ev.keysym in TK_KEYS:
        key = TK_KEYS[ev.keysym]
    elif ev.char and ev.char.isprintable() and not mods - {"shift"}:
        key = ev.char.lower()
    else:
        return None
    return frozenset(mods), key


# ------------------------------------------------------------------ the app
class App:
    def __init__(self, root):
        self.root = root
        self.cfg = A.load_cfg()
        self.session = None
        self.jobs = queue.Queue()
        self.logs = queue.Queue()
        self.busy = False
        self.rebinding = None
        self.matcher = None
        self.calm_var = tk.BooleanVar(value=bool(self.cfg.get("gui_calm", False)))
        self.voice_var = tk.BooleanVar(value=bool(self.cfg.get("joe_voice", True)))
        self.voice = Voice()
        self.unlocks = queue.Queue()
        self.ach = ACH.Tracker(on_unlock=self.unlocks.put)
        self.ach_win = None
        self.tip_i = random.randrange(len(TIPS))

        root.title(TITLE)
        root.geometry("780x620")
        root.minsize(620, 480)
        root.configure(bg=BG)

        self.banner = Banner(root, self)
        self.banner.pack(fill=tk.X)

        body = tk.Frame(root, bg=PANEL, padx=14, pady=10, highlightthickness=1,
                        highlightbackground=GOLD_DIM)
        body.pack(fill=tk.BOTH, expand=True, padx=12, pady=(10, 0))
        body.calm = self.calm

        top = tk.Frame(body, bg=PANEL)
        top.pack(fill=tk.X)
        self.status = tk.StringVar(value="Starting...")
        self.status_color = AMBER
        self.dot = tk.Label(top, text="✦", fg=AMBER, bg=PANEL, font=(SERIF, 16))
        self.dot.pack(side=tk.LEFT)
        tk.Label(top, textvariable=self.status, font=(SERIF, 12, "bold"), anchor="w", bg=PANEL,
                 fg=TEXT).pack(side=tk.LEFT, padx=6, fill=tk.X, expand=True)
        tk.Checkbutton(top, text="Calm mode", variable=self.calm_var, command=self.save_calm,
                       bg=PANEL, fg=MUTED, selectcolor="#0f0a1d", activebackground=PANEL,
                       activeforeground=GOLD, font=(SANS, 9), bd=0, highlightthickness=0
                       ).pack(side=tk.RIGHT)
        tk.Checkbutton(top, text="Joe's voice", variable=self.voice_var, command=self.save_voice,
                       bg=PANEL, fg=MUTED, selectcolor="#0f0a1d", activebackground=PANEL,
                       activeforeground=GOLD, font=(SANS, 9), bd=0, highlightthickness=0
                       ).pack(side=tk.RIGHT, padx=(0, 10))

        keys = tk.Frame(body, bg=PANEL, pady=6)
        keys.pack(fill=tk.X)
        tk.Label(keys, text="Hotkeys", bg=PANEL, fg=GOLD, font=(SERIF, 10, "bold")).pack(
            side=tk.LEFT, padx=(0, 10))
        self.caps = [KeyCap(keys, self, "solve", "Solve"),
                     KeyCap(keys, self, "preview", "Preview"),
                     KeyCap(keys, self, "capture", "Capture")]
        for c in self.caps:
            c.pack(side=tk.LEFT, padx=(0, 12))
        reset = tk.Label(keys, text="reset", bg=PANEL, fg=MUTED, font=(SANS, 9, "underline"),
                         cursor="hand2")
        reset.pack(side=tk.LEFT)
        reset.bind("<Button-1>", lambda e: self.reset_hotkeys())

        bar = tk.Frame(body, bg=PANEL)
        bar.pack(fill=tk.X)
        bar.calm = self.calm
        for text, cmd, accent in [("Solve", lambda: self.countdown("solve"), True),
                                  ("Preview", lambda: self.countdown("preview"), True),
                                  ("Debug capture", lambda: self.submit("capture"), False),
                                  ("Check setup", lambda: self.submit("doctor"), False),
                                  ("Minecraft folder...", self.pick_folder, False),
                                  ("Open folder", self.open_folder, False),
                                  ("Achievements", self.show_achievements, False)]:
            BouncyButton(bar, text, cmd, accent=accent).pack(side=tk.LEFT, padx=(0, 7))

        self.log_box = scrolledtext.ScrolledText(
            body, height=12, font=("Consolas", 9), wrap=tk.WORD, state=tk.DISABLED, padx=10, pady=6,
            bg=PARCH, fg=INK, insertbackground=INK, relief=tk.FLAT, bd=0,
            highlightthickness=2, highlightbackground=GOLD_DIM, highlightcolor=GOLD_DIM)
        self.log_box.pack(fill=tk.BOTH, expand=True, pady=(8, 0))
        self.log_box.vbar.configure(bg=PANEL_HI, troughcolor=PANEL, activebackground=GOLD_DIM, bd=0)
        self.log_box.tag_config("err", foreground="#9b1c31")
        self.log_box.tag_config("ok", foreground="#1f6b3a", font=("Consolas", 9, "bold"))
        self.log_box.tag_config("note", foreground="#7a5a2a", font=("Consolas", 9, "italic"))
        self.log_box.tag_config("ach", foreground="#8a6a00", font=("Consolas", 9, "bold"))

        self.tip = tk.Label(root, text="", bg=BG, fg=MUTED, font=(SERIF, 9, "italic"), anchor="w",
                            padx=14, pady=6)
        self.tip.pack(fill=tk.X)
        self.next_tip()

        root.bind("<KeyPress>", self.on_key)
        threading.Thread(target=self.worker, daemon=True).start()
        self.start_hotkeys()
        self.submit("init")
        self.ach.unlock("launch")
        if self.cfg.get("joe_ip_jokes", True):
            threading.Thread(target=lambda: setattr(self.banner, "ip", find_ip()), daemon=True).start()
        root.protocol("WM_DELETE_WINDOW", self.quit)
        root.after(100, self.pump)
        root.after(33, self.animate)
        if not self.calm():
            root.after(30, self.drop_in)

    # ------------------------------------------------------------ decoration plumbing
    def calm(self):
        return bool(self.calm_var.get())

    def voice_on(self):
        return bool(self.voice_var.get()) and not self.calm()

    def save_voice(self):
        self.save_settings(joe_voice=bool(self.voice_var.get()))
        if not self.voice_var.get():
            self.voice.stop()

    def quit(self):
        self.voice.stop()
        self.root.destroy()

    def save_calm(self):
        self.save_settings(gui_calm=self.calm())
        if self.calm():
            self.voice.stop()
            self.banner.speech = []
            self.ach.unlock("calm")
            self.log("Calm mode on. Farmer Joe went back to his field.", "note")
        else:
            self.log("Calm mode off. Here they come.", "note")
            self.banner.say("we're back!!", 2)

    def animate(self):
        t0 = time.perf_counter()
        try:
            if self.root.state() != "iconic":
                self.banner.tick(self.calm())
                if not self.calm():
                    p = 0.5 + 0.5 * math.sin(self.banner.t * (8 if self.busy else 2.5))
                    self.dot.configure(fg=hexmix(PANEL, self.status_color, 0.45 + 0.55 * p))
                else:
                    self.dot.configure(fg=self.status_color)
        except tk.TclError:
            return
        spent = int((time.perf_counter() - t0) * 1000)
        self.root.after(max(10, 33 - spent), self.animate)

    def drop_in(self):
        """The window falls into place and bounces."""
        self.root.update_idletasks()
        g = self.root.geometry()               # WxH+X+Y
        try:
            size, x, y = g.split("+")[0], int(g.split("+")[1]), int(g.split("+")[2])
        except (IndexError, ValueError):
            return
        frames = []
        for n in range(34):
            off = -140 * abs(math.cos(n * 0.28)) * math.exp(-n * 0.11)
            frames.append(round(off))
        frames.append(0)

        def go(i=0):
            if i < len(frames):
                self.root.geometry(f"{size}+{x}+{y + frames[i]}")
                self.root.after(16, lambda: go(i + 1))
        go()

    def next_tip(self):
        self.tip_i = (self.tip_i + 1) % len(TIPS)
        self.tip.configure(text="✧ " + TIPS[self.tip_i])
        self.root.after(9000, self.next_tip)

    # ------------------------------------------------------------ hotkeys
    def start_hotkeys(self):
        try:
            def on_job(job):
                if not self.busy and self.rebinding is None:
                    self.jobs.put(job)
            self.matcher = A.listen(self.cfg, on_job)
        except Exception as e:
            self.log(f"Hotkeys unavailable ({e!r}); use the buttons instead.", "err")

    def start_rebind(self, cap):
        if self.rebinding:
            self.rebinding.refresh()
        self.rebinding = cap
        cap.refresh("press keys...", waiting=True)
        self.root.focus_force()
        self.banner.say("press a key!", 3)

    def on_key(self, ev):
        cap = self.rebinding
        if cap is None:
            return
        if ev.keysym == "Escape":
            self.rebinding = None
            cap.refresh()
            return "break"
        hk = tk_event_hotkey(ev)
        if hk is None:
            mods = [m for m, bit in (("Ctrl", 0x4), ("Shift", 0x1), ("Alt", 0x20000)) if ev.state & bit]
            extra = {"Control_L": "Ctrl", "Control_R": "Ctrl", "Shift_L": "Shift", "Shift_R": "Shift",
                     "Alt_L": "Alt", "Alt_R": "Alt"}.get(ev.keysym)
            if extra and extra not in mods:
                mods.append(extra)
            cap.refresh("+".join(mods) + "+..." if mods else "press keys...", waiting=True)
            return "break"
        mods, key = hk
        text = "+".join([m for m in A.MODIFIERS if m in mods] + [key])
        for other in self.caps:
            if other is not cap:
                try:
                    if A.parse_hotkey(self.cfg[f"hotkey_{other.job}"]) == hk:
                        self.log(f"{A.format_hotkey(*hk)} is already the {other.job} hotkey - "
                                 "pick another key.", "err")
                        self.banner.set_mood("sad", 1.5)
                        return "break"
                except ValueError:
                    pass
        self.rebinding = None
        self.cfg[f"hotkey_{cap.job}"] = text
        self.save_settings(**{f"hotkey_{cap.job}": text})
        if self.matcher:
            self.matcher.set_cfg(self.cfg)
        cap.refresh()
        self.log(f"{cap.job.capitalize()} hotkey is now {A.format_hotkey(*hk)}.", "ok")
        self.ach.unlock("rewire")
        if not mods and (len(key) == 1 or key in ("space", "tab", "enter")):
            self.log("Heads up: that key also does things in Minecraft (it still triggers the solver "
                     "while you play). F-keys or Ctrl+something are safer.", "note")
        self.banner.burst(self.banner.wisp["x"], self.banner.wisp["y"], 18, SPARKLE, speed=5, up=2)
        return "break"

    def reset_hotkeys(self):
        new = {f"hotkey_{j}": A.DEFAULT_CFG[f"hotkey_{j}"] for j in A.HOTKEY_JOBS}
        self.cfg.update(new)
        self.save_settings(**new)
        if self.matcher:
            self.matcher.set_cfg(self.cfg)
        self.rebinding = None
        for c in self.caps:
            c.refresh()
        self.log("Hotkeys reset: " + A.hotkey_text(self.cfg) + ".", "ok")

    def save_settings(self, **kv):
        try:
            cfg = A.load_cfg()
            cfg.update(kv)
            with open(A.CFG_FILE, "w") as f:
                json.dump(cfg, f, indent=2)
        except Exception as e:
            self.log(f"Couldn't save settings: {e!r}", "err")

    # ------------------------------------------------------------ logging (thread-safe)
    def log(self, text, tag=None):
        self.logs.put((text, tag))

    def pump(self):
        while not self.unlocks.empty():
            aid = self.unlocks.get()
            title, desc = ACH.ACHIEVEMENTS[aid][:2]
            self.log(f"Achievement get: {title} - {desc}", "ach")
            self.banner.toast(aid)
            self.refresh_achievements()
        while not self.logs.empty():
            text, tag = self.logs.get()
            if tag is None:
                low = text.lower()
                tag = ("err" if any(w in low for w in ("can't", "could not", "couldn't", "missing",
                                                       "error", "not found", "didn't", "ran out",
                                                       "aborted", "no research"))
                       else "ok" if low.startswith(("done", "ready", "note already")) else None)
                if tag == "err":
                    self.banner.set_mood("sad", 1.8)
                elif low.startswith(("done", "note already")):
                    self.banner.set_mood("happy", 2.2)
            self.log_box.configure(state=tk.NORMAL)
            self.log_box.insert(tk.END, text + "\n", tag or ())
            self.log_box.see(tk.END)
            self.log_box.configure(state=tk.DISABLED)
        self.root.after(100, self.pump)

    def set_status(self, text, color):
        def apply():
            self.status.set(text)
            self.status_color = color
        self.root.after(0, apply)

    # ------------------------------------------------------------ jobs
    def submit(self, job):
        if self.busy and job != "init":
            self.log("Busy - wait for the current job to finish.")
            return
        self.jobs.put(job)

    def countdown(self, job):
        self.submit("countdown_" + job)

    def worker(self):
        while True:
            job = self.jobs.get()
            self.busy = True
            if job != "init":
                self.root.after(0, lambda: self.banner.set_mood("busy"))
            try:
                self.run_job(job)
            except A.NotReady as e:
                self.log(str(e))
                if "Missing aspects" in str(e):
                    self.ach.unlock("missing")
                self.ready_status()
            except BaseException as e:          # SystemExit from setup problems included
                if type(e).__name__ == "FailSafeException":
                    self.log("Aborted (mouse in screen corner).")
                    self.ach.unlock("estop")
                else:
                    self.ach.unlock("boom")
                    msg = str(e) if isinstance(e, SystemExit) else repr(e)
                    self.log("Error: " + msg, "err")
                    self.save_error()
                self.ready_status()
            finally:
                self.busy = False
                self.root.after(0, self.end_busy)
                while not self.jobs.empty() and self.jobs.queue[0] != "init":
                    self.jobs.get()             # drop key presses made while busy

    def end_busy(self):
        if self.banner.mood == "busy":
            self.banner.mood = "idle"
            self.banner.bubble_until = 0

    def run_job(self, job):
        if job == "init":
            self.set_status("Loading game textures...", AMBER)
            self.cfg = A.load_cfg()
            A.dpi_aware()
            self.session = None
            self.session = A.Session(self.cfg, log=self.log)
            self.session.renderer(2)            # load icons now so the first solve is quick
            self.ready_status()
            self.log(f"Ready. Found {self.session.mc_dir}")
            self.log("Hotkeys: " + A.hotkey_text(self.cfg) + "  (click a key cap above to change one)",
                     "note")
            try:
                pngs = aspect_icon_pngs(self.session.assets)
                if pngs:
                    self.root.after(0, lambda: self.load_icons(pngs))
            except Exception:
                pass                            # decoration only
            return
        if self.session is None:
            raise A.NotReady("Setup isn't finished - fix the problem above (Minecraft folder...) "
                             "and press Check setup.")
        if job.startswith("countdown_"):
            job = job.split("_", 1)[1]
            for n in (3, 2, 1):
                self.set_status(f"Click into Minecraft... {n}", AMBER)
                time.sleep(1)
        if job == "doctor":
            A.doctor(self.cfg, log=self.log, session=self.session)
            self.ready_status()
            return
        self.set_status({"solve": "Solving...", "preview": "Reading...", "capture": "Capturing..."}[job],
                        "#7fb8ff")
        if job == "capture":
            self.session.capture()
            self.ach.bump("captures")
        else:
            self.session.last_run = {}
            ok = self.session.run(execute=(job == "solve"))
            last = self.session.last_run
            if job == "preview" and ok:
                self.ach.bump("previews")
            if last.get("already"):
                self.ach.unlock("already")
            elif job == "solve" and last.get("solved"):
                self.ach.solved(last["placements"], last["anchors"])
        self.ready_status()

    def load_icons(self, pngs):
        icons = {}
        for name, data in pngs.items():
            try:
                icons[name] = tk.PhotoImage(data=data)
            except tk.TclError:
                pass
        if icons:
            self.banner.set_icons(icons)

    def ready_status(self):
        if self.session is None:
            self.set_status("Setup problem - see below", RED)
            return
        found = self.session.window.find()
        self.set_status("Ready" + (f" - {self.session.window.title}" if found else
                                   " - Minecraft window not found yet"), GREEN if found else AMBER)

    def save_error(self):
        try:
            os.makedirs(os.path.join(APP_DIR, "debug"), exist_ok=True)
            with open(os.path.join(APP_DIR, "debug", "error.log"), "a", encoding="utf8") as f:
                f.write(time.strftime("%Y-%m-%d %H:%M:%S\n") + traceback.format_exc() + "\n")
        except Exception:
            pass

    # ------------------------------------------------------------ buttons
    def pick_folder(self):
        d = filedialog.askdirectory(title="Choose your GTNH .minecraft folder (the one with 'mods' in it)")
        if not d:
            return
        if not os.path.isdir(os.path.join(d, "mods")):
            self.log(f"{d} has no 'mods' folder - pick the instance's .minecraft folder.", "err")
            return
        self.save_settings(minecraft_dir=d)
        self.log(f"Minecraft folder set to {d}")
        self.submit("init")

    def open_folder(self):
        os.startfile(APP_DIR)

    # ------------------------------------------------------------ achievements window
    def show_achievements(self):
        if self.ach_win is not None and self.ach_win.winfo_exists():
            self.ach_win.lift()
            return
        win = self.ach_win = tk.Toplevel(self.root)
        win.title("Achievements")
        win.geometry("520x560")
        win.configure(bg=BG)
        self.ach_head = tk.Label(win, bg=BG, fg=GOLD, font=(SERIF, 14, "bold"), pady=8)
        self.ach_head.pack(fill=tk.X)
        self.ach_text = scrolledtext.ScrolledText(win, bg=PANEL, fg=TEXT, relief=tk.FLAT, bd=0, padx=12,
                                                  pady=8, wrap=tk.WORD, cursor="arrow",
                                                  highlightthickness=1, highlightbackground=GOLD_DIM)
        self.ach_text.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 12))
        t = self.ach_text
        t.tag_config("title", font=(SERIF, 11, "bold"), foreground=GOLD_HI)
        t.tag_config("locked", font=(SERIF, 11, "bold"), foreground="#6c6190")
        t.tag_config("desc", font=(SANS, 9), foreground=TEXT, lmargin1=40, lmargin2=40)
        t.tag_config("dim", font=(SANS, 9), foreground="#6c6190", lmargin1=40, lmargin2=40)
        t.tag_config("when", font=(SANS, 8, "italic"), foreground=MUTED)
        t.tag_config("gap", font=(SANS, 4))
        self.refresh_achievements()

    def refresh_achievements(self):
        if self.ach_win is None or not self.ach_win.winfo_exists():
            return
        got, total = self.ach.count()
        self.ach_head.configure(text=f"Achievements  {got} / {total}")
        t = self.ach_text
        t.configure(state=tk.NORMAL)
        t.delete("1.0", tk.END)
        icons = self.banner.icons
        order = sorted(ACH.ACHIEVEMENTS, key=lambda a: not self.ach.unlocked(a))
        for aid in order:
            title, desc, stat, need, secret, icon = ACH.ACHIEVEMENTS[aid]
            done = self.ach.unlocked(aid)
            hidden = secret and not done
            if icon in icons and done:
                t.image_create(tk.END, image=icons[icon], padx=4)
            else:
                t.insert(tk.END, " ★ " if done else " ? ", "title" if done else "locked")
            t.insert(tk.END, "  " + ("???" if hidden else title), "title" if done else "locked")
            if done:
                t.insert(tk.END, "   " + self.ach.when(aid), "when")
            t.insert(tk.END, "\n")
            line = "Secret achievement." if hidden else desc
            if stat and not done and need > 1 and not hidden:
                line += f"  ({min(self.ach.stat(stat), need)} / {need})"
            t.insert(tk.END, line + "\n", "desc" if done else "dim")
            t.insert(tk.END, "\n", "gap")
        t.configure(state=tk.DISABLED)


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
