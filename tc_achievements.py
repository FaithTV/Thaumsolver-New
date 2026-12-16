"""
Achievements for the ThaumSolver window. Progress is saved in achievements.json next to the
program (delete it to start over).
"""
import json
import os
import threading
import time

from tc_paths import APP_DIR

FILE = os.path.join(APP_DIR, "achievements.json")

# id: (title, description, stat, needed, secret, icon aspect)
#   stat None = unlocked directly by an event; otherwise unlocked when the counter reaches `needed`
ACHIEVEMENTS = {
    "launch":      ("Welcome to the Farm", "Open ThaumSolver.", None, 1, False, "herba"),
    "solve1":      ("Research Get!", "Solve a research note.", "solves", 1, False, "cognitio"),
    "solve10":     ("Grad Student", "Solve 10 research notes.", "solves", 10, False, "cognitio"),
    "solve50":     ("Tenured Thaumaturge", "Solve 50 research notes.", "solves", 50, False, "praecantatio"),
    "solve100":    ("Research Assembly Line", "Solve 100 research notes.", "solves", 100, False, "auram"),
    "big":         ("Overengineered", "Solve a note that needs 15 or more aspects.", None, 1, False, "machina"),
    "overclock":   ("Overclocked", "Solve 3 notes within one minute.", None, 1, False, "potentia"),
    "night":       ("Night Shift", "Solve a note between midnight and 5 am.", None, 1, False, "tenebrae"),
    "nebrisum":    ("No Cheating Detected", "Solve a note with a Nebrisum anchor.", None, 1, False, "nebrisum"),
    "already":     ("Deja Vu", "Ask to solve a note that's already finished.", None, 1, False, "tempus"),
    "preview":     ("Measure Twice", "Preview a note before solving it.", "previews", 1, False, "sensus"),
    "capture":     ("Bug Hunter", "Save a debug capture.", "captures", 1, False, "vitreus"),
    "missing":     ("Insufficient Essentia", "Find out you're missing an aspect.", None, 1, False, "vacuos"),
    "estop":       ("Emergency Stop", "Abort a solve by flinging the mouse into a corner.", None, 1, False, "motus"),
    "boom":        ("Machine Exploded", "Something went wrong. Probably rain.", None, 1, False, "ignis"),
    "rewire":      ("Custom Wiring", "Change a hotkey.", None, 1, False, "electrum"),
    "calm":        ("Peace and Quiet", "Turn on calm mode.", None, 1, False, "ordo"),
    "pop10":       ("Aspect Popper", "Pop 10 bouncing aspects.", "pops", 10, False, "perditio"),
    "pop100":      ("Essentia Waster", "Pop 100 bouncing aspects.", "pops", 100, False, "vitium"),
    "sky":         ("Make It Rain", "Click the sky 25 times.", "sky", 25, False, "aer"),
    "poke10":      ("Leave Joe Alone", "Poke Farmer Joe 10 times.", "pokes", 10, False, "humanus"),
    "poke50":      ("Joe Has Filed a Complaint", "Poke Farmer Joe 50 times.", "pokes", 50, True, "ira"),
    "jfk":         ("Ask Not", "Listen to one of Farmer Joe's speeches all the way through.", None, 1, True,
                    "humanus"),
    "wiki":        ("Read the Whole Wiki", "Hear every one of Farmer Joe's GregTech tips.", None, 1, True,
                    "cognitio"),
    "max":         ("Max Tier", "Unlock every other achievement.", None, 1, True, "gloria"),
}


class Tracker:
    """Counts things, unlocks achievements, saves progress. on_unlock(id) is called for each new one
    (from whatever thread caused it)."""

    def __init__(self, on_unlock=None):
        self.on_unlock = on_unlock
        self.lock = threading.Lock()
        self.data = {"unlocked": {}, "stats": {}, "quotes": [], "solve_times": []}
        try:
            with open(FILE, encoding="utf8") as f:
                saved = json.load(f)
            for k in self.data:
                if isinstance(saved.get(k), type(self.data[k])):
                    self.data[k] = saved[k]
        except (OSError, ValueError):
            pass

    # ---------------- queries
    def unlocked(self, aid):
        return aid in self.data["unlocked"]

    def when(self, aid):
        return self.data["unlocked"].get(aid)

    def stat(self, name):
        return self.data["stats"].get(name, 0)

    def count(self):
        return len([a for a in self.data["unlocked"] if a in ACHIEVEMENTS]), len(ACHIEVEMENTS)

    # ---------------- updates
    def unlock(self, aid):
        new = []
        with self.lock:
            if aid in ACHIEVEMENTS and aid not in self.data["unlocked"]:
                self.data["unlocked"][aid] = time.strftime("%Y-%m-%d %H:%M")
                new.append(aid)
                others = [a for a in ACHIEVEMENTS if a != "max"]
                if "max" not in self.data["unlocked"] and all(a in self.data["unlocked"] for a in others):
                    self.data["unlocked"]["max"] = time.strftime("%Y-%m-%d %H:%M")
                    new.append("max")
                self._save()
        for a in new:
            if self.on_unlock:
                self.on_unlock(a)
        return bool(new)

    def bump(self, stat, n=1):
        with self.lock:
            self.data["stats"][stat] = self.data["stats"].get(stat, 0) + n
            value = self.data["stats"][stat]
            self._save()
        for aid, (_, _, s, need, _, _) in ACHIEVEMENTS.items():
            if s == stat and value >= need:
                self.unlock(aid)

    def heard_quote(self, quote, total):
        with self.lock:
            if quote not in self.data["quotes"]:
                self.data["quotes"].append(quote)
                self._save()
            heard = len(self.data["quotes"])
        if heard >= total:
            self.unlock("wiki")
        return heard

    def solved(self, placements, anchors):
        """A note was finished by the solver."""
        now = time.time()
        with self.lock:
            times = [t for t in self.data["solve_times"] if now - t < 60] + [now]
            self.data["solve_times"] = times
        self.bump("solves")
        if placements >= 15:
            self.unlock("big")
        if len(times) >= 3:
            self.unlock("overclock")
        if time.localtime(now).tm_hour < 5:
            self.unlock("night")
        if "nebrisum" in anchors:
            self.unlock("nebrisum")

    def _save(self):
        try:
            tmp = FILE + ".tmp"
            with open(tmp, "w", encoding="utf8") as f:
                json.dump(self.data, f, indent=1)
            os.replace(tmp, FILE)
        except OSError:
            pass
