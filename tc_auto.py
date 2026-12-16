"""
Thaumcraft research auto-solver for GT New Horizons.

Reads the Research Table straight off the Minecraft window (no calibration, no labelling),
solves the note and drags the aspects in.

  python tc_auto.py              hotkeys: F8 solve, F7 preview, F9 save a debug capture
  python tc_auto.py solve        solve once, after a 3 s countdown
  python tc_auto.py preview      read + plan once, no aspects placed
  python tc_auto.py capture      save a screenshot and what was read, for troubleshooting
  python tc_auto.py doctor       show what it detected (install, GUI scale, window)
  python tc_auto.py selftest     offline test of the reader and solver
  python tc_auto.py chain ignis aqua 3     the plain chain calculator

Emergency stop: fling the mouse into a screen corner, or Ctrl+C here.
"""
import ctypes
import json
import os
import re
import sys
import time

import cv2
import numpy as np

import tc_assets
import tc_solver as S
import tc_vision as V

from tc_paths import APP_DIR as HERE
CFG_FILE = os.path.join(HERE, "config.json")
DEBUG_DIR = os.path.join(HERE, "debug")

DEFAULT_CFG = {
    "minecraft_dir": "",              # empty = find it automatically
    "window_title": r"^(GT: New Horizons|Minecraft)",
    "hotkey_solve": "f8",
    "hotkey_preview": "f7",
    "hotkey_capture": "f9",
    "avoid": [],                      # aspects to use only as a last resort, e.g. ["alienis"]
    "never_use": [],                  # aspects never to place
    "drag_hold": 0.04,                # seconds between press, move and release
    "drag_move": 0.05,
    "after_drop": 0.04,
    "verify": True,                   # read the note again after placing
    "retries": 2,
    "gui_scale": None,                # override the GUI scale from options.txt
    "gui_calm": False,                # True = switch off the window's animations
    "joe_voice": True,                # Farmer Joe reads his speeches aloud (Windows voice)
    "joe_ip_jokes": True,             # Joe sometimes says your public IP (asks api.ipify.org)
    # recognition thresholds (0-255 colour error); see README before changing
    "frame_error": 20,
    "max_icon_error": 30,
    "icon_margin": 6,
    "empty_hex_error": 20,
    "empty_slot_error": 16,
}


def load_cfg():
    cfg = dict(DEFAULT_CFG)
    if os.path.exists(CFG_FILE):
        with open(CFG_FILE) as f:
            user = json.load(f)
        cfg.update(user)
        if any(k not in user for k in DEFAULT_CFG):          # add new settings, keep the user's
            with open(CFG_FILE, "w") as f:
                json.dump({**DEFAULT_CFG, **user}, f, indent=2)
    else:
        with open(CFG_FILE, "w") as f:
            json.dump(DEFAULT_CFG, f, indent=2)
    return cfg


def pretty(a):
    return f"{a.capitalize()} ({S.ENGLISH[a]})" if a in S.ENGLISH else a


# ------------------------------------------------------------------ Windows helpers
def dpi_aware():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


class Window:
    def __init__(self, title_regex):
        self.rx = re.compile(title_regex)
        self.hwnd = None

    def find(self):
        import ctypes.wintypes as W
        user32 = ctypes.windll.user32
        found = []

        @ctypes.WINFUNCTYPE(ctypes.c_bool, W.HWND, W.LPARAM)
        def cb(hwnd, _):
            if user32.IsWindowVisible(hwnd):
                n = user32.GetWindowTextLengthW(hwnd)
                buf = ctypes.create_unicode_buffer(n + 1)
                user32.GetWindowTextW(hwnd, buf, n + 1)
                if self.rx.search(buf.value):
                    found.append((hwnd, buf.value))
            return True
        user32.EnumWindows(cb, 0)
        self.hwnd = found[0][0] if found else None
        self.title = found[0][1] if found else None
        return self.hwnd

    def is_foreground(self):
        return self.hwnd and ctypes.windll.user32.GetForegroundWindow() == self.hwnd

    def client_rect(self):
        import ctypes.wintypes as W
        r = W.RECT()
        ctypes.windll.user32.GetClientRect(self.hwnd, ctypes.byref(r))
        pt = W.POINT(0, 0)
        ctypes.windll.user32.ClientToScreen(self.hwnd, ctypes.byref(pt))
        return pt.x, pt.y, r.right, r.bottom

    def grab(self):
        import mss
        x, y, w, h = self.client_rect()
        if w <= 0 or h <= 0:
            raise NotReady("The Minecraft window is minimised.")
        with mss.mss() as sct:
            img = np.array(sct.grab({"left": x, "top": y, "width": w, "height": h}))[:, :, :3]
        return np.ascontiguousarray(img), (x, y)


