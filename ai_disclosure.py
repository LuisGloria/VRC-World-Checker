from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

LEVEL_NOT_PROVIDED = "not_provided"
LEVEL_NONE_CLAIMED = "none_claimed"
LEVEL_UNCLEAR = "unclear"
LEVEL_PARTIAL = "partial"
LEVEL_EXTENSIVE = "extensive"

LEVELS_WITH_AI_USE = (LEVEL_PARTIAL, LEVEL_EXTENSIVE)

SEVERITY_WARNING = "warning"
SEVERITY_NOTICE = "notice"
SEVERITY_INFO = "info"

# REGEX!! KILL ME!!
AI_TERM = (
    r"(?<!\w)(?:a\.?i\.?|generative\s+ai|gen[\s-]?ai|llms?|chat\s?gpt|gpt[\s-]?\d\w*|midjourney|"
    r"stable\s+diffusion|dall[\s-]?e|copilot|gemini|claude|suno|udio|elevenlabs|firefly|meshy|"
    r"tripo|leonardo\.ai)(?!\w)"
)
# Japanese text has no word boundaries (and kanji count as \w), so these
JP_AI_TERM = r"(?:生成\s*)?AI"

# AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA
NONE_CLAIMED_PATTERNS = [
    rf"\b(?:no|zero|without)\s+(?:any\s+)?(?:use\s+of\s+)?(?:generative\s+)?{AI_TERM}",
    rf"{AI_TERM}[\s-]+(?:free|less)\b",
    rf"{AI_TERM}\s+(?:was|were|is|has\s+been|have\s+been)?\s*(?:not|never)\s+(?:been\s+)?used\b",
    rf"\b(?:didn'?t|did\s+not|don'?t|do\s+not|doesn'?t|does\s+not|haven'?t|have\s+not|hasn'?t|has\s+not|never|won'?t|will\s+not)"
    rf"\s+(?:\w+\s+){{0,2}}?(?:use[sd]?|using)\s+(?:any\s+)?(?:\w+\s+){{0,2}}?{AI_TERM}",
    rf"\bnot\s+(?:made|created|built|generated|written|designed|produced)\s+(?:with|using|by)\s+(?:any\s+)?{AI_TERM}",
    rf"\bnot\s+{AI_TERM}[\s-]+(?:generated|made|assisted|created)",
    rf"{AI_TERM}[\w\s]{{0,15}}[:\-\u2013]\s*(?:none|no|nothing|n/?a|nil|zero)\b",
    r"\b(?:100\s*%\s*|fully\s+|completely\s+|entirely\s+|totally\s+)?(?:human|hand)[\s-]*(?:made|crafted|authored|built|created|drawn|written)\b",
    rf"{JP_AI_TERM}\s*(?:不使用|未使用|なし|無し)",
    rf"{JP_AI_TERM}\s*(?:は|を)?\s*(?:一切\s*)?使(?:用|っ)(?:して|て)?(?:い|お)?(?:ません|ない|りません)",
    r"手作り|ハンドメイド",
]

JAPANESE_USED_PATTERNS = [
    rf"{JP_AI_TERM}\s*(?:を|で|は)?\s*(?:使用|利用|使っ|使い|活用|生成|補助|支援)",
    rf"{JP_AI_TERM}(?:生成|製|作成)",
]

_FULLNESS = r"(?:fully|completely|entirely|totally|100\s*%|mostly|mainly|primarily|largely|heavily)"
EXTENSIVE_PATTERNS = [
    rf"\b{_FULLNESS}\s+{AI_TERM}",
    rf"\b{_FULLNESS}\s+(?:generated|made|created|built|produced|written|designed|assisted)\s+(?:with|using|by|via|through)\s+{AI_TERM}",
    rf"{AI_TERM}.{{0,40}}\b(?:whole|entire|full|complete)\s+(?:world|map|environment|scene|project)",
    rf"\b(?:whole|entire|full|complete)\s+(?:world|map|environment|scene|project).{{0,40}}{AI_TERM}",
    rf"\ball\s+(?:of\s+)?(?:the\s+)?(?:assets|models|textures|art|images|content|visuals|music)\s+(?:are|were|is)\s+(?:{AI_TERM}|generated)",
    r"\bvibe[\s-]?cod\w*",
    r"(?:ほぼ|全て|すべて|全部)\s*(?:の)?\s*(?:生成\s*)?AI",
    r"AI\s*(?:で|により)?\s*(?:全て|すべて|ほぼ)",
]

