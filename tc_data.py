"""
Aspect data for GT New Horizons 2.9.2.

Read straight out of the mod jars in the pack (Thaumcraft 4.2.3.5, GregTech, Forbidden Magic,
Magic Bees, Avaritia, Thaumic Boots): each aspect's two components, its colour, and where its
icon texture lives. Keys are the names the game shows (Latin). GregTech registers its newer
aspects under internal tags (custom1..custom5); those are listed in TAGS.

Add aspects from other mods without editing this file: extra_aspects.json next to it,
e.g.  {"newaspect": ["component1", "component2"]}
"""

PRIMALS = ["aer", "terra", "ignis", "aqua", "ordo", "perditio"]


def _tc(name):
    return [f"thaumcraft:textures/aspects/{name}.png"]


def _gt(name):
    return [f"gregtech:textures/aspects/{name.upper()}.png"]


# name: (component, component, colour 0xRRGGBB, [texture candidates])
ASPECTS = {
    # primals
    "aer": (None, None, 0xFFFF7E, _tc("aer")),
    "terra": (None, None, 0x56C000, _tc("terra")),
    "ignis": (None, None, 0xFF5A01, _tc("ignis")),
    "aqua": (None, None, 0x3CD4FC, _tc("aqua")),
    "ordo": (None, None, 0xD5D4EC, _tc("ordo")),
    "perditio": (None, None, 0x404040, _tc("perditio")),
    # Thaumcraft 4.2
    "alienis": ("vacuos", "tenebrae", 0x805080, _tc("alienis")),
    "arbor": ("aer", "herba", 0x876531, _tc("arbor")),
    "auram": ("praecantatio", "aer", 0xFFC0FF, _tc("auram")),
    "bestia": ("motus", "victus", 0x9F6409, _tc("bestia")),
    "cognitio": ("ignis", "spiritus", 0xFFC2B3, _tc("cognitio")),
    "corpus": ("mortuus", "bestia", 0xEE478D, _tc("corpus")),
    "exanimis": ("motus", "mortuus", 0x3A4000, _tc("exanimis")),
    "fabrico": ("humanus", "instrumentum", 0x809D80, _tc("fabrico")),
    "fames": ("victus", "vacuos", 0x9A0305, _tc("fames")),
    "gelum": ("ignis", "perditio", 0xE1FFFF, _tc("gelum")),
    "herba": ("victus", "terra", 0x01AC00, _tc("herba")),
    "humanus": ("bestia", "cognitio", 0xFFD7C0, _tc("humanus")),
    "instrumentum": ("humanus", "ordo", 0x4040EE, _tc("instrumentum")),
    "iter": ("motus", "terra", 0xE0585B, _tc("iter")),
    "limus": ("victus", "aqua", 0x01F800, _tc("limus")),
    "lucrum": ("humanus", "fames", 0xE6BE44, _tc("lucrum")),
    "lux": ("aer", "ignis", 0xFFF663, _tc("lux")),
    "machina": ("motus", "instrumentum", 0x8080A0, _tc("machina")),
    "messis": ("herba", "humanus", 0xE1B371, _tc("messis")),
    "metallum": ("terra", "vitreus", 0xB5B5CD, _tc("metallum")),
    "meto": ("messis", "instrumentum", 0xEEAD82, _tc("meto")),
    "mortuus": ("victus", "perditio", 0x887788, _tc("mortuus")),
    "motus": ("aer", "ordo", 0xCDCCF4, _tc("motus")),
    "pannus": ("instrumentum", "bestia", 0xEAEAC2, _tc("pannus")),
    "perfodio": ("humanus", "terra", 0xDCD2D8, _tc("perfodio")),
    "permutatio": ("perditio", "ordo", 0x578357, _tc("permutatio")),
    "potentia": ("ordo", "ignis", 0xC0FFFF, _tc("potentia")),
    "praecantatio": ("vacuos", "potentia", 0x9700C0, _tc("praecantatio")),
    "sano": ("victus", "ordo", 0xFF2F34, _tc("sano")),
    "sensus": ("aer", "spiritus", 0x0FD9FF, _tc("sensus")),
    "spiritus": ("victus", "mortuus", 0xEBEBFB, _tc("spiritus")),
    "telum": ("instrumentum", "ignis", 0xC05050, _tc("telum")),
    "tempestas": ("aer", "aqua", 0xFFFFFF, _tc("tempestas")),
    "tenebrae": ("vacuos", "lux", 0x222222, _tc("tenebrae")),
    "tutamen": ("instrumentum", "terra", 0x00C0C0, _tc("tutamen")),
    "vacuos": ("aer", "perditio", 0x888888, _tc("vacuos")),
    "venenum": ("aqua", "perditio", 0x89F000, _tc("venenum")),
    "victus": ("aqua", "terra", 0xDE0005, _tc("victus")),
    "vinculum": ("motus", "perditio", 0x9A8080, _tc("vinculum")),
    "vitium": ("praecantatio", "perditio", 0x800080, _tc("vitium")),
    "vitreus": ("terra", "ordo", 0x80FFFF, _tc("vitreus")),
    "volatus": ("aer", "motus", 0xE7E7D7, _tc("volatus")),
    # Forbidden Magic
    "desidia": ("vinculum", "spiritus", 0x6E6E6E, ["forbidden:textures/aspects/desidia.png"]),
    "gula": ("fames", "vacuos", 0xD59C46, ["forbidden:textures/aspects/gula.png"]),
    "infernus": ("ignis", "praecantatio", 0xFF0000, ["forbidden:textures/aspects/infernus.png"]),
    "invidia": ("sensus", "fames", 0x00BA00, ["forbidden:textures/aspects/invidia.png"]),
    "ira": ("telum", "ignis", 0x870404, ["forbidden:textures/aspects/ira.png"]),
    "luxuria": ("corpus", "fames", 0xFFC1CE, ["forbidden:textures/aspects/luxuria.png"]),
    "superbia": ("volatus", "vacuos", 0x9639FF, ["forbidden:textures/aspects/superbia.png"]),
    # Magic Bees (Thaumic Boots / Thaumic Insurgence ship their own copy of the icon)
    "tempus": ("vacuos", "ordo", 0xB68CFF, ["magicbees:textures/aspects/tempus.png",
                                            "thaumicboots:textures/aspects/tempus.png",
                                            "thaumicinsurgence:textures/aspects/tempus.png"]),
    # Thaumic Boots
    "caelum": ("vitreus", "metallum", 0x5E74CF, ["thaumicboots:textures/aspects/space.png"]),
    "tabernus": ("tutamen", "iter", 0x4C8569, ["thaumicboots:textures/aspects/boots.png"]),
    # Avaritia
    "terminus": ("lucrum", "alienis", 0xB90000, ["avaritia:textures/misc/terminus.png"]),
    # GregTech
    "electrum": ("potentia", "machina", 0xC0EEEE, _gt("electrum")),
    "magneto": ("metallum", "iter", 0xC0C0C0, _gt("magneto")),
    "nebrisum": ("perfodio", "lucrum", 0xEEEE7E, _gt("nebrisum")),
    "radio": ("lux", "potentia", 0xC0FFC0, _gt("radio")),
    "strontio": ("cognitio", "perditio", 0xEEC2B3, _gt("strontio")),
    "aequalitas": ("cognitio", "ordo", 0xEEF0EA, _gt("aequalitas")),
    "vesania": ("cognitio", "vitium", 0x1B122C, _gt("vesania")),
    "primordium": ("vacuos", "motus", 0xF7F7DB, _gt("primordium")),
    "astrum": ("lux", "primordium", 0x2D2C2B, _gt("astrum")),
    "gloria": ("humanus", "iter", 0xFFE980, _gt("gloria")),
}

