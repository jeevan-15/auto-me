"""All channel settings live here. Edit NICHE, CHANNEL_NAME and the feeds to re-brand."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUTPUT_DIR = ROOT / "output"
WORK_DIR = ROOT / "work"
MODEL_DIR = ROOT / "models"
HISTORY_FILE = ROOT / "history.json"

CHANNEL_NAME = "DR. HUGH EXPLAINS"
NICHE = (
    "Funny, story-driven answers to everyday 'why does this happen?' and 'how does that work?' questions "
    "(body, brain, food, home, animals, weather, sleep, sound, gadgets), told by Dr. Hugh, a cheerful, "
    "slightly chaotic scientist. Plain language anyone can follow, accurate, never a school lecture, "
    "no medical advice, nothing gory, no conspiracy content."
)
CATEGORIES = ["the human body", "the brain and mind", "food and kitchen", "things around the house",
              "animals and pets", "weather and sky", "sleep and dreams", "sound and senses", "phones and gadgets"]

# ---------------- video ----------------
WIDTH, HEIGHT, FPS = 1920, 1080, 30
MIN_SECONDS = 485          # hard floor (8:05). The run fails rather than ship anything shorter.
PREFERRED_MIN_SECONDS = 510  # 8:30
TARGET_SECONDS = 545       # what the pacing controller aims for (9:05)
MAX_SECONDS = 630
TRANSITION_FRAMES = 9
ASSET_DIR = ROOT / "assets"

# ---------------- script ----------------
SCENE_COUNT = (14, 16)
WORDS_TARGET = (1580, 1700)
WORDS_MIN = 1520

# ---------------- voice ----------------
# Kokoro (Apache-2.0) runs on the runner itself: no key, no quota.
VOICE = "am_puck"          # others: am_michael, am_fenrir, bm_george
VOICE_LANG = "en-us"
VOICE_SPEED = 1.0
SPEED_RANGE = (0.93, 1.14)
SENTENCE_PAUSE = 0.16
BEAT_PAUSE = 0.14
SCENE_PAUSE = 0.55
DRAMA_PAUSE = 0.45         # comic beat of silence before a twist or a "NOPE"

# ---------------- LLM ----------------
# Tried in order; any other free "flash" model the key can see is appended automatically.
GEMINI_MODELS = ["gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]
LLM_MIN_INTERVAL = 7.0     # seconds between calls, keeps under per-minute limits

# ---------------- brand (matches Dr. Hugh's blueprint-chalkboard art) ----------------
BOARD_TOP = (27, 40, 60)
BOARD_BOTTOM = (50, 68, 88)
CHALK = (236, 242, 250)
YELLOW = (255, 214, 92)
CYAN = (112, 212, 245)
RED = (255, 112, 112)
GREEN = (140, 232, 150)
PINK = (255, 160, 205)
PALETTE = [CYAN, YELLOW, PINK, GREEN]
FONT_FILE = ASSET_DIR / "PatrickHand-Regular.ttf"   # SIL Open Font License, see assets/OFL.txt
CAPTION_FONT = "Patrick Hand"

# ---------------- rotation ----------------
FRAMEWORKS = {
    "detective": "Dr. Hugh investigates the question like a ridiculous crime: suspects, false leads, a confession.",
    "wrong_guesses": "Dr. Hugh tries three popular explanations, each collapsing funnier than the last, before the real one.",
    "day_in_your_life": "Follow 'you' through one ordinary day in which the phenomenon keeps ambushing you.",
    "body_office": "Personify the parts involved as co-workers in a chaotic office who argue, then explain the real mechanism.",
    "courtroom": "Put the annoying phenomenon on trial: accusation, witnesses, a surprise piece of evidence, a verdict.",
    "tiny_experiments": "Give the viewer safe ten-second experiments to try now; each result unlocks the next clue.",
    "ancestors": "Jump between your modern problem and a stone-age ancestor to show why the feature exists at all.",
}
HOOK_STYLES = {
    "caught_in_the_act": "Start in the middle of an embarrassingly relatable moment happening to 'you' right now.",
    "weird_question": "Open with the question in its funniest, most specific form.",
    "bet_you": "Dare the viewer: a confident playful bet about something they have done or felt.",
    "try_this": "Ask the viewer to do a harmless three-second action and notice something odd.",
    "absurd_picture": "Open on an absurd but accurate image of what is happening inside or around them.",
}

# ---------------- trend sources (every one is optional at runtime) ----------------
_GN = "https://news.google.com/rss/search?hl=en-US&gl=US&ceid=US:en&q="
FEEDS = [
    _GN + "%22why+do+we%22+scientists+explain+when:14d",
    _GN + "%22why+does%22+science+explains+when:14d",
    _GN + "study+reveals+why+people+everyday+when:7d",
    "https://www.sciencedaily.com/rss/mind_brain.xml",
    "https://www.sciencedaily.com/rss/health_medicine.xml",
    "https://www.livescience.com/feeds/all",
    "https://theconversation.com/us/technology/articles.atom",
    "https://www.reddit.com/r/explainlikeimfive/top/.rss?t=week",
    "https://www.reddit.com/r/askscience/top/.rss?t=week",
    "https://www.reddit.com/r/NoStupidQuestions/top/.rss?t=day",
]
USER_AGENT = ("deep-question-video-bot/1.0 (https://github.com/"
              + os.environ.get("GITHUB_REPOSITORY", "local/dev") + ")")