LIGHT_USE_PATTERN = (
    r"\b(?:some|few|minor|small|slight(?:ly)?|only|just|assist(?:ed|ance|ing)?|help(?:ed|er|ing)?|little|"
    r"occasional(?:ly)?|touch[\s-]?ups?|inspiration|reference|partial(?:ly)?|bit|autocomplete|suggestions?)\b"
    r"|一部|少し|補助|支援"
)

EXCEPTION_PATTERN = (
    r"\b(?:except|apart\s+from|other\s+than|aside\s+from|besides|barring|with\s+the\s+exception)\b|以外|を除き"
)

# What the AI touched, only used for display
CATEGORY_PATTERNS = {
    "images/art": r"\b(?:images?|art|artwork|textures?|logo|thumbnails?|icons?|posters?|skybox|illustrations?|pictures?|visuals?|graphics?|画像|ロゴ|テクスチャ)",
    "3D models": r"\b3d\b|\bmeshes?\b|\bblender\b|3Dモデル",
    "audio": r"\b(?:music|songs?|audio|voices?|sfx|sounds?|soundtrack|narration|vocals?)\b|音楽|音声|BGM",
    "code": r"\b(?:code|coding|scripts?|scripting|udon(?:sharp|graph)?|shaders?|programming|development|developing|c#)\b|スクリプト|コード",
    "writing/text": r"\b(?:text|writing|descriptions?|translations?|translated|story|lore|dialogue)\b|文章|翻訳",
}

_NONE_CLAIMED_REGEXES = [re.compile(pattern, re.IGNORECASE) for pattern in NONE_CLAIMED_PATTERNS]
_JAPANESE_USED_REGEXES = [re.compile(pattern, re.IGNORECASE) for pattern in JAPANESE_USED_PATTERNS]
_EXTENSIVE_REGEXES = [re.compile(pattern, re.IGNORECASE) for pattern in EXTENSIVE_PATTERNS]
_AI_TERM_REGEX = re.compile(AI_TERM, re.IGNORECASE)
_LIGHT_USE_REGEX = re.compile(LIGHT_USE_PATTERN, re.IGNORECASE)
_EXCEPTION_REGEX = re.compile(EXCEPTION_PATTERN, re.IGNORECASE)
_CATEGORY_REGEXES = {name: re.compile(pattern, re.IGNORECASE) for name, pattern in CATEGORY_PATTERNS.items()}

_BARE_DENIAL_REGEX = re.compile(r"\s*(?:none|n/?a|nothing|nil|no|-|\u2014)\s*\.?\s*", re.IGNORECASE)

_CLAUSE_SPLIT_REGEX = re.compile(
    r"[.!?;\n,\u3001\u3002\uff01\uff1f]+|\s+(?:but|however|although|though|yet)\s+", re.IGNORECASE
)


@dataclass
class AIDisclosure:
    level: str
    text: str = ""                                          # the author's own words
    categories: list[str] = field(default_factory=list)     # what the AI touched (best guess)
    field_present: bool = True

    @property
    def uses_ai(self) -> bool:
        return self.level in LEVELS_WITH_AI_USE


@dataclass
class Banner:
    headline: str
    detail: str
    severity: str


def _tidy(raw_text) -> str:
    if not isinstance(raw_text, str):
        return ""
    return " ".join(raw_text.split())


def _split_into_clauses(text: str) -> list[str]:
    text = re.sub(r"\ba\.\s?i\.", "AI", text, flags=re.IGNORECASE)  # A.I. would get cut at the dots
    return [clause.strip() for clause in _CLAUSE_SPLIT_REGEX.split(text) if clause and clause.strip()]