class NotReady(Exception):
    pass


_gui = None


def gui():
    global _gui
    if _gui is None:
        import pyautogui
        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0.0
        _gui = pyautogui
    return _gui


# ------------------------------------------------------------------ the solver session
class Session:
    def __init__(self, cfg=None, log=print):
        dpi_aware()
        self.cfg = cfg or load_cfg()
        self.log = log
        self.mc_dir = tc_assets.find_minecraft_dir(self.cfg)
        self.assets = tc_assets.Assets(self.mc_dir)
        self.window = Window(self.cfg["window_title"])
        self._renderers = {}

    def renderer(self, s):
        if s not in self._renderers:
            self._renderers[s] = V.Renderer(self.assets, s, warn=self.log)
        return self._renderers[s]

    def options(self):
        o = tc_assets.read_options(self.mc_dir)
        scale = self.cfg["gui_scale"] or int(o.get("guiScale", "0") or 0)
        unicode = o.get("forceUnicodeFont") == "true" or o.get("lang", "en_US")[:2] in ("zh", "ja", "ko")
        return scale, unicode

    # -------------------------------------------------------------- reading
    def scan(self, require_foreground=True):
        if not self.window.find():
            raise NotReady("Can't find the Minecraft window (title should match "
                           f"{self.cfg['window_title']!r} in config.json).")
        if require_foreground and not self.window.is_foreground():
            raise NotReady("Minecraft isn't the active window.")
        shot, origin = self.window.grab()
        scale, unicode = self.options()
        found, err = V.locate(shot, self.renderer, scale, unicode, self.cfg)
        if not found:
            raise NotReady(f"No research table on screen (best match error {err:.0f}). Open the "
                           "Research Table, or press F9 to save a capture for troubleshooting.")
        s, x0, y0 = found
        # move the cursor off the pools and hexes so no tooltip or highlight is drawn, then read
        sx, sy = origin[0] + x0 + V.SAFE_MOUSE[0] * s, origin[1] + y0 + V.SAFE_MOUSE[1] * s
        g = gui()
        if g.position() != (sx, sy):
            g.moveTo(sx, sy)
            time.sleep(0.06)
            shot, origin = self.window.grab()
        R = self.renderer(s)
        crop = shot[y0:y0 + V.GUI_H * s, x0:x0 + V.GUI_W * s]
        reading = V.read(R, crop, self.cfg)
        return {"R": R, "s": s, "x0": origin[0] + x0, "y0": origin[1] + y0, "crop": crop,
                "shot": shot, "reading": reading}

    def to_screen(self, ctx, gx, gy):
        s = ctx["s"]
        return ctx["x0"] + int(gx * s), ctx["y0"] + int(gy * s)

    def describe(self, reading):
        on_note = sorted({a for a in reading.cells.values() if a})
        self.log(f"Note: {len(reading.cells)} hexes, aspects on it: "
                 + (", ".join(pretty(a) for a in on_note) or "none"))
        avail = reading.available()
        drained = sorted({a for _, a, d, _ in reading.pool if a and d} - avail)
        self.log(f"Aspect pool: {len(avail)} usable" + (f", empty: {', '.join(drained)}" if drained else ""))
        unread = [i for i, a, _, _ in reading.pool if a is None]
        if unread:
            self.log(f"  {len(unread)} pool slot(s) not recognised")

    def plan(self, reading):
        if reading.unknown:
            raise NotReady(f"{len(reading.unknown)} hex(es) on the note couldn't be read. If an "
                           "anchor shows '?', scan that aspect first. Otherwise press "
                           f"{pretty_hotkey(self.cfg, 'capture')} and check "
                           "debug/last_capture_read.png.")
        if not any(reading.cells.values()):
            raise NotReady("No research note in the table.")
        available = reading.available() - set(self.cfg["never_use"])
        cells = dict(reading.cells)
        if S.check(cells):
            return []
        try:
            return S.solve(cells, available=available, avoid=self.cfg["avoid"])
        except RuntimeError:
            raise NotReady(self.explain_missing(reading, cells, available))

    def explain_missing(self, reading, cells, available):
        """Message for a note that can't be solved: which aspects you'd need."""
        need = S.missing_aspects(cells, available, self.cfg["avoid"])
        if need is None:
            msg = ["Can't solve this note: there isn't enough free space, even with every aspect."]
            if reading.loose:
                msg.append(f"  {len(reading.loose)} grey (unlinked) aspect(s) are in the way - "
                           "right-click them off the note and try again.")
            return "\n".join(msg)
        drained = {a for _, a, d, _ in reading.pool if a and d}
        blocked = set(self.cfg["never_use"])
        msg = ["Can't solve this note with what's in your pool. Missing aspects:"]
        for a, n in sorted(need.items(), key=lambda kv: (-kv[1], kv[0])):
            why = ("you have 0 left" if a in drained else
                   "it's in never_use in config.json" if a in blocked else
                   "not in your pool")
            parts = S.COMBINATIONS.get(a)
            recipe = f" = {pretty(parts[0])} + {pretty(parts[1])}" if parts else " (primal)"
            msg.append(f"  {pretty(a)} x{n} - {why}.  Make it: {a.capitalize()}{recipe}")
        msg.append("Get those (combine them in the pool or scan something), then press "
                   f"{pretty_hotkey(self.cfg, 'solve')} again.")
        return "\n".join(msg)

    # -------------------------------------------------------------- acting
    def place(self, ctx, plan):
        g = gui()
        reading = ctx["reading"]
        c = self.cfg
        for cell, asp in plan:
            if not self.window.is_foreground():
                raise NotReady("Minecraft lost focus - stopped placing.")
            slot = reading.slot_of(asp)
            sx, sy = V.pool_slot(slot)
            src = self.to_screen(ctx, sx + 8, sy + 8)
            hx, hy = V.hex_center(cell)
            dst = self.to_screen(ctx, hx, hy)
            g.moveTo(*src)
            time.sleep(c["drag_hold"])
            g.mouseDown()
            time.sleep(c["drag_hold"])
            g.moveTo(*dst, duration=c["drag_move"])
            time.sleep(c["drag_hold"])
            g.mouseUp()
            time.sleep(c["after_drop"])
        g.moveTo(*self.to_screen(ctx, *V.SAFE_MOUSE))

    def run(self, execute=True):
        t0 = time.time()
        ctx = self.scan()
        reading = ctx["reading"]
        self.describe(reading)
        plan = self.plan(reading)
        self.save_debug(ctx, plan)
        # what happened, for the window's achievements
        self.last_run = {"placements": len(plan), "solved": False, "already": not plan,
                         "anchors": {reading.cells.get(c) for c in reading.roots}}
        if not plan:
            self.log("Note already complete.")
            return True
        self.log(f"Plan ({len(plan)}): " + ", ".join(a for _, a in plan)
                 + f"   [{time.time() - t0:.2f}s]")
        if not execute:
            self.log(f"Preview saved to {os.path.join(DEBUG_DIR, 'last_scan.png')}")
            return True
        for attempt in range(self.cfg["retries"] + 1):
            self.place(ctx, plan)
            if not self.cfg["verify"]:
                self.last_run["solved"] = True
                return True
            time.sleep(0.15)
            ctx = self.scan()
            reading = ctx["reading"]
            missing = [(c, a) for c, a in plan if reading.cells.get(c) != a]
            if S.check(reading.cells) and not reading.unknown:
                self.log(f"Done - note connected. [{time.time() - t0:.2f}s]")
                self.last_run["solved"] = True
                return True
            if missing:
                drained = {a for _, a, d, _ in reading.pool if a and d}
                ran_out = sorted({a for _, a in missing if a in drained})
                self.log(f"{len(missing)} placement(s) didn't show up: "
                         + ", ".join(pretty(a) for _, a in missing))
                if ran_out:
                    self.log("  Ran out of: " + ", ".join(pretty(a) for a in ran_out))
                else:
                    self.log("  (out of ink, or the drag was too fast - raise drag_hold)")
            if attempt == self.cfg["retries"]:
                break
            try:
                plan = self.plan(reading)
            except NotReady as e:
                self.log(str(e))
                return False
            if not plan:
                self.last_run["solved"] = True
                return True
            self.log(f"Retrying with {len(plan)} placement(s)...")
        self.save_debug(ctx, [])
        self.log("Couldn't finish the note - see debug/last_scan.png")
        return False

    def save_debug(self, ctx, plan, name="last_scan"):
        os.makedirs(DEBUG_DIR, exist_ok=True)
        img = V.annotate(ctx["R"], ctx["crop"], ctx["reading"], plan)
        cv2.imwrite(os.path.join(DEBUG_DIR, name + ".png"), img)

    def capture(self):
        os.makedirs(DEBUG_DIR, exist_ok=True)
        if not self.window.find():
            raise NotReady("Can't find the Minecraft window.")
        shot, _ = self.window.grab()
        cv2.imwrite(os.path.join(DEBUG_DIR, "last_capture.png"), shot)
        self.log(f"Saved {os.path.join(DEBUG_DIR, 'last_capture.png')}")
        ctx = self.scan(require_foreground=False)
        self.save_debug(ctx, [], "last_capture_read")
        with open(os.path.join(DEBUG_DIR, "last_capture_scores.txt"), "w") as f:
            f.write(f"scale {ctx['s']}\n")
            for i, a, d, sc in ctx["reading"].pool:
                f.write(f"slot {i:2d} {a} {'drained' if d else ''} {sc:.1f}\n")
            for cell, v in sorted(ctx["reading"].scores.items()):
                f.write(f"hex {cell} gap={v[0]} empty={v[1]} best={v[2]}:{v[3]} {v[4]}\n")
        self.log(f"Saved {os.path.join(DEBUG_DIR, 'last_capture_read.png')} - green = anchors, "
                 "blue = placed, grey = empty hex, red = couldn't read")
        self.describe(ctx["reading"])


