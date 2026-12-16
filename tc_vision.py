"""
Reads the GTNH Research Table (ThaumcraftResearchTweaks GUI) off a screenshot.

No calibration and no hand-labelled icons. The GUI layout comes from the mod's code and every
picture comes from the game's own textures, so for each pool slot and each hex we can render
exactly what the game would draw for every possible aspect and pick the closest one.

Layout (GUI pixels, from ThaumcraftResearchTweaks 1.4.1):
  window 342 x 279, centred in the scaled screen like any container GUI
  aspect pools: 4 x 12 cells of 16 px at (12,12) and (266,12)
  parchment: 150 x 150 at (96,35), hex grid centred on it, hex size 9 (flat-topped)
"""
import math

import cv2
import numpy as np

import tc_solver as S
from tc_data import ASPECTS

GUI_W, GUI_H = 342, 279
TABLE_TEX = "thaumcraft:textures/research/table/research-table.png"
INV_TEX = "thaumcraft:textures/gui/guiresearchtable2.png"
PARCH_TEX = "thaumcraft:textures/misc/parchment3.png"
HEX_TEX = "thaumcraft:textures/gui/hex1.png"

POOLS = [(12, 12), (266, 12)]
POOL_COLS, POOL_ROWS, CELL = 4, 12, 16
PARCH_X, PARCH_Y, PARCH_SIZE = 96, 35, 150
CENTER = (PARCH_X + PARCH_SIZE // 2, PARCH_Y + PARCH_SIZE // 2)
HEX_SIZE = 9
HEX_OUTLINE_ALPHA = 0.25
DRAINED_ALPHA = 0.33
MONO_RGB, MONO_ALPHA = 0.1, 0.8
SAFE_MOUSE = (4, 4)          # a spot on the wooden frame: no tooltip, no hex highlight

# regions of the table texture that never change (used to find the GUI on screen)
_DYNAMIC = [(12, 12, 64, 192), (266, 12, 64, 192), (PARCH_X, PARCH_Y, PARCH_SIZE, PARCH_SIZE),
            (80, 0, 182, 35), (0, 191, GUI_W, 88)]


def kround(x):
    return math.floor(x + 0.5)


def hex_center(cell):
    """Centre of a hex in GUI pixels (HexMath.toCenterVector + parchment centre)."""
    q, r = cell
    return (CENTER[0] + kround(HEX_SIZE * 1.5 * q),
            CENTER[1] + kround(HEX_SIZE * math.sqrt(3) * (r + q / 2.0)))


def candidate_cells():
    """Every hex whose 16 px box fits on the parchment."""
    out = []
    for q in range(-6, 7):
        for r in range(-8, 9):
            cx, cy = hex_center((q, r))
            if (PARCH_X <= cx - 8 and cx + 8 <= PARCH_X + PARCH_SIZE
                    and PARCH_Y <= cy - 8 and cy + 8 <= PARCH_Y + PARCH_SIZE
                    and S.hex_distance((0, 0), (q, r)) <= 6):
                out.append((q, r))
    return out


def pool_slot(i):
    """Slot i (0-95: left pool row by row, then right pool) -> top-left GUI px."""
    side, k = divmod(i, POOL_COLS * POOL_ROWS)
    ox, oy = POOLS[side]
    return ox + (k % POOL_COLS) * CELL, oy + (k // POOL_COLS) * CELL


def mc_gui_scale(width, height, gui_scale, unicode=False):
    """Minecraft 1.7.10 ScaledResolution."""
    limit = gui_scale if gui_scale > 0 else 1000
    s = 1
    while s < limit and width // (s + 1) >= 320 and height // (s + 1) >= 240:
        s += 1
    if unicode and s % 2 and s != 1:
        s -= 1
    return s


def sample(tex, w, h, region=None, declared=None):
    """GL_NEAREST: draw texture region (u, v, uw, vh in declared texels) into w x h pixels."""
    th, tw = tex.shape[:2]
    dw, dh = declared or (tw, th)
    u, v, uw, vh = region or (0, 0, dw, dh)
    fx, fy = tw / dw, th / dh
    xs = np.floor((u + (np.arange(w) + 0.5) * uw / w) * fx).astype(int).clip(0, tw - 1)
    ys = np.floor((v + (np.arange(h) + 0.5) * vh / h) * fy).astype(int).clip(0, th - 1)
    return tex[ys][:, xs]


def blend(dst, src, color=(1.0, 1.0, 1.0), alpha=1.0, alpha_test=0.0039):
    """src: BGRA float sampled to dst size. color is RGB like GL. Returns new BGR array."""
    rgb = src[..., :3] * np.array(color[::-1], np.float32)
    a = src[..., 3:4] * alpha
    a = np.where(a > alpha_test, a, 0.0)
    return rgb * a + dst * (1.0 - a)


def rgb_of(hexcolor):
    return ((hexcolor >> 16) & 255) / 255.0, ((hexcolor >> 8) & 255) / 255.0, (hexcolor & 255) / 255.0


class Renderer:
    """Everything the game would draw, at one GUI scale, in screen pixels (BGR float 0..1)."""

    def __init__(self, assets, s, warn=print):
        self.s = s
        self.assets = assets
        W, H = GUI_W * s, GUI_H * s
        bg = np.zeros((H, W, 3), np.float32)
        table = assets.load(TABLE_TEX)
        img = sample(table, GUI_W * s, 219 * s, (0, 0, 342, 219), (342, 245))
        bg[:219 * s] = blend(bg[:219 * s], img, alpha_test=0.1)
        self.table_alpha = np.zeros((H, W), np.float32)
        self.table_alpha[:219 * s] = img[..., 3]
        inv = assets.load(INV_TEX)
        img = sample(inv, 176 * s, 88 * s, (0, 167, 176, 88), (256, 256))
        y0, x0 = 191 * s, 83 * s
        bg[y0:y0 + 88 * s, x0:x0 + 176 * s] = blend(bg[y0:y0 + 88 * s, x0:x0 + 176 * s], img, alpha_test=0.1)
        self.frame = bg.copy()          # without the parchment
        parch = assets.load(PARCH_TEX)
        img = sample(parch, PARCH_SIZE * s, PARCH_SIZE * s, (0, 0, 150, 150), (256, 256))
        ys, xs = slice(PARCH_Y * s, (PARCH_Y + PARCH_SIZE) * s), slice(PARCH_X * s, (PARCH_X + PARCH_SIZE) * s)
        bg[ys, xs] = blend(bg[ys, xs], img, alpha_test=0.1)
        self.base = bg

        # wooden frame mask for locating the GUI
        m = (self.table_alpha > 0.99)
        for x, y, w, h in _DYNAMIC:
            m[y * s:(y + h) * s, x * s:(x + w) * s] = False
        self.frame_mask = m
        # colour reference: the frame plus parchment well away from any hex (no orbs or lines)
        pm = np.zeros_like(m)
        pa = np.zeros((H, W), np.float32)
        pa[ys, xs] = img[..., 3]
        pm[ys, xs] = True
        pm &= pa > 0.99
        for c in candidate_cells():
            cx, cy = hex_center(c)
            pm[(cy - 12) * s:(cy + 12) * s, (cx - 12) * s:(cx + 12) * s] = False
        self.calib_mask = m | pm
        self.calib_idx = np.flatnonzero(self.calib_mask)[::max(1, s * s // 2)]

        self.hex_tex = sample(assets.load(HEX_TEX), 16 * s, 16 * s)
        # icons: list of (aspect, BGRA sample)
        self.icons = []
        missing = []
        for name, (_, _, color, textures) in ASPECTS.items():
            got = False
            for t in textures:
                if assets.has(t):
                    self.icons.append((name, color, sample(assets.load(t), 16 * s, 16 * s)))
                    got = True
            if not got:
                missing.append(name)
        if missing and warn:
            warn("No icon texture found for: " + ", ".join(missing))
        n = 16 * s
        self.icon_names = [a for a, _, _ in self.icons]
        self.icon_rgb = np.stack([ic[..., :3] * np.array(rgb_of(c)[::-1], np.float32)
                                  for _, c, ic in self.icons]).reshape(len(self.icons), n * n, 3)
        self.icon_a = np.stack([ic[..., 3] for _, _, ic in self.icons]).reshape(len(self.icons), n * n)
        self.icon_a = np.where(self.icon_a > 0.0039, self.icon_a, 0.0)
        self.icon_gray = np.stack([ic[..., :3] for _, _, ic in self.icons]).reshape(len(self.icons), n * n, 3)

        # Compare on one screen pixel per icon texel (32 x 32 per cell at most): exact, and fast.
        axis = np.unique(np.floor((np.arange(32) + 0.5) * n / 32).astype(int))
        yy, xx = np.meshgrid(axis, axis, indexing="ij")
        self.pick = (yy * n + xx).reshape(-1)
        gu = (xx.reshape(-1) + 0.5) / s          # GUI px inside the cell, 0..16
        gv = (yy.reshape(-1) + 0.5) / s
        # pool slots: leave out the corner where the count is written (bottom right, half-size font)
        self.text_free = ~((gv >= 11.0) & (gu >= 2.5))
        # hexes: flat-topped hexagon slightly inside the drawn outline (keeps link lines out)
        u, v = gu - 8.0, gv - 8.0
        Rr = 7.6
        self.hex_mask = ((np.abs(v) <= Rr * math.sqrt(3) / 2)
                         & (math.sqrt(3) * np.abs(u) + np.abs(v) <= math.sqrt(3) * Rr))
        self.p_rgb = self.icon_rgb[:, self.pick]
        self.p_a = self.icon_a[:, self.pick][..., None]
        self.p_gray = self.icon_gray[:, self.pick]
        self.p_solid = self.icon_a[:, self.pick] >= 0.99
        k = int(round(math.sqrt(len(self.pick))))
        self.coarse = ((np.arange(k)[:, None] % 2 == 0) & (np.arange(k)[None] % 2 == 0)).reshape(-1)

    def cell(self, img, x, y):
        """The comparison pixels of the 16 x 16 GUI px box at (x, y), as (P, 3)."""
        return self.box(img, x, y).reshape(-1, 3)[self.pick]

    # ---------------------------------------------------------------- pieces of the scene
    def box(self, img, x, y, w=16, h=16):
        s = self.s
        return img[y * s:(y + h) * s, x * s:(x + w) * s]

    def vacant_bg(self, cell):
        cx, cy = hex_center(cell)
        b = self.box(self.base, cx - 8, cy - 8)
        return blend(b, self.hex_tex, (0, 0, 0), HEX_OUTLINE_ALPHA)


# ------------------------------------------------------------------------ reading
def _err(obs, exp):
    """obs (P,3), exp (K,P,3) in 0..1 -> per-pixel error (K,P) in 0..255."""
    return np.abs(exp - obs[None]).mean(axis=2) * 255.0


def _mean(e, mask):
    return e[:, mask].mean(axis=1)


def _best(obs, model, coarse, keep, top=4, cap=None):
    """Lowest mean error of model(idx, pixel_mask) -> (K', P', 3) over pixels `keep`.
    Scores every icon on a quarter of the pixels first, then the best few on all of them.
    cap: no single pixel counts for more than this (so an overlay can't sink the right icon)."""
    cm = coarse & keep
    e = _err(obs[cm], model(slice(None), cm))
    if cap:
        e = np.minimum(e, cap)
    idx = np.argsort(e.mean(axis=1))[:top]
    e2 = _err(obs[keep], model(idx, keep))
    if cap:
        e2 = np.minimum(e2, cap)
    e2 = e2.mean(axis=1)
    j = int(e2.argmin())
    return float(e2[j]), int(idx[j])


class Reading:
    def __init__(self):
        self.pool = []          # (slot index, aspect, drained, score)
        self.cells = {}         # (q,r) -> aspect or None (vacant); gaps are left out
        self.roots = set()
        self.loose = set()      # placed aspects drawn grey (not linked to an anchor yet)
        self.unknown = []       # hexes with something we couldn't identify
        self.scores = {}
        self.learned = {}       # icon index -> (score, observed pixels, background) from the pool

    def available(self):
        return {a for _, a, drained, _ in self.pool if a and not drained}

    def slot_of(self, aspect):
        for i, a, drained, _ in self.pool:
            if a == aspect and not drained:
                return i
        return None


def read_pools(R, shot, out, cfg):
    tf = R.text_free
    for i in range(2 * POOL_COLS * POOL_ROWS):
        x, y = pool_slot(i)
        obs = R.cell(shot, x, y)
        bg = R.cell(R.base, x, y)
        d_empty = np.abs(obs - bg).mean(axis=1) * 255
        if d_empty.mean() < 2.5:               # plainly empty: skip the icon comparison
            continue
        # Bonus research points: a sparkle is drawn over the top-left of an icon and spills
        # 4 px into the slots to its left and above. Capping each pixel's error keeps it from
        # sinking the right answer, while a wrong aspect still differs almost everywhere.
        cap = cfg.get("pool_pixel_cap", 40)
        e_empty = float(np.minimum(d_empty, cap).mean())
        def full(idx, m):
            A = R.p_a[idx][:, m]
            return R.p_rgb[idx][:, m] * A + bg[m][None] * (1 - A)

        def drained_(idx, m):                  # aspects you have 0 of: faded, no count
            A = R.p_a[idx][:, m] * DRAINED_ALPHA
            return R.p_rgb[idx][:, m] * A + bg[m][None] * (1 - A)

        everything = np.ones(len(tf), bool)
        e_f, k_f = _best(obs, full, R.coarse, tf, cap=cap)
        e_d, k_d = _best(obs, drained_, R.coarse, everything, cap=cap)
        opts = sorted([(e_empty, None, False, None), (e_f, R.icon_names[k_f], False, k_f),
                       (e_d, R.icon_names[k_d], True, k_d)], key=lambda t: t[0])
        sc, name, drained, k = opts[0]
        if name is not None:
            # Full or faded (0 left)? For dark icons on dark wood the two look alike, so let
            # each pixel where they differ vote: an overlay can only sway a minority.
            xf, xd = full([k], tf)[0], drained_([k], tf)[0]
            ef = np.abs(obs[tf] - xf).mean(axis=1)
            ed = np.abs(obs[tf] - xd).mean(axis=1)
            # the sparkle only adds light: skip pixels brighter than both versions
            lit = obs[tf].mean(axis=1) > np.maximum(xf.mean(axis=1), xd.mean(axis=1)) + 0.08
            differ = (np.abs(xf - xd).mean(axis=1) > 6 / 255) & ~lit
            if differ.sum() >= 8:
                drained = bool((ed[differ] < ef[differ]).mean() > 0.5)
            # an aspect you have some of always has its count written in white, bottom right;
            # the sparkle's bright centre never reaches that corner
            nt = ~tf
            white = obs[nt].min(axis=1) > 0.85
            could_be = np.maximum(full([k], nt)[0].min(axis=1), bg[nt].min(axis=1)) > 0.7
            if (white & ~could_be).sum() >= 3:
                drained = False
        if name is None and sc < cfg["empty_slot_error"]:
            continue
        if name is None or sc > cfg["max_icon_error"]:
            out.pool.append((i, None, False, sc))
        else:
            out.pool.append((i, name, drained, sc))
            # recognised, but it doesn't look quite like its texture (some icons are drawn
            # differently in game): remember how it really looks, for reading the hexes
            if not drained and sc > 6 and sc < out.learned.get(k, (1e9,))[0]:
                out.learned[k] = (sc, obs, bg)


def learned_icons(R, out):
    """Extra icon candidates: icons that look different on screen than their texture, as the pool
    shows them: colour = (screen - background * (1 - alpha)) / alpha where mostly opaque.
    Returns (rows of icon indices, rgb) - the originals stay candidates too."""
    rows, rgb = list(range(len(R.icon_names))), [R.p_rgb]
    tf = R.text_free
    for k, (_, obs, bg) in out.learned.items():
        a = R.p_a[k]
        ok = (a[:, 0] > 0.5) & tf
        est = R.p_rgb[k].copy()
        est[ok] = np.clip(((obs - bg * (1 - a)) / np.maximum(a, 1e-3))[ok], 0, 1)
        rows.append(k)
        rgb.append(est[None])
    return np.array(rows), np.concatenate(rgb)


def read_note(R, shot, out, cfg):
    M = R.hex_mask
    rows, rgb_all = learned_icons(R, out)
    names = [R.icon_names[k] for k in rows]
    A = R.p_a[rows][:, M]
    solid = R.p_solid[rows][:, M]
    n_solid = np.maximum(solid.sum(axis=1), 1)
    usable = solid.sum(axis=1) >= 12            # icons with enough solid pixels to judge alone
    rgb, gray = rgb_all[:, M], R.p_gray[rows][:, M]
    coarse = R.coarse[M]
    every = np.ones(int(M.sum()), bool)
    for cell in candidate_cells():
        cx, cy = hex_center(cell)
        o = R.cell(shot, cx - 8, cy - 8)[M]
        gap = R.cell(R.base, cx - 8, cy - 8)[M]
        vac = R.vacant_bg(cell).reshape(-1, 3)[R.pick][M]
        e_gap = float(np.abs(o - gap).mean() * 255)
        e_vac = float(np.abs(o - vac).mean() * 255)
        empty_best = min(e_gap, e_vac)
        if empty_best < 2.5:                    # plainly empty or plainly not on the note
            out.scores[cell] = (round(e_gap, 1), round(e_vac, 1), "-", "-", 0)
            if e_vac < e_gap:
                out.cells[cell] = None
            continue

        def node(idx, m):                       # placed aspect in colour, over the empty hex
            a = A[idx][:, m]
            return rgb[idx][:, m] * a + vac[m][None] * (1 - a)

        def mono(idx, m):                       # placed but not linked to an anchor: grey
            a = A[idx][:, m] * MONO_ALPHA
            return gray[idx][:, m] * MONO_RGB * a + vac[m][None] * (1 - a)

        e_node, k_node = _best(o, node, coarse, every)
        e_mono, k_mono = _best(o, mono, coarse, every)
        # anchor: an orb glows underneath, so judge only the solid pixels of the icon
        d = _err(o, rgb)
        e_root = np.where(usable, (d * solid).sum(axis=1) / n_solid, 1e9)
        k_root = int(e_root.argmin())
        options = [(e_node, "node", k_node), (e_mono, "mono", k_mono),
                   (float(e_root[k_root]), "root", k_root)]
        sc, kind, k = min(options)
        out.scores[cell] = (round(e_gap, 1), round(e_vac, 1), kind, names[k], round(sc, 1))
        if sc < cfg["max_icon_error"] and sc + cfg["icon_margin"] < empty_best:
            out.cells[cell] = names[k]
            if kind == "mono":
                out.loose.add(cell)
            elif kind == "root" and (names[k] != names[k_node] or e_node - sc > 3):
                out.roots.add(cell)             # something glows under it: an anchor
        elif empty_best < cfg["empty_hex_error"]:
            if e_vac < e_gap:
                out.cells[cell] = None
        else:
            out.unknown.append(cell)


def color_fix(R, img):
    """Undo small brightness / tint / gamma differences between the screen and the textures,
    fitted per channel on parts of the GUI that never change."""
    flat = img.reshape(-1, 3)
    ref = R.base.reshape(-1, 3)
    out = img.copy()
    fits = []
    for c in range(3):
        x = flat[R.calib_idx, c]
        y = ref[R.calib_idx, c]
        keep = np.ones(len(x), bool)
        coef = np.array([0.0, 1.0, 0.0])
        for _ in range(2):
            if keep.sum() < 50:
                return img, None
            coef = np.polyfit(x[keep], y[keep], 2)
            res = np.abs(np.polyval(coef, x) - y)
            keep = res < max(3 * np.median(res), 2 / 255)
        g = np.polyval(coef, np.array([0.1, 0.9]))
        if not (0.6 < (g[1] - g[0]) / 0.8 < 1.5):
            return img, None                     # implausible: leave the image alone
        out[..., c] = np.polyval(coef, img[..., c])
        fits.append(coef)
    return np.clip(out, 0, 1), fits


def read(R, shot, cfg):
    """shot: BGR uint8 crop of exactly the GUI (GUI_W*s x GUI_H*s)."""
    img = shot.astype(np.float32) / 255.0
    if cfg.get("color_fix", True):
        img, _ = color_fix(R, img)
    out = Reading()
    read_pools(R, img, out, cfg)
    read_note(R, img, out, cfg)
    return out


# ------------------------------------------------------------------------ finding the GUI
def frame_error(R, shot, x0, y0):
    """Mean colour difference between the screen at (x0, y0) and the GUI's fixed wooden frame,
    on a scattered sample of frame pixels (a regular stride would hide 1 px shifts)."""
    s = R.s
    h, w = GUI_H * s, GUI_W * s
    if x0 < 0 or y0 < 0 or x0 + w > shot.shape[1] or y0 + h > shot.shape[0]:
        return 1e9
    if not hasattr(R, "frame_idx"):
        idx = np.flatnonzero(R.frame_mask)
        R.frame_idx = (idx // w, idx % w)
        R.frame_ref = R.frame[R.frame_idx]
        R.frame_sub = (R.frame_idx[0][::7], R.frame_idx[1][::7])
        R.frame_sub_ref = R.frame[R.frame_sub]
    yy, xx = R.frame_sub
    obs = shot[yy + y0, xx + x0].astype(np.float32) / 255.0
    return float(np.abs(obs - R.frame_sub_ref).mean() * 255)


def _refine(R, shot, x0, y0):
    """Best placement to the screen pixel around (x0, y0)."""
    s = R.s
    best = (frame_error(R, shot, x0, y0), x0, y0)
    for dx in range(-(s - 1), s):
        for dy in range(-(s - 1), s):
            if dx or dy:
                e = frame_error(R, shot, x0 + dx, y0 + dy)
                if e < best[0]:
                    best = (e, x0 + dx, y0 + dy)
    return best[1], best[2]


def locate(shot, renderers, gui_scale, unicode, cfg):
    """Find (scale, x0, y0) of the research table in a client-area screenshot."""
    H, W = shot.shape[:2]
    s0 = mc_gui_scale(W, H, gui_scale, unicode)
    order = [s0] + [s for s in range(1, 9) if s != s0]
    best = (1e9, None)
    for s in order:
        if GUI_W * s > W or GUI_H * s > H:
            continue
        R = renderers(s)
        sw, sh = -(-W // s), -(-H // s)
        gx, gy = (sw - GUI_W) // 2, (sh - GUI_H) // 2
        for dx in (0, -1, 1):
            for dy in (0, -1, 1):
                e = frame_error(R, shot, (gx + dx) * s, (gy + dy) * s)
                if e < best[0]:
                    best = (e, (s, (gx + dx) * s, (gy + dy) * s))
        if best[0] < cfg["frame_error"]:
            s, x0, y0 = best[1]
            x0, y0 = _refine(R, shot, x0, y0)
            return (s, x0, y0), best[0]
    # not where Minecraft would put it: search the whole image at each scale
    for s in order:
        if GUI_W * s > W or GUI_H * s > H:
            continue
        R = renderers(s)
        small = cv2.resize(shot, (W // s, H // s), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        tmpl = cv2.resize((R.frame * 255).astype(np.uint8), (GUI_W, GUI_H),
                          interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        mask = cv2.resize(R.frame_mask.astype(np.uint8), (GUI_W, GUI_H),
                          interpolation=cv2.INTER_NEAREST).astype(np.float32)
        mask3 = cv2.merge([mask, mask, mask])
        res = cv2.matchTemplate(small, tmpl, cv2.TM_SQDIFF, mask=mask3)
        _, _, loc, _ = cv2.minMaxLoc(res)
        for dx in range(-s, s + 1):
            for dy in range(-s, s + 1):
                e = frame_error(R, shot, loc[0] * s + dx, loc[1] * s + dy)
                if e < best[0]:
                    best = (e, (s, loc[0] * s + dx, loc[1] * s + dy))
        if best[0] < cfg["frame_error"]:
            s, x0, y0 = best[1]
            return (s, *_refine(renderers(s), shot, x0, y0)), best[0]
    return None, best[0]


# ------------------------------------------------------------------------ debug picture
def annotate(R, shot, reading, plan=()):
    s = R.s
    img = shot.copy()
    planned = dict(plan)
    font = cv2.FONT_HERSHEY_SIMPLEX
    fs = 0.25 * s
    for cell in candidate_cells():
        cx, cy = hex_center(cell)
        p = (cx * s, cy * s)
        if cell in planned:
            col, txt = (0, 140, 255), planned[cell]
        elif cell in reading.unknown:
            col, txt = (0, 0, 255), "?"
        elif cell in reading.cells:
            a = reading.cells[cell]
            col = (0, 200, 0) if cell in reading.roots else (200, 120, 0) if a else (160, 160, 160)
            txt = a or ""
        else:
            continue
        cv2.circle(img, p, 7 * s, col, 1)
        if txt:
            cv2.putText(img, txt[:5], (p[0] - 7 * s, p[1] + 11 * s), font, fs, col, 1, cv2.LINE_AA)
    for i, a, drained, sc in reading.pool:
        x, y = pool_slot(i)
        col = (0, 0, 255) if a is None else (120, 120, 120) if drained else (0, 200, 0)
        cv2.rectangle(img, (x * s, y * s), ((x + 16) * s - 1, (y + 16) * s - 1), col, 1)
        cv2.putText(img, (a or "?")[:4], (x * s + 1, (y + 16) * s - 2), font, fs * 0.8, col, 1, cv2.LINE_AA)
    return img