def _clause_denies_ai_use(clause: str) -> bool:
    return any(regex.search(clause) for regex in _NONE_CLAIMED_REGEXES)


def _clause_reports_ai_use(clause: str) -> bool:
    if _clause_denies_ai_use(clause):
        return False
    if _AI_TERM_REGEX.search(clause):
        return True
    return any(regex.search(clause) for regex in _JAPANESE_USED_REGEXES)


def _find_categories(text: str) -> list[str]:
    return [name for name, regex in _CATEGORY_REGEXES.items() if regex.search(text)]


def _rate_extent(used_text: str, categories: list[str]) -> str:
    if any(regex.search(used_text) for regex in _EXTENSIVE_REGEXES):
        return LEVEL_EXTENSIVE
    sounds_minor = bool(_LIGHT_USE_REGEX.search(used_text))
    if len(categories) >= 3 and not sounds_minor:
        return LEVEL_EXTENSIVE
    return LEVEL_PARTIAL


def classify_disclosure(raw_text, field_present: bool = True) -> AIDisclosure:
    text = _tidy(raw_text)
    if not text:
        return AIDisclosure(LEVEL_NOT_PROVIDED, "", [], field_present)

    if _BARE_DENIAL_REGEX.fullmatch(text):
        return AIDisclosure(LEVEL_NONE_CLAIMED, text, [], field_present)

    clauses = _split_into_clauses(text)
    says_ai_used = any(_clause_reports_ai_use(clause) for clause in clauses)
    says_no_ai = any(_clause_denies_ai_use(clause) for clause in clauses)

    used_text = " ".join(clause for clause in clauses if not _clause_denies_ai_use(clause))
    categories = _find_categories(used_text)

    if says_ai_used:
        return AIDisclosure(_rate_extent(used_text, categories), text, categories, field_present)
    if says_no_ai and _EXCEPTION_REGEX.search(text):
        return AIDisclosure(LEVEL_PARTIAL, text, _find_categories(text), field_present)
    if says_no_ai:
        return AIDisclosure(LEVEL_NONE_CLAIMED, text, [], field_present)
    return AIDisclosure(LEVEL_UNCLEAR, text, [], field_present)


# finally show user omfg
SELF_REPORTED_NOTE = "Self-reported by the author. VRChat does not verify it."


def build_banner(disclosure: AIDisclosure) -> Optional[Banner]:
    quote = f'Author says: "{disclosure.text}"'
    detail = f"{quote}\n{SELF_REPORTED_NOTE}"

    if disclosure.level == LEVEL_EXTENSIVE:
        return Banner("WARNING: This world was made using AI!", detail, SEVERITY_WARNING)
    if disclosure.level == LEVEL_PARTIAL:
        return Banner("AI USED: the author reports partial AI use in this world", detail, SEVERITY_NOTICE)
    if disclosure.level == LEVEL_UNCLEAR:
        return Banner("The author wrote an AI disclosure that couldn't be classified. Read it yourself.",
                      detail, SEVERITY_INFO)
    return None


def describe_disclosure(disclosure: AIDisclosure) -> str:
    if not disclosure.field_present:
        return "Not available: VRChat's response had no aiDisclosure field."
    if disclosure.level == LEVEL_NOT_PROVIDED:
        return "None given. That does NOT mean no AI was used, only that the author didn't say."
    if disclosure.level == LEVEL_NONE_CLAIMED:
        return "The author says no AI was used (unverified)."
    if disclosure.level == LEVEL_UNCLEAR:
        return "Text present, but I couldn't tell what it says. Read it yourself."

    touched = f" ({', '.join(disclosure.categories)})" if disclosure.categories else ""
    if disclosure.level == LEVEL_EXTENSIVE:
        return f"The author reports AI was used for most or all of the world{touched}."
    return f"The author reports partial AI use{touched}."