# ------------------------------------------------------------------ entry points
HOTKEY_JOBS = ("solve", "preview", "capture")
MODIFIERS = ("ctrl", "shift", "alt")


def parse_hotkey(text):
    """'Ctrl+Shift+F8' -> (frozenset({'ctrl','shift'}), 'f8'). Raises ValueError if malformed."""
    parts = [p.strip().lower() for p in str(text).replace(" ", "").split("+") if p.strip()]
    if not parts:
        raise ValueError("empty hotkey")
    mods = {{"control": "ctrl", "option": "alt"}.get(p, p) for p in parts[:-1]}
    if not mods <= set(MODIFIERS):
        raise ValueError(f"unknown modifier in {text!r}")
    key = parts[-1]
    if key in MODIFIERS:
        raise ValueError(f"{text!r} is only a modifier")
    return frozenset(mods), key


def format_hotkey(mods, key):
    names = [m.capitalize() for m in MODIFIERS if m in mods]
    return "+".join(names + [key.upper() if len(key) <= 3 else key.replace("_", " ").title()])


def pretty_hotkey(cfg, job):
    try:
        return format_hotkey(*parse_hotkey(cfg[f"hotkey_{job}"]))
    except (KeyError, ValueError):
        return f"the {job} hotkey"


class HotkeyMatcher:
    """Turns pynput press/release events into job names, with Ctrl/Shift/Alt combos."""

    def __init__(self, cfg):
        self.set_cfg(cfg)
        self.down = set()

    def set_cfg(self, cfg):
        self.table = {}
        for job in HOTKEY_JOBS:
            try:
                self.table[parse_hotkey(cfg[f"hotkey_{job}"])] = job
            except (KeyError, ValueError):
                pass

    @staticmethod
    def _name(key):
        from pynput import keyboard
        if isinstance(key, keyboard.Key):
            n = key.name
            for m in MODIFIERS:
                if n.startswith(m):
                    return m
            return {"cmd": "win"}.get(n, n)
        vk = getattr(key, "vk", None)
        if vk is not None and (0x30 <= vk <= 0x39 or 0x41 <= vk <= 0x5A):
            return chr(vk).lower()             # letters/digits even while Ctrl is held
        if vk is not None and 0x60 <= vk <= 0x69:
            return f"num{vk - 0x60}"
        ch = getattr(key, "char", None)
        return ch.lower() if ch else None

    def press(self, key):
        n = self._name(key)
        if n in MODIFIERS:
            self.down.add(n)
            return None
        return self.table.get((frozenset(self.down), n)) if n else None

    def release(self, key):
        self.down.discard(self._name(key))


