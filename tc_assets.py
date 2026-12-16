"""
Finds the GTNH install and reads textures straight out of its mod jars.

Nothing is copied into this folder except a small index (cache/asset_index.json) that remembers
which jar holds which texture, so startup stays fast.
"""
import glob
import json
import os
import zipfile

import cv2
import numpy as np

from tc_paths import APP_DIR as HERE
CACHE = os.path.join(HERE, "cache")


def _candidates():
    """.minecraft folders of common launchers that contain a Thaumcraft jar."""
    appdata = os.environ.get("APPDATA", "")
    home = os.path.expanduser("~")
    roots = [
        os.path.join(appdata, "PrismLauncher", "instances", "*", ".minecraft"),
        os.path.join(appdata, "PrismLauncher", "instances", "*", "minecraft"),
        os.path.join(appdata, "MultiMC", "instances", "*", ".minecraft"),
        os.path.join(home, "MultiMC", "instances", "*", ".minecraft"),
        os.path.join(home, "curseforge", "minecraft", "Instances", "*"),
        os.path.join(appdata, "ATLauncher", "instances", "*"),
        os.path.join(appdata, "gdlauncher_next", "instances", "*"),
        os.path.join(appdata, "ModrinthApp", "profiles", "*"),
        os.path.join(appdata, ".minecraft"),
    ]
    out = []
    for pat in roots:
        for d in glob.glob(pat):
            if glob.glob(os.path.join(d, "mods", "Thaumcraft-*.jar")):
                out.append(d)
    return out


def find_minecraft_dir(cfg):
    d = cfg.get("minecraft_dir")
    if d:
        if not os.path.isdir(os.path.join(d, "mods")):
            raise SystemExit(f"config.json minecraft_dir has no mods folder: {d}")
        return d
    found = _candidates()
    if not found:
        raise SystemExit("Couldn't find a GTNH instance with Thaumcraft. Put its .minecraft folder "
                         "in config.json as \"minecraft_dir\".")

    def last_played(p):
        o = os.path.join(p, "options.txt")
        return os.path.getmtime(o) if os.path.exists(o) else 0
    return max(found, key=last_played)


def read_options(mc_dir):
    opts = {}
    path = os.path.join(mc_dir, "options.txt")
    if os.path.exists(path):
        with open(path, encoding="utf8", errors="replace") as f:
            for line in f:
                if ":" in line:
                    k, v = line.rstrip("\n").split(":", 1)
                    opts[k] = v
    return opts


class Assets:
    """Reads 'domain:path' textures out of the mod jars as float32 BGRA arrays (0..1)."""

    def __init__(self, mc_dir):
        self.mc_dir = mc_dir
        self.mods = os.path.join(mc_dir, "mods")
        self._zips = {}
        self._cache = {}
        self.index = self._load_index()

    def _jar_list(self):
        jars = sorted(glob.glob(os.path.join(self.mods, "*.jar")))
        return jars, [[os.path.basename(j), os.path.getsize(j)] for j in jars]

    def _load_index(self):
        jars, sig = self._jar_list()
        path = os.path.join(CACHE, "asset_index.json")
        if os.path.exists(path):
            try:
                with open(path) as f:
                    data = json.load(f)
                if data.get("mods") == self.mods and data.get("sig") == sig:
                    return data["index"]
            except Exception:
                pass
        index = {}
        for j in jars:
            try:
                names = zipfile.ZipFile(j).namelist()
            except Exception:
                continue
            for n in names:
                if n.startswith("assets/") and n.endswith(".png") and "/textures/" in n:
                    index.setdefault(n.lower(), [os.path.basename(j), n])
        os.makedirs(CACHE, exist_ok=True)
        with open(path, "w") as f:
            json.dump({"mods": self.mods, "sig": sig, "index": index}, f)
        return index

    def has(self, resource):
        return self._key(resource) in self.index

    @staticmethod
    def _key(resource):
        domain, path = resource.split(":", 1)
        return f"assets/{domain}/{path}".lower()

    def load(self, resource):
        if resource in self._cache:
            return self._cache[resource]
        hit = self.index.get(self._key(resource))
        if hit is None:
            raise KeyError(resource)
        jar, name = hit
        z = self._zips.get(jar)
        if z is None:
            z = self._zips[jar] = zipfile.ZipFile(os.path.join(self.mods, jar))
        raw = np.frombuffer(z.read(name), np.uint8)
        img = cv2.imdecode(raw, cv2.IMREAD_UNCHANGED)
        if img is None:
            raise ValueError(f"can't decode {resource}")
        if img.ndim == 2:
            img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGRA)
        elif img.shape[2] == 3:
            img = cv2.cvtColor(img, cv2.COLOR_BGR2BGRA)
        if img.dtype == np.uint16:
            img = (img / 257).astype(np.uint8)
        out = img.astype(np.float32) / 255.0
        self._cache[resource] = out
        return out
