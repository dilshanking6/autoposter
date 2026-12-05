import random

# kind: study | tech | biz.  src: none | wiki | github | hn | devto
CATS = {
    "exam_formula": dict(
        series="Exam Formula Lab", tone="serious", styles=["paper", "gold"], src="none", keyword="PDF",
        desc="Board/exam ke liye Class 9-12 Science ya Maths ka ek concept ya formula (jaise Light, Electricity, Trigonometry, Chemical reactions), trick + trap + ek solved example ke saath",
        cta="Is topic ke poore notes ka PDF chahiye?", link_label="PDF notes"),
    "business": dict(
        series="Business Mind", tone="storytelling", styles=["gold", "paper", "neon"], src="wiki", keyword="PDF",
        desc="Businessman/company ki sach me hui kahani ya ek business-mind concept (pricing, brand, scale, mistakes) jisse log seekh sakein",
        cta="Is poore breakdown ka PDF chahiye?", link_label="PDF breakdown"),
    "invention": dict(
        series="Invention Files", tone="storytelling", styles=["gold", "paper"], src="wiki", keyword="PDF",
        desc="Kisi mashhoor invention/discovery ki asli kahani: kisne, kab, kyun, aur aaj uska asar",
        cta="Is poori story ka PDF chahiye?", link_label="PDF story"),
    "tech_app": dict(
        series="App Radar", tone="energetic", styles=["neon", "gold"], src="hn_show", keyword="LINK",
        desc="Ek naya tech/app/tool jo abhi chal raha hai: kya karta hai, kaise kaam karta hai, kiske kaam ka",
        cta="Is app ka link aur poora workflow chahiye?", link_label="Link + workflow"),
    "github_repo": dict(
        series="GitHub Gems", tone="energetic", styles=["neon", "gold"], src="github",
        gh_queries=["stars:>150", "topic:developer-tools stars:>80", "topic:cli stars:>80", "topic:automation stars:>80"],
        keyword="LINK", desc="Ek trending GitHub repo: kya hai, kyun useful hai, kaise use karein (real README ke hisaab se)",
        cta="Is repo ka link aur setup steps chahiye?", link_label="Repo link + setup"),
    "web_dev": dict(
        series="Dev Toolbox", tone="energetic", styles=["neon", "gold", "paper"], src="devto",
        tags=["webdev", "javascript", "react", "css", "nextjs", "typescript"], keyword="LINK",
        desc="Web developer ke liye ek useful technique/tool/concept, chhote code example ke saath",
        cta="Is ka poora workflow aur link chahiye?", link_label="Link + workflow"),
    "ai_agents": dict(
        series="Agent Lab", tone="energetic", styles=["neon", "gold"], src="github",
        gh_queries=["topic:ai-agents stars:>60", "topic:llm-agent stars:>60", "topic:mcp stars:>60", "topic:agentic-ai stars:>60"],
        keyword="LINK", desc="AI agents ka ek framework/project: kaise kaam karta hai, workflow, kaha use hota hai",
        cta="Is agent ka link aur poora workflow chahiye?", link_label="Link + workflow"),
    "ai_launch": dict(
        series="AI Launch Radar", tone="energetic", styles=["neon", "gold"], src="hn_ai", keyword="LINK",
        desc="Abhi launch hua koi naya AI model/tool/feature: kya naya hai, kiske liye, limits kya hain",
        cta="Is launch ka link aur details chahiye?", link_label="Link + details"),
}

STYLE_THEMES = {
    "paper": [dict(mode="light", bg="#f7ecd3", bg2="#efdfb8", ink="#1b1f2e", muted="#6b6350", accent="#e03b3b", accent2="#2563eb",
                   accent3="#15803d", accent4="#7c3aed", card="#ffffff", border="#1b1f2e", pill="#e03b3b", pillText="#ffffff")],
    "neon": [
        dict(mode="dark", bg="#03080a", bg2="#071a15", ink="#f2fff9", muted="#8fb3a6", accent="#19e6a4", accent2="#38bdf8",
             accent3="#f59e0b", accent4="#a78bfa", card="#ffffff0d", border="#19e6a4", pill="#19e6a4", pillText="#03080a"),
        dict(mode="dark", bg="#05050f", bg2="#150a2e", ink="#f5f3ff", muted="#a5a0c8", accent="#22d3ee", accent2="#e879f9",
             accent3="#34d399", accent4="#fbbf24", card="#ffffff0d", border="#22d3ee", pill="#22d3ee", pillText="#05050f"),
    ],
    "gold": [dict(mode="dark", bg="#0b0b0e", bg2="#1c1608", ink="#fff7e6", muted="#b8a98a", accent="#fbbf24", accent2="#fb7185",
                  accent3="#34d399", accent4="#60a5fa", card="#ffffff0d", border="#fbbf24", pill="#fbbf24", pillText="#0b0b0e")],
}
FONT_KEYS = ["poppins", "montserrat", "outfit", "inter", "lexend"]
TRANSITIONS = ["slide", "zoom", "fade", "scroll"]


def pick_theme(style, rng: random.Random):
    return dict(rng.choice(STYLE_THEMES[style]))


EMOJI_POOL = {
    "exam_formula": ["🧪", "📐", "🔬", "✏️", "🧠", "💡", "⚡", "🔭"],
    "business": ["💰", "📈", "🏢", "💡", "🤝", "🚀", "🧠", "🏆"],
    "invention": ["💡", "⚙️", "🔬", "🧬", "🚀", "🏆", "📜", "🔭"],
    "tech_app": ["📱", "⚡", "🚀", "🤖", "✨", "🔥", "🧩", "💻"],
    "github_repo": ["🐙", "💻", "⭐", "🛠️", "🔥", "🧩", "📦", "⚡"],
    "web_dev": ["🌐", "💻", "🎨", "⚛️", "🧩", "🔥", "⚡", "🛠️"],
    "ai_agents": ["🤖", "🧠", "⚙️", "🔗", "⚡", "🧩", "🚀", "✨"],
    "ai_launch": ["🚀", "🤖", "✨", "🔥", "⚡", "🧠", "📣", "💥"],
}
EMOTION_DEFAULT = {"serious": "serious and dramatic, slightly slow", "energetic": "excited, fast and energetic",
                   "storytelling": "warm storytelling, curious and suspenseful"}
