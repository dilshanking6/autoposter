NICHES = {
    "psychology": {
        "desc": "Dark Psychology & Motivation: insaani behaviour, manipulation ke signs, mindset, discipline",
        "tone": "serious",
    },
    "tech_ai": {
        "desc": "Tech & AI facts: AI tools, gadgets, internet ke hidden tricks, future tech",
        "tone": "energetic",
    },
    "finance": {
        "desc": "Paisa & Finance basics India: saving habits, SIP/compounding ka concept, budgeting, tax basics. Kisi specific stock/scheme ki salah nahi.",
        "tone": "energetic",
    },
    "history_mystery": {
        "desc": "Itihas & Rahasya: sach me hui historical ghatnayein, famous mysteries, purane kisse",
        "tone": "storytelling",
    },
    "health": {
        "desc": "Health facts: aam taur par mani gayi healthy habits (neend, paani, walk). Koi ilaaj ya cure ka daava nahi.",
        "tone": "storytelling",
    },
}

TEMPLATES = ["kinetic", "explainer", "cinematic"]
TRANSITIONS = ["slide", "zoom", "fade"]
FONT_KEYS = ["hind", "mukta", "khand", "baloo", "noto"]

THEMES = {
    "neon": dict(bg1="#0a0a1f", bg2="#2b0a4d", accent="#00f0ff", accent2="#ff2bd6", text="#ffffff"),
    "gold": dict(bg1="#0b0b0b", bg2="#2a2008", accent="#ffc83d", accent2="#ff7a18", text="#fff8e7"),
    "blood": dict(bg1="#0d0000", bg2="#3a0505", accent="#ff3b3b", accent2="#ffb199", text="#ffffff"),
    "matrix": dict(bg1="#00110a", bg2="#02331f", accent="#27ff8f", accent2="#b6ff3b", text="#eafff4"),
    "ocean": dict(bg1="#021428", bg2="#0b3d6b", accent="#4cc9ff", accent2="#ffd166", text="#f0faff"),
    "sunset": dict(bg1="#1a0836", bg2="#6b1f4a", accent="#ff9f43", accent2="#ff4d8d", text="#fff5ee"),
}

NICHE_THEMES = {
    "psychology": ["blood", "neon", "gold"],
    "tech_ai": ["neon", "ocean", "matrix"],
    "finance": ["gold", "matrix", "ocean"],
    "history_mystery": ["sunset", "gold", "blood"],
    "health": ["matrix", "ocean", "sunset"],
}
