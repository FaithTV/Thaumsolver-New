# Thaumcraft research auto-solver (GTNH 2.9.2)

Simple slop program that was made over a few hours. It is filled with stupid inside jokes and unneccesary addons (like the achievements tab), but it does actually work as a solver.

Press a key with the Research Table open. It reads the note and your aspect pools off the
Minecraft window, works out how to link every anchor, and drags the aspects in for you, usually
in a second or two.

**No calibration and no labelling icons.** It finds your GTNH install and reads the Research Table
layout and every aspect icon straight from the game's own mod jars. It then compares the screen
against exactly what the game would draw. That works at any GUI scale and window size.

## Setup (once)

1. Install Python 3.10+ (on Windows, tick "Add to PATH").
2. Open a terminal in this folder and run:

       pip install -r requirements.txt

3. Check that it found everything (start the game first):

       python tc_auto.py doctor

   You should see your GTNH folder, "Aspect icons loaded: 69 of 69", and the Minecraft window.

## Window app and .exe

`python tc_gui.py` opens a small window with Solve / Preview / Debug capture / Check setup
buttons and a log. The F7/F8/F9 hotkeys work while it's open; click a key cap in the window to
rebind one (Ctrl/Shift/Alt combos work). The banner is decoration: click the aspects, poke Farmer Joe (drawn from a
Minecraft skin; drop a `mascot_skin.png` next to the program to swap it), or tick *Calm mode*
to switch it off. The *Achievements* button lists 25 achievements (some secret); progress is
saved in `achievements.json` next to the program - delete it to start over.

`dist\ThaumSolver.exe` is the same window app as a single file, and `dist\ThaumSolver.zip`
is the package to share (exe, `README.txt`, source). Rebuild both after changing the code:

    powershell -ExecutionPolicy Bypass -File build.ps1

The first build creates a clean Python environment in `build\venv`, so the .exe only
contains what it needs. `config.json`, `cache\` and `debug\` live next to the .exe.

## Use from the terminal

    python tc_auto.py

Leave that terminal open, go into Minecraft, and open a Research Table that has scribing tools
and a research note in it.

| key | what it does |
|---|---|
| **F8** | solve the note: reads it, places the aspects, then checks they all landed |
| **F7** | preview: reads and plans, saves `debug/last_scan.png`, places nothing |
| **F9** | debug capture: saves the screen plus what was read into `debug/` |

- Minecraft must be the active window. The keys do nothing while another window is in front.
- Don't touch the mouse while it places aspects.
- **Emergency stop:** fling the mouse into a screen corner, or press Ctrl+C in the terminal.

It only uses aspects you have at least one of. If a note can't be solved, it tells you which
anchor has no partner in your pools; combine or scan one, then press F8 again. Aspects you
already placed stay put and get built on. Grey ones (placed but not yet linked) count as filled
hexes.

Other commands:

    python tc_auto.py solve        solve once after a 3 s countdown
    python tc_auto.py preview      plan once, no placing
    python tc_auto.py capture      same as F9
    python tc_auto.py selftest     offline test of the reader and solver (no game needed)
    python tc_auto.py chain ignis aqua 3     plain chain calculator

## Settings (`config.json`, created on first run)

| key | what it does |
|---|---|
| `avoid` | aspects to use only as a last resort, e.g. `["alienis", "vitium"]` |
| `never_use` | aspects never to place |
| `drag_hold`, `drag_move`, `after_drop` | raise these if drops get missed (low FPS) |
| `gui_calm` | `true` switches off the window's animations |
| `joe_voice` | Farmer Joe reads his speeches aloud with the Windows voice (also a checkbox) |
| `joe_ip_jokes` | `false` stops Joe from looking up and saying your public IP (it asks api.ipify.org) - turn this off before streaming |
| `hotkey_solve` / `hotkey_preview` / `hotkey_capture` | change the keys (`"f8"`, `"ctrl+shift+s"`, ...), or click a key cap in the window |
| `minecraft_dir` | set this if it picks the wrong instance or can't find yours |
| `window_title` | pattern for the game window title |
| `gui_scale` | force a GUI scale instead of reading `options.txt` |
| `max_icon_error`, `empty_hex_error`, ... | recognition limits. Leave them alone unless F9 shows misreads |

New aspects from other mods: create `extra_aspects.json` with
`{"newaspect": ["component1", "component2"]}` (Latin names). The aspect data in `tc_data.py`
was read from the GTNH 2.9.2 jars and covers all 69 aspects.

## Troubleshooting

- **"No research table on screen"**: the table must be open and fully visible. Press F9 and look
  at `debug/last_capture.png`. If the GUI looks different (a resource pack, another GUI mod),
  that's the cause.
- **Some hexes or slots read wrong**: press F9 and open `debug/last_capture_read.png`.
  Green = anchors, blue = placed aspects, grey = empty hexes, red = couldn't read.
  `debug/last_capture_scores.txt` has the numbers behind each guess.
- **"placement(s) didn't show up"**: you ran out of that aspect or of ink, or the game missed a
  fast drag (raise `drag_hold`).
- Check your server's rules before using it on multiplayer. Some servers ban macros.

## How it works

- `tc_assets.py` finds the GTNH instance (Prism, MultiMC, CurseForge, ATLauncher, ...) and reads
  textures out of the mod jars.
- `tc_vision.py` holds the ThaumcraftResearchTweaks layout (window 342x279 GUI px, two 4x12
  aspect pools, a 150x150 parchment with a size-9 flat-topped hex grid). It renders what each
  pool slot and hex would look like for every aspect, then picks the closest match. It also
  fits out small brightness or colour differences first.
- `tc_solver.py` routes chains of linking aspects across the hex grid until every anchor is
  connected, using only aspects in your pools.
- `tc_auto.py` handles the window, hotkeys, dragging and checking the result.

## Planned next

Full research automation: type a research name, and it opens the Thaumonomicon, takes the note,
solves it in the table, and moves on to the next research. The table solver here is built to be
the core of that.
