"""
Thaumcraft 4 research-note solver.

Two aspects may sit next to each other on a research note (and count as linked) when one
is a direct component of the other. ythri's calculator finds an aspect chain between two
aspects; this module routes chains through the actual hex grid and joins every aspect on
the note. Aspect data lives in tc_data.py (read from the GTNH 2.9.2 mod jars).
"""
import heapq
import json
import os

from tc_data import ASPECTS, ENGLISH, PRIMALS

COMBINATIONS = {k: (v[0], v[1]) for k, v in ASPECTS.items() if v[0]}

from tc_paths import APP_DIR

_extra = os.path.join(APP_DIR, "extra_aspects.json")
if os.path.exists(_extra):
    with open(_extra) as f:
        for k, v in json.load(f).items():
            COMBINATIONS[k.lower()] = (v[0].lower(), v[1].lower())

for _k, _parts in COMBINATIONS.items():
    for _p in _parts:
        if _p not in PRIMALS and _p not in COMBINATIONS:
            raise SystemExit(f"extra_aspects.json: '{_k}' is made of '{_p}', which isn't a "
                             "known aspect. Add it too, or fix the spelling (Latin names).")

ALL_ASPECTS = sorted(set(PRIMALS) | set(COMBINATIONS))

# adjacency: aspect -> set of aspects it may touch
LINKS = {a: set() for a in ALL_ASPECTS}
for compound, (a, b) in COMBINATIONS.items():
    for part in (a, b):
        LINKS.setdefault(part, set())
        LINKS[compound].add(part)
        LINKS[part].add(compound)


def _tier(aspect, memo={}):
    if aspect in PRIMALS:
        return 0
    if aspect not in memo:
        a, b = COMBINATIONS[aspect]
        memo[aspect] = 1 + max(_tier(a), _tier(b))
    return memo[aspect]


def linked(a, b):
    return b in LINKS.get(a, ())


def resolve_name(text):
    """Accept Latin or English names (or an unambiguous prefix) -> Latin name."""
    t = text.strip().lower()
    if t in LINKS:
        return t
    rev = {v: k for k, v in ENGLISH.items()}
    if t in rev:
        return rev[t]
    hits = {a for a in ALL_ASPECTS if a.startswith(t)} | {rev[e] for e in rev if e.startswith(t)}
    return hits.pop() if len(hits) == 1 else None


def find_chain(src, dst, min_steps=1, unavailable=()):
    """Same job as the ythri calculator: shortest aspect chain src -> dst with at
    least `min_steps` aspects in between. Unavailable aspects cost 100."""
    pq = [(0, [src])]
    seen = set()
    while pq:
        cost, path = heapq.heappop(pq)
        node = path[-1]
        if node == dst and len(path) > min_steps + 1:
            return path
        key = (node, min(len(path), min_steps + 2))
        if key in seen:
            continue
        seen.add(key)
        for nxt in LINKS[node]:
            heapq.heappush(pq, (cost + (100 if nxt in unavailable else 1), path + [nxt]))
    return None


# ---------------------------------------------------------------- hex grid
# Axial coordinates. Neighbour offsets for the lattice q*d0 + r*d1 where d1 is
# d0 rotated by 60 degrees.
NEIGHBOURS = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, -1), (-1, 1)]


def neighbours(cell):
    q, r = cell
    return [(q + dq, r + dr) for dq, dr in NEIGHBOURS]


def hex_distance(a, b):
    dq, dr = a[0] - b[0], a[1] - b[1]
    return (abs(dq) + abs(dr) + abs(dq + dr)) // 2


def components(cells):
    """Groups of filled cells joined through linked neighbours."""
    filled = {c for c, a in cells.items() if a}
    comp, out = {}, []
    for start in filled:
        if start in comp:
            continue
        idx = len(out)
        group, stack = set(), [start]
        comp[start] = idx
        while stack:
            c = stack.pop()
            group.add(c)
            for n in neighbours(c):
                if n in filled and n not in comp and linked(cells[c], cells[n]):
                    comp[n] = idx
                    stack.append(n)
        out.append(group)
    return out


