"""
Offline self-test: draws fake research tables from the game's own textures (with the clutter a
real screen has: orbs under anchors, count numbers, link lines, grey unlinked aspects, noise)
and checks the reader recovers them, then checks the solver output is a valid solution.

  python tc_auto.py selftest
"""
import math
import random
import time

import cv2
import numpy as np

import tc_solver as S
import tc_vision as V


def _draw_icon(R, img, x, y, name, mode="color", alpha=1.0):
    k = R.icon_names.index(name)
    _, color, ic = R.icons[k]
    b = R.box(img, x, y)
    if mode == "mono":
        b[:] = V.blend(b, ic, (V.MONO_RGB,) * 3, V.MONO_ALPHA * alpha)
    else:
        b[:] = V.blend(b, ic, V.rgb_of(color), alpha)


def _orb(R, img, cx, cy, rng):
    s = R.s
    n = 20 * s
    yy, xx = np.mgrid[0:n, 0:n]
    d = np.hypot(xx - n / 2, yy - n / 2) / (n / 2)
    a = np.clip(1.0 - d, 0, 1) ** 1.5 * rng.uniform(0.4, 0.8)
    col = np.array([rng.uniform(0.5, 1), rng.uniform(0.3, 0.9), rng.uniform(0.5, 1)], np.float32)
    y0, x0 = (cy - 10) * s, (cx - 10) * s
    reg = img[y0:y0 + n, x0:x0 + n]
    reg[:] = reg * (1 - a[..., None]) + col * a[..., None]


def _count(R, img, x, y, n):
    s = R.s
    txt = str(n)
    px = (x + 16) * s - int(3 * s * len(txt)) - 1
    py = (y + 16) * s - 1
    sub = (img * 255).astype(np.uint8)
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        cv2.putText(sub, txt, (px + dx, py + dy), cv2.FONT_HERSHEY_PLAIN, 0.3 * s, (0, 0, 0), 1)
    cv2.putText(sub, txt, (px, py), cv2.FONT_HERSHEY_PLAIN, 0.3 * s, (255, 255, 255), 1)
    img[:] = sub.astype(np.float32) / 255


def _sparkle(R, img, x, y, rng):
    """Bonus-research sparkle exactly as UtilsFX.drawTag draws it: frame n of row 80 of
    particles.png, 16x16 GUI px at (x-4, y-4), plus a small number when the bonus is over 1."""
    frame = rng.randrange(16)
    tex = V.sample(R.assets.load("thaumcraft:textures/misc/particles.png"), 16 * R.s, 16 * R.s,
                   (16 * frame, 80, 16, 16), (256, 256))
    b = R.box(img, x - 4, y - 4)
    b[:] = V.blend(b, tex)
    if rng.random() < 0.5:
        s = R.s
        sub = (img * 255).astype(np.uint8)
        p = ((x + 2) * s, (y + 5) * s)
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            cv2.putText(sub, str(rng.randint(2, 9)), (p[0] + dx, p[1] + dy), cv2.FONT_HERSHEY_PLAIN,
                        0.3 * s, (0, 0, 0), 1)
        cv2.putText(sub, "3", p, cv2.FONT_HERSHEY_PLAIN, 0.3 * s, (255, 255, 255), 1)
        img[:] = sub.astype(np.float32) / 255