def hotkey_text(cfg):
    out = []
    for job in HOTKEY_JOBS:
        try:
            out.append(f"{format_hotkey(*parse_hotkey(cfg[f'hotkey_{job}']))} = {job}")
        except ValueError:
            out.append(f"(bad hotkey) = {job}")
    return ", ".join(out)


def listen(cfg, on_job):
    """Start a global key listener; calls on_job(name). Returns the HotkeyMatcher (use set_cfg)."""
    from pynput import keyboard
    m = HotkeyMatcher(cfg)

    def on_press(key):
        job = m.press(key)
        if job:
            on_job(job)

    keyboard.Listener(on_press=on_press, on_release=m.release, daemon=True).start()
    return m


def hotkeys(session):
    import queue
    cfg = session.cfg
    jobs = queue.Queue()
    listen(cfg, jobs.put)
    session.log(f"Ready. With the Research Table open in Minecraft: {hotkey_text(cfg)}. "
                "Ctrl+C here to quit.")
    while True:
        try:
            job = jobs.get(timeout=0.5)
        except queue.Empty:
            continue
        try:
            if job == "capture":
                session.capture()
            else:
                session.run(execute=(job == "solve"))
        except NotReady as e:
            session.log(str(e))
        except Exception as e:
            if type(e).__name__ == "FailSafeException":
                session.log("Aborted (mouse in screen corner).")
            else:
                session.log("Error: " + repr(e))
        while not jobs.empty():
            jobs.get()