def solve(cells, available=None, avoid=(), attempts=40, penalty=()):
    """Try the greedy router with different starting groups / tie-breaks until one
    completes the note. Returns the cheapest successful plan."""
    import random
    rng = random.Random(0)
    best, err = None, None
    n_groups = len(components(cells))
    for i in range(attempts):
        try:
            plan = _solve_once(cells, available, avoid, penalty=penalty,
                               start=i % max(n_groups, 1), jitter=0 if i < n_groups else 0.6,
                               rng=rng)
        except RuntimeError as e:
            err = e
            continue
        def cost(p):                    # fewest aspects you don't have, then fewest placements
            return (sum(1 for _, a in p if a in penalty), len(p))
        if best is None or cost(plan) < cost(best):
            best = plan
        if i >= n_groups and best is not None:
            break
    if best is None:
        raise err
    return best


def _solve_once(cells, available=None, avoid=(), start=0, jitter=0.0, rng=None, max_rounds=50,
                penalty=()):
    """
    cells: {(q, r): aspect_name or None}. None = empty, usable hex. Cells missing
           from the dict are gaps / outside the note.
    available: aspects you can place (e.g. what's in your aspect list). None = all.
    avoid: aspects to use only as a last resort.
    Returns list of (cell, aspect) placements, in order.
    Raises RuntimeError if the note can't be completed.
    """
    cells = dict(cells)
    usable = set(ALL_ASPECTS if available is None else available) & set(LINKS)
    avoid = set(avoid)
    penalty = set(penalty)

    noise = {a: (rng.random() * jitter if jitter else 0.0) for a in LINKS}

    def weight(a):
        w = 1.0 + 0.01 * _tier(a) + noise[a]        # tiny preference for cheap, low-tier aspects
        if a in penalty:                            # aspects you don't have: only if unavoidable
            w += 10000
        return w + 100 if a in avoid else w

    placements = []
    for _ in range(max_rounds):
        comps = components(cells)
        if len(comps) <= 1:
            return placements
        # grow from the biggest group so we attach the others to it one at a time
        comps.sort(key=lambda g: (-len(g), min(g)))
        if not placements and start:
            comps.insert(0, comps.pop(start % len(comps)))
        main = comps[0]
        owner = {c: i for i, g in enumerate(comps) for c in g}

        # Dijkstra over (cell, aspect). Start: every cell of the main group.
        pq, best, parent = [], {}, {}
        tie = 0
        for c in main:
            st = (c, cells[c])
            best[st] = 0.0
            heapq.heappush(pq, (0.0, tie, st))
            tie += 1
        goal = None
        while pq:
            cost, _, st = heapq.heappop(pq)
            if cost > best.get(st, 1e18):
                continue
            cell, asp = st
            # does this state touch another group?
            if st in parent or cell not in main:
                if any(n in owner and owner[n] != 0 and linked(asp, cells[n])
                       for n in neighbours(cell)):
                    goal = st
                    break
            # cells already used on this path can't be reused
            used = set()
            p = st
            while p in parent:
                used.add(p[0])
                p = parent[p]
            for n in neighbours(cell):
                if n not in cells or cells[n] is not None or n in used:
                    continue
                for nxt in LINKS[asp]:
                    if nxt not in usable:
                        continue
                    ns = (n, nxt)
                    nc = cost + weight(nxt)
                    if nc < best.get(ns, 1e18):
                        best[ns] = nc
                        parent[ns] = st
                        heapq.heappush(pq, (nc, tie, ns))
                        tie += 1
        if goal is None:
            raise RuntimeError(
                "Can't connect every aspect on this note with the aspects available "
                f"({len(comps)} separate groups left).")
        path = []
        p = goal
        while p in parent:
            path.append(p)
            p = parent[p]
        for cell, asp in reversed(path):
            cells[cell] = asp
            placements.append((cell, asp))
    raise RuntimeError("Gave up after too many rounds.")


def missing_aspects(cells, available, avoid=()):
    """What a note would need that isn't in `available`: {aspect: how many}, using as few
    missing aspects as possible. Returns None if the note can't be finished even with every
    aspect (not enough free hexes)."""
    available = set(available)
    try:
        plan = solve(cells, available=None, avoid=avoid,
                     penalty=set(ALL_ASPECTS) - available)
    except RuntimeError:
        return None
    need = {}
    for _, a in plan:
        if a not in available:
            need[a] = need.get(a, 0) + 1
    return need


def check(cells):
    """True if every filled cell is in one linked group."""
    return len(components(cells)) <= 1