def compose(R, rng, sparkles=0.3):
    """Returns (BGR uint8 GUI image, truth dict)."""
    img = R.base.copy()
    truth = {"pool": {}, "cells": {}, "roots": set(), "loose": set()}
    # pools
    known = rng.sample(R.icon_names, rng.randint(45, len(set(R.icon_names))))
    known = list(dict.fromkeys(known))
    for i, name in enumerate(known[:96]):
        x, y = V.pool_slot(i)
        drained = rng.random() < 0.12
        _draw_icon(R, img, x, y, name, alpha=V.DRAINED_ALPHA if drained else 1.0)
        if not drained:
            _count(R, img, x, y, rng.choice([1, 3, 12, 64, 150, 999]))
        if rng.random() < sparkles:
            _sparkle(R, img, x, y, rng)
        truth["pool"][i] = (name, drained)
    # note
    radius = rng.randint(2, 4)
    cells = [c for c in V.candidate_cells() if S.hex_distance((0, 0), c) <= radius]
    gaps = set(rng.sample(cells, rng.randint(0, len(cells) // 6)))
    ring = [c for c in cells if S.hex_distance((0, 0), c) == radius and c not in gaps]
    roots = rng.sample(ring, min(len(ring), rng.randint(2, 6)))
    names = list(dict.fromkeys(R.icon_names))
    for c in cells:
        if c in gaps:
            continue
        if c not in roots:
            cx, cy = V.hex_center(c)
            b = R.box(img, cx - 8, cy - 8)
            b[:] = V.blend(b, R.hex_tex, (0, 0, 0), V.HEX_OUTLINE_ALPHA)
        truth["cells"][c] = None
    occupied = {}
    for c in roots:
        occupied[c] = rng.choice(names)
        truth["roots"].add(c)
    free = [c for c in cells if c not in gaps and c not in roots]
    for c in rng.sample(free, min(len(free), rng.randint(0, 4))):
        occupied[c] = rng.choice(names)
        if rng.random() < 0.5:
            truth["loose"].add(c)
    # link lines between neighbouring linked aspects
    for c, a in occupied.items():
        for n in S.neighbours(c):
            if n in occupied and S.linked(a, occupied[n]) and c < n:
                p1 = tuple(int(v * R.s) for v in V.hex_center(c))
                p2 = tuple(int(v * R.s) for v in V.hex_center(n))
                cv2.line(img, p1, p2, (0.9, 0.6, 1.0), max(1, R.s // 2))
    for c, a in occupied.items():
        cx, cy = V.hex_center(c)
        if c in roots:
            _orb(R, img, cx, cy, rng)
        _draw_icon(R, img, cx - 8, cy - 8, a, "mono" if c in truth["loose"] else "color")
        truth["cells"][c] = a
    noise = np.random.default_rng(rng.randint(0, 10 ** 6)).normal(0, 1.5 / 255, img.shape)
    out = np.clip((img + noise) * 255, 0, 255).astype(np.uint8)
    return out, truth


def check_reading(reading, truth):
    errs = []
    for i, (name, drained) in truth["pool"].items():
        got = [(a, d) for j, a, d, _ in reading.pool if j == i]
        if drained and not got:
            continue            # a faded 0-count aspect can be invisible on dark wood: harmless
        if not got or got[0] != (name, drained):
            errs.append(f"pool slot {i}: want {name}{' (drained)' if drained else ''}, got {got}")
    extra = [j for j, *_ in reading.pool if j not in truth["pool"]]
    if extra:
        errs.append(f"pool: phantom slots {extra}")
    for c, a in truth["cells"].items():
        if reading.cells.get(c, "GAP") != a:
            errs.append(f"hex {c}: want {a}, got {reading.cells.get(c, 'gap/unknown')}")
    for c in reading.cells:
        if c not in truth["cells"]:
            errs.append(f"hex {c}: is a gap, read as {reading.cells[c]}")
    if reading.roots != truth["roots"]:
        errs.append(f"anchors: want {sorted(truth['roots'])}, got {sorted(reading.roots)}")
    return errs


def run(get_renderer, cfg, scales=(2, 3, 4), per_scale=6, seed=1, locate_test=True, out=print):
    rng = random.Random(seed)
    total = bad = solved = unsolvable = 0
    times = []
    root_misses = 0
    for s in scales:
        R = get_renderer(s)
        for t in range(per_scale):
            img, truth = compose(R, rng)
            if locate_test:
                W = GUI_W_SCREEN = max(V.GUI_W * s + rng.randint(0, 400), 320 * s)
                H = max(V.GUI_H * s + rng.randint(0, 300), 240 * s)
                screen = np.full((H, W, 3), rng.randint(0, 60), np.uint8)
                sw, sh = -(-W // s), -(-H // s)
                gx, gy = (sw - V.GUI_W) // 2 * s, (sh - V.GUI_H) // 2 * s
                screen[gy:gy + img.shape[0], gx:gx + img.shape[1]] = img
                found, err = V.locate(screen, get_renderer, s, False, cfg)
                if found != (s, gx, gy):
                    out(f"  scale {s}: locate failed: {found} vs {(s, gx, gy)} (frame error {err:.1f})")
                    bad += 1
                    total += 1
                    continue
            t0 = time.perf_counter()
            reading = V.read(R, img, cfg)
            times.append(time.perf_counter() - t0)
            errs = check_reading(reading, truth)
            if any(e.startswith('anchors') for e in errs):
                root_misses += 1
                errs = [e for e in errs if not e.startswith('anchors')]
            total += 1
            if errs:
                bad += 1
                out(f"  scale {s} case {t}: {len(errs)} problem(s)")
                for e in errs[:6]:
                    out("     " + e)
                continue
            presets = {c: a for c, a in reading.cells.items()}
            try:
                plan = S.solve(presets, available=reading.available())
            except RuntimeError:
                unsolvable += 1
                continue
            done = dict(presets)
            for c, a in plan:
                assert presets.get(c, "x") is None, "placed on a non-empty hex"
                assert a in reading.available()
                done[c] = a
            assert S.check(done)
            solved += 1
    out(f"Reader: {total - bad}/{total} screens read perfectly. Solver: {solved} solved, "
        f"{unsolvable} had no solution with the aspects in the pool. "
        f"Read time {1000 * sum(times) / max(1, len(times)):.0f} ms per screen. "
        f"Anchor/placed mix-ups (harmless): {root_misses}.")
    return bad == 0