# internal tag the game uses, where it differs from the shown name
TAGS = {"aequalitas": "custom1", "vesania": "custom2", "primordium": "custom3",
        "astrum": "custom4", "gloria": "custom5"}

ENGLISH = {
    "aer": "air", "terra": "earth", "ignis": "fire", "aqua": "water", "ordo": "order",
    "perditio": "entropy", "vacuos": "void", "lux": "light", "potentia": "energy",
    "motus": "motion", "victus": "life", "tempestas": "weather", "gelum": "cold",
    "vitreus": "crystal", "mortuus": "death", "volatus": "flight", "tenebrae": "darkness",
    "spiritus": "soul", "sano": "heal", "iter": "travel", "venenum": "poison",
    "alienis": "eldritch", "praecantatio": "magic", "auram": "aura", "vitium": "taint",
    "limus": "slime", "herba": "plant", "arbor": "tree", "bestia": "beast",
    "corpus": "flesh", "exanimis": "undead", "cognitio": "mind", "sensus": "senses",
    "humanus": "man", "messis": "crop", "meto": "harvest", "metallum": "metal",
    "perfodio": "mine", "instrumentum": "tool", "telum": "weapon", "tutamen": "armor",
    "fames": "hunger", "lucrum": "greed", "fabrico": "craft", "pannus": "cloth",
    "machina": "mechanism", "vinculum": "trap", "permutatio": "exchange", "ira": "wrath",
    "infernus": "nether", "gula": "gluttony", "invidia": "envy", "desidia": "sloth",
    "superbia": "pride", "luxuria": "lust", "tempus": "time", "electrum": "electricity",
    "magneto": "magnetism", "nebrisum": "cheatiness", "radio": "radiation",
    "strontio": "stupidity", "aequalitas": "equality", "vesania": "insanity",
    "primordium": "origin", "astrum": "star", "gloria": "glory", "caelum": "celestial",
    "tabernus": "boots", "terminus": "apocalypse",
}