def doctor(cfg, log=print, session=None):
    dpi_aware()
    s = session or Session(cfg, log=log)
    log(f"Minecraft folder: {s.mc_dir}")
    scale, unicode = s.options()
    log(f"GUI scale setting: {scale or 'auto'}" + (" (unicode font)" if unicode else ""))
    log("Research Table GUI texture: " + ("found" if s.assets.has(V.TABLE_TEX) else
        "MISSING - is ThaumcraftResearchTweaks installed?"))
    R = s.renderer(2)
    log(f"Aspect icons loaded: {len(set(R.icon_names))} of {len(S.ALL_ASPECTS)}")
    if s.window.find():
        x, y, w, h = s.window.client_rect()
        log(f"Window: {s.window.title!r}, client area {w}x{h}, GUI scale there would be "
            f"{V.mc_gui_scale(w, h, scale, unicode)}")
    else:
        log("Window: not found (is the game running?)")


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "run"
    cfg = load_cfg()
    if cmd == "chain":
        if len(argv) < 4:
            sys.exit("usage: python tc_auto.py chain <from> <to> [min_steps]")
        a, b = S.resolve_name(argv[2]), S.resolve_name(argv[3])
        for given, name in ((argv[2], a), (argv[3], b)):
            if name is None:
                sys.exit(f"Unknown or ambiguous aspect name: {given}")
        steps = int(argv[4]) if len(argv) > 4 else 1
        path = S.find_chain(a, b, steps, unavailable=set(cfg["avoid"]))
        print(" -> ".join(pretty(x) for x in path) if path else "no chain")
    elif cmd == "doctor":
        doctor(cfg)
    elif cmd == "selftest":
        import tc_selftest
        dpi_aware()
        s = Session(cfg)
        ok = tc_selftest.run(s.renderer, cfg)
        sys.exit(0 if ok else 1)
    elif cmd in ("run", "solve", "preview", "capture"):
        s = Session(cfg)
        if cmd == "run":
            hotkeys(s)
            return
        if cmd != "capture":
            print("Switch to Minecraft - starting in 3 s")
            time.sleep(3)
        try:
            if cmd == "capture":
                s.capture()
            else:
                s.run(execute=(cmd == "solve"))
        except NotReady as e:
            sys.exit(str(e))
    else:
        print(__doc__)


if __name__ == "__main__":
    try:
        main(sys.argv)
    except KeyboardInterrupt:
        print("Stopped.")
