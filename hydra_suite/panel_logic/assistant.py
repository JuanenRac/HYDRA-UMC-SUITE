# =============================================================================
# HYDRA-UMC SUITE - panel_logic/assistant.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
#
# The assistant ("Hydri"), without any window toolkit: the port of the assistant of HYDRA-UMC STUDIO. A small mascot says what the screen shown is for,
# walks through a task step by step and answers a question typed in words, in any of the eight languages, with no server model, no microphone and no
# download: the question is normalised (capitals, accents and punctuation gone), matched against the words of every task (assistant_topics.py) and,
# when none fits, against the Help chapters of every screen. "What is missing?" and "what is wrong?" are answered from the same data as the
# installation screen. It gives no orders: it never moves or changes a machine, its only actions are opening a screen and opening the Help, and
# STOP stays where it always is. Its choices are kept in the configuration file of this program, never sent to a server.
# =============================================================================
from __future__ import annotations

import math
import re
import unicodedata
from collections.abc import Callable, Sequence

from hydra_suite import nav_items
from hydra_suite.i18n import _
from hydra_suite.panel_logic import help_chapters, nav_menu, next_steps, read_aloud, setup_screens
from hydra_suite.panel_logic.assistant_topics import TOPICS

#: The order of the eight texts of every topic.
ORDER = ("en", "es", "de", "fr", "it", "ja", "zh", "pt")
#: The code of each language file of the interface.
CODES = {"english": "en", "spanish": "es", "german": "de", "french": "fr", "italian": "it", "japanese": "ja", "chinese": "zh", "portuguese": "pt"}

SIZES = ("small", "normal", "large")
SCALE = {"small": 0.8, "normal": 1.0, "large": 1.35}
RATES = read_aloud.SPEEDS
DEFAULTS: dict[str, object] = {
    "assistant": True, "assistant_speak": False, "assistant_pinned": False, "assistant_x": None, "assistant_y": None,
    "assistant_size": "normal", "assistant_auto_open": False, "assistant_rate": "normal", "assistant_motion": True,
}
MAX_QUESTION = 200
BUBBLE_TEXT = 330
#: The room kept around the work area for the bubble, and between it and the mascot, in pixels.
EDGE = 8
GAP = 10


def prefs_from_config(config: object) -> dict:
    """The choices kept in the configuration file; a missing or unknown value means the default."""
    config = config if isinstance(config, dict) else {}
    out = dict(DEFAULTS)
    for key in ("assistant", "assistant_speak", "assistant_pinned", "assistant_auto_open", "assistant_motion"):
        if isinstance(config.get(key), bool):
            out[key] = config[key]
    if config.get("assistant_size") in SIZES:
        out["assistant_size"] = config["assistant_size"]
    if config.get("assistant_rate") in RATES:
        out["assistant_rate"] = config["assistant_rate"]
    x, y = config.get("assistant_x"), config.get("assistant_y")
    if all(type(v) in (int, float) and math.isfinite(v) and 0 <= v <= 1 for v in (x, y)):
        out["assistant_x"], out["assistant_y"] = float(x), float(y)  # type: ignore[arg-type]
    return out


# -- The words of a question ------------------------------------------------------------------------------------------------------

_CJK = re.compile("[\u2e80-\u2fdf\u3000-\u30ff\u3100-\u312f\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")
_HIRAGANA_ONLY = re.compile("^[\u3040-\u309f]+$")


def has_cjk(text: str) -> bool:
    return _CJK.search(text) is not None


def normalize(text: str) -> str:
    """Lower case, no accents, no punctuation, single spaces. Kana and ideographs are kept as they are."""
    plain = unicodedata.normalize("NFD", text)
    plain = "".join(c for c in plain if not "\u0300" <= c <= "\u036f")
    plain = unicodedata.normalize("NFC", plain).lower().replace("œ", "oe").replace("æ", "ae").replace("ß", "ss")
    return " ".join("".join(c if unicodedata.category(c)[0] in "LNM" else " " for c in plain).split())


STOP_WORDS = frozenset(
    "the and for how can does what where when with this that from into you your are was will have has "
    "como que donde cuando con para por una uno los las del mis tus hay esta este puedo quiero "
    "wie was wo wann und der die das ein eine ich kann mit für von ist "
    "comment quoi pour avec une des les est sont puis peux dans sur "
    "come cosa dove quando con per uno gli sono posso "
    "como onde quando com para uma dos das pode posso quero".split()
)


def _content_words(question: str) -> list[str]:
    out: list[str] = []
    for word in normalize(question).split(" "):
        if not word:
            continue
        if has_cjk(word):
            pairs = (word[i:i + 2] for i in range(len(word) - 1))
            out += [p for p in pairs if not _HIRAGANA_ONLY.match(p) and has_cjk(p)]
        elif len(word) >= 4 and word not in STOP_WORDS:
            out.append(word)
    return out


def _same_word(a: str, b: str) -> bool:
    """Equal, or differing only by the end of the longer one (conecta, conectar; but not sensor and sensibilidad)."""
    if a == b:
        return True
    shortest = min(len(a), len(b))
    if shortest < 4 or abs(len(a) - len(b)) > 3:
        return False
    common = 0
    while common < shortest and a[common] == b[common]:
        common += 1
    return common >= shortest - 1 and common >= 3


def _coverage(query: str, term: str) -> list[str] | None:
    """The keys of the words (or characters) of the question a term covers; None when it is not there."""
    if has_cjk(term):
        at = query.find(term)
        return None if at < 0 else [f"c{at + k}" for k in range(len(term))]
    wanted, words = term.split(" "), query.split(" ")
    for i in range(len(words) - len(wanted) + 1):
        if all(_same_word(words[i + k], word) for k, word in enumerate(wanted)):
            return [f"w{i + k}" for k in range(len(wanted))]
    return None


_prepared: list[tuple[dict, list[tuple[str, float]], list[str]]] = []


def _prepare() -> list[tuple[dict, list[tuple[str, float]], list[str]]]:
    if not _prepared:
        for topic in TOPICS:
            terms: dict[str, float] = {}
            for listed in topic["kw"]:
                for term in map(normalize, listed.split("|")):
                    if len(term) >= 2:
                        terms[term] = min(max(len(term), 4), 12)
            for question in topic["q"]:
                for word in _content_words(question):
                    terms.setdefault(word, max(2, min(len(word), 12) / 2))
            _prepared.append((topic, list(terms.items()), [normalize(q) for q in topic["q"]]))
    return _prepared


def rank_topics(question: str) -> list[tuple[dict, float]]:
    """The tasks that fit the question, best first. A longer matching phrase counts for more than a short word."""
    query = normalize(question)
    if not query:
        return []
    scored: list[tuple[dict, float]] = []
    for topic, terms, questions in _prepare():
        score: float = 100 if query in questions else 0
        found = [(weight, keys) for term, weight in terms if (keys := _coverage(query, term)) is not None]
        used: set[str] = set()
        # each word of the question counts once, for the best term that covers it: the same idea said in four languages is not four hits
        for weight, keys in sorted(found, key=lambda hit: -hit[0]):
            if used.isdisjoint(keys):
                used.update(keys)
                score += weight
        if score > 0:
            scored.append((topic, score))
    return sorted(scored, key=lambda item: -item[1])


def _tokens(question: str) -> list[str]:
    out: list[str] = []
    for word in normalize(question).split(" "):
        if not word:
            continue
        if has_cjk(word):
            out += [word[i:i + 2] for i in range(len(word) - 1)]
        elif len(word) >= 3 and word not in STOP_WORDS:
            out.append(word)
    return list(dict.fromkeys(out))


def search_help(question: str, sections: Sequence[str], paragraphs_of: Callable[[str], list[str]]) -> tuple[str, str] | None:
    """(screen, paragraph) of the Help that fits the question best; None when none does."""
    wanted = _tokens(question)
    if not wanted:
        return None
    paragraphs = [(view, text.strip(), " " + normalize(text)) for view in sections for text in paragraphs_of(view) if len(text.strip()) > 20]
    if not paragraphs:
        return None

    def has(normal: str, word: str) -> bool:
        return word in normal if has_cjk(word) else f" {word}" in normal

    weight = {}
    for word in wanted:
        containing = sum(1 for _view, _text, normal in paragraphs if has(normal, word))
        weight[word] = math.log(1 + len(paragraphs) / containing) if containing else 0.0
    best: tuple[str, str, float] | None = None
    for view, text, normal in paragraphs:
        matched = [word for word in wanted if has(normal, word)]
        score = sum(weight[word] for word in matched)
        if len(matched) >= min(2, len(wanted)) and (best is None or score > best[2]):
            best = (view, text, score)
    return (best[0], best[1]) if best is not None and best[2] >= 2.2 else None


_HELLO = [normalize(w) for w in ("hello", "hi", "hey", "hola", "buenas", "buenos dias", "hallo", "guten tag", "bonjour", "salut", "ciao", "buongiorno", "こんにちは", "你好", "您好", "ola", "oi", "bom dia")]
_THANKS = [normalize(w) for w in ("thanks", "thank you", "gracias", "danke", "merci", "grazie", "ありがとう", "谢谢", "謝謝", "obrigado", "obrigada")]


def _starts_with(query: str, words: list[str]) -> bool:
    return any(word in query if has_cjk(word) else query == word or query.startswith(word + " ") for word in words)


def answer(question: str, sections: Sequence[str], paragraphs_of: Callable[[str], list[str]]) -> dict:
    """What a question is about: {"kind": "topic"|"help"|"hello"|"thanks"|"none", ...}."""
    query = normalize(question)
    if not query:
        return {"kind": "none"}
    ranked = rank_topics(question)
    if ranked and ranked[0][1] >= 4:
        first, score = ranked[0]
        return {"kind": "topic", "topic": first["id"], "others": [t["id"] for t, s in ranked[1:3] if s >= score * 0.7]}
    hit = search_help(question, sections, paragraphs_of)
    if hit is not None:
        return {"kind": "help", "screen": hit[0], "text": hit[1]}
    if _starts_with(query, _THANKS):
        return {"kind": "thanks"}
    if _starts_with(query, _HELLO):
        return {"kind": "hello"}
    return {"kind": "none"}


def suggestions(index: int, count: int, seed: int = 0) -> list[dict]:
    """Some topics to offer as examples: spread over the tasks and different each time `seed` changes."""
    picks = [TOPICS[(seed * count + i * 7) % len(TOPICS)] for i in range(count)]
    return [{"id": t["id"], "label": t["q"][index]} for t in {t["id"]: t for t in picks}.values()]


# -- "What is missing?" and "what is wrong?" ----------------------------------------------------------------------------------------

_PHRASES: dict[str, tuple[str, ...]] = {
    "wrong": (
        "what is wrong", "what s wrong", "what went wrong", "is something wrong", "any problems", "what needs attention", "what is failing",
        "que va mal", "que falla", "hay algun problema", "algo va mal", "que necesita atencion",
        "was ist falsch", "was lauft schief", "gibt es probleme", "was stimmt nicht", "was braucht aufmerksamkeit",
        "ce qui ne va pas", "qu est ce qui ne va pas", "y a t il un probleme", "quel est le probleme",
        "cosa non va", "che cosa non va", "c e un problema", "cosa richiede attenzione",
        "o que esta mal", "o que esta errado", "ha algum problema", "o que falha", "o que precisa de atencao",
        "おかしい", "うまくいかない", "問題はありますか", "注意が必要",
        "出了什么问题", "哪里不对", "有什么问题", "需要注意",
    ),
    "missing": (
        "what is missing", "what s missing", "what am i missing", "what is left", "what is still to do", "what do i still need", "next steps",
        "que me falta", "que falta", "que queda por hacer", "siguientes pasos", "proximos pasos",
        "was fehlt", "was ist noch zu tun", "nachste schritte", "was muss ich noch tun",
        "ce qui manque", "qu est ce qui manque", "que me reste t il a faire", "prochaines etapes", "reste a faire",
        "cosa manca", "che cosa manca", "cosa devo ancora fare", "prossimi passi",
        "o que falta", "o que me falta", "o que ha por fazer", "proximos passos",
        "足りない", "残りのこと", "次のステップ", "まだやること",
        "还缺什么", "缺什么", "还差什么", "下一步", "还要做什么",
    ),
}
#: The screen where each step or warning is looked after.
STEP_SCREENS = {
    "server": "servers", "controller": "overview", "robot": "overview", "second_factor": "setup_security", "camera": "cameras", "phone": "setup_remote",
    "backup": "admin_server", "server_down": "servers", "robots_offline": "overview",
}


def status_intent(question: str) -> str | None:
    """Whether the question asks what is wrong (it wins, a problem is more urgent) or what is missing; None when it asks neither."""
    query = f" {normalize(question)} "
    if not query.strip():
        return None
    for kind in ("wrong", "missing"):
        if any(p in query if has_cjk(p) else f" {p} " in query for p in _PHRASES[kind]):
            return kind
    return None


def status_answer(kind: str, data: dict | None) -> tuple[str, str]:
    """(text, screen to go to or "") of a status question. `data` is None while the server is being read; otherwise {"error"} or
    {"info", "second_factor", "extra"} as the installation screen takes them. What is not reported is unknown, never done or pending."""
    if data is None:
        return _("ASSIST_STATUS_LOADING"), ""
    if data.get("error"):
        return str(data["error"]), "servers"
    info, extra = data.get("info"), data.get("extra") or {}
    if kind == "wrong":
        items = next_steps.evaluate_attention(info, extra.get("robots_offline") if info is not None else None)
        lines = [_("SETUP_NEXT_ATT_" + item["id"].upper(), count=item["count"] or 0) for item in items]
        unknown = 0
    else:
        steps = next_steps.extend_steps(setup_screens.install_steps(info, data.get("second_factor")), extra.get("cameras"), bool(extra.get("copy_saved")))
        hidden = next_steps.parse_hidden(extra.get("hidden"))
        steps = [s for s in steps if not next_steps.is_hidden(hidden, s["id"], int(extra.get("now") or 0))]
        items = [s for s in steps if s["state"] == "todo"]
        lines = [_("SETUP_INSTALLATION_STEP_" + s["id"].upper()) for s in items]
        unknown = sum(1 for s in steps if s["state"] == "unknown")
    tail = [_("ASSIST_STATUS_UNKNOWN", count=unknown)] if unknown else []
    if not lines:
        head = _("ASSIST_STATUS_ALL_FINE" if kind == "wrong" else "ASSIST_STATUS_NONE_MISSING")
        return "\n".join([head, *tail]), ""
    lead = _("ASSIST_STATUS_WRONG_LEAD" if kind == "wrong" else "ASSIST_STATUS_MISSING_LEAD", count=len(lines))
    return "\n".join([lead, *(f"• {line}" for line in lines), *tail]), STEP_SCREENS[items[0]["id"]]


# -- Where the bubble opens ---------------------------------------------------------------------------------------------------------

SIDES = ("right", "left", "below", "above", "below-right", "below-left", "above-right", "above-left")


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def place_bubble(mascot: tuple[float, float, float, float], bubble: tuple[float, float], area: tuple[float, float]) -> tuple[str, float, float]:
    """(side, x, y) of the bubble inside a work area: right, left, below, above or a diagonal of the mascot, the first that fits whole;
    else the one that sticks out least, pushed back inside."""
    ml, mt, mw, mh = mascot
    bw, bh = bubble
    left, top = EDGE, EDGE
    width, height = max(0.0, area[0] - 2 * EDGE), max(0.0, area[1] - 2 * EDGE)
    right, under = ml + mw + GAP, mt + mh + GAP
    before, above = ml - bw - GAP, mt - bh - GAP
    wanted = {
        "right": (right, mt), "left": (before, mt), "below": (ml, under), "above": (ml, above),
        "below-right": (right, under), "below-left": (before, under), "above-right": (right, above), "above-left": (before, above),
    }
    best: tuple[str, float, float, float] | None = None
    for side in SIDES:
        x, y = wanted[side]
        if side in ("right", "left"):
            y = _clamp(y, top, top + height - bh)
        elif side in ("below", "above"):
            x = _clamp(x, left, left + width - bw)
        out = max(0.0, left - x) + max(0.0, x + bw - (left + width)) + max(0.0, top - y) + max(0.0, y + bh - (top + height))
        if best is None or out < best[3]:
            best = (side, x, y, out)
        if out == 0:
            break
    assert best is not None
    return best[0], _clamp(best[1], left, left + width - bw), _clamp(best[2], top, top + height - bh)


# -- Texts that name screens and controls -------------------------------------------------------------------------------------------

_PLACE = re.compile(r"\{(nav|t):([A-Za-z0-9_]+)\}")


def screen_path(key: str, classic: bool) -> str:
    """"Group > Screen" as the menu in use shows it."""
    label = _(nav_items.PANEL_LABELS[key])
    where = nav_menu.path_to(key, classic, _)
    return f"{where} > {label}" if where else label


def resolve(text: str, classic: bool) -> str:
    """A text of a topic with its screens ({nav:key}) and controls ({t:KEY}) named as the window names them."""
    return _PLACE.sub(lambda m: screen_path(m[2], classic) if m[1] == "nav" else _(m[2]).replace("&", ""), text)


def paragraphs_of(screen: str) -> list[str]:
    return [help_chapters.level_text(screen, level) for level in ("basic", "medium", "advanced")]


def _topic(topic_id: str) -> dict | None:
    return next((t for t in TOPICS if t["id"] == topic_id), None)


# -- What it says ----------------------------------------------------------------------------------------------------------------------

class Assistant:
    """What the mascot and its bubble show now. Nothing here touches a window or a machine: `act` returns what the window has to do, one of
    ("save", updates), ("goto", screen), ("help", screen) or ("status",), as a list."""

    def __init__(self, prefs: dict, screen: str, paragraphs: Callable[[str], list[str]] = paragraphs_of) -> None:
        self.prefs = dict(prefs)
        self.screen = ""
        self.seed = 0
        self.away: set[str] = set()
        self.status: dict | None = None
        self._paragraphs = paragraphs
        self._reset()
        self.set_screen(screen)

    def _reset(self) -> None:
        self.open = False
        self.tip = 0
        self.reply: dict | None = None
        self.guide: tuple[str, int] | None = None

    def set_screen(self, screen: str) -> bool:
        """The screen shown changed: what was being said about the earlier one is dropped."""
        if screen == self.screen:
            return False
        self.screen = screen
        self._reset()
        self.open = bool(self.prefs["assistant_auto_open"])
        return True

    def _save(self, **updates: object) -> list[tuple]:
        self.prefs.update(updates)
        return [("save", updates)]

    def _index(self, language: str) -> int:
        return ORDER.index(CODES.get(language, "en"))

    def ask(self, text: str, language: str) -> list[tuple]:
        asked = " ".join(str(text).split())[:MAX_QUESTION]
        if not asked:
            return []
        self.seed += 1
        self.guide = None
        self.open = True
        kind = status_intent(asked)
        if kind is not None:
            self.status = None
            self.reply = {"asked": asked, "kind": "status", "status": kind}
            return [("status",)]
        screens = [s for s in help_chapters.chapter_ids() if s in nav_items.ALL_DOCK_KEYS]
        self.reply = {"asked": asked, **answer(asked, screens, self._paragraphs)}
        return []

    def act(self, action: str, language: str) -> list[tuple]:
        name, _sep, argument = action.partition(":")
        if name == "toggle":
            if self.screen in self.away:
                self.away.discard(self.screen)
            else:
                self.open = not self.open
        elif name == "more":
            self.tip += 1
        elif name == "show":
            topic = self._current_topic()
            if topic is not None:
                self.guide = (topic["id"], 0)
        elif name in ("prev", "next") and self.guide is not None:
            topic_id, step = self.guide
            self.guide = (topic_id, max(0, step + (1 if name == "next" else -1)))
        elif name == "done":
            self.guide = None
        elif name == "goto":
            target = self._goto_target()
            return [("goto", target)] if target else []
        elif name == "help":
            screen = self.reply["screen"] if self.reply and self.reply["kind"] == "help" else self.screen
            return [("help", screen)]
        elif name == "hide":
            self.away.add(self.screen)
            self.open = False
        elif name == "back":
            self.reply = None
        elif name == "topic" and (topic := _topic(argument)) is not None:
            self.guide = None
            self.reply = {"asked": topic["q"][self._index(language)], "kind": "topic", "topic": argument, "others": []}
        elif name == "speak":
            return self._save(assistant_speak=not self.prefs["assistant_speak"])
        elif name == "rate":
            return self._save(assistant_rate=RATES[(RATES.index(self.prefs["assistant_rate"]) + 1) % len(RATES)])
        elif name == "home":
            return self._save(assistant_x=None, assistant_y=None, assistant_pinned=False)
        return []

    def pin(self, x: float, y: float) -> list[tuple]:
        """Pins where it is now (x, y: the fractions of the window), or lets it go."""
        if self.prefs["assistant_pinned"]:
            return self._save(assistant_pinned=False)
        return self._save(assistant_pinned=True, assistant_x=_clamp(x, 0, 1), assistant_y=_clamp(y, 0, 1))

    def move(self, x: float, y: float) -> list[tuple]:
        if self.prefs["assistant_pinned"] or not (math.isfinite(x) and math.isfinite(y)):
            return []
        return self._save(assistant_x=_clamp(x, 0, 1), assistant_y=_clamp(y, 0, 1))

    def _current_topic(self) -> dict | None:
        """The task "Show me" walks through: the one just answered, or the first one done on the screen shown."""
        if self.reply is not None:
            return _topic(self.reply["topic"]) if self.reply["kind"] == "topic" else None
        return next((t for t in TOPICS if t["view"] == self.screen), None)

    def _goto_target(self) -> str:
        if self.reply is not None and self.guide is None:
            if self.reply["kind"] == "status":
                return status_answer(self.reply["status"], self.status)[1]
            if self.reply["kind"] == "help":
                return self.reply["screen"] if self.reply["screen"] != self.screen else ""
        topic_id = self.guide[0] if self.guide is not None else (self.reply or {}).get("topic", "")
        topic = _topic(topic_id)
        return topic["view"] if topic is not None and topic["view"] != self.screen else ""

    def view(self, language: str, classic: bool, voice: bool) -> dict:
        """Everything the window draws."""
        index = self._index(language)
        prefs = self.prefs
        hidden = self.screen in self.away
        shown = self.open and not hidden
        call = _("ASSIST_QUIET" if shown else "ASSIST_CALL")
        result: dict = {
            "visible": bool(prefs["assistant"]), "away": hidden, "open": shown, "name": _("ASSIST_NAME"),
            "scale": SCALE[prefs["assistant_size"]], "motion": bool(prefs["assistant_motion"]), "pinned": bool(prefs["assistant_pinned"]),
            "placed": prefs["assistant_x"] is not None, "x": prefs["assistant_x"] or 0.0, "y": prefs["assistant_y"] or 0.0,
            "tip": _("ASSIST_CALL") if hidden else call if prefs["assistant_pinned"] else f"{call} · {_('ASSIST_DRAG_HINT')}",
            "title": "", "meta": "", "body": "", "actions": [], "chips": [], "chipsTitle": "", "corner": [],
            "placeholder": _("ASSIST_ASK_PH"), "inputTip": _("ASSIST_TIP_INPUT"), "send": _("COMMON_SEND"), "sendTip": _("ASSIST_TIP_SEND"),
        }
        if not shown:
            return result

        def button(action: str, label: str, tip: str, primary: bool = False, enabled: bool = True) -> dict:
            return {"id": action, "label": label, "tip": _(tip), "primary": primary, "enabled": enabled}

        def chips(items: list[dict]) -> list[dict]:
            return [{"id": "topic:" + item["id"], "label": item["label"], "tip": _("ASSIST_TIP_EXAMPLE")} for item in items]

        actions = result["actions"]
        guide = _topic(self.guide[0]) if self.guide is not None else None
        if guide is not None and self.guide is not None:
            steps = resolve(guide["a"][index], classic).split("\n")
            step = min(self.guide[1], len(steps) - 1)
            self.guide = (guide["id"], step)
            result.update(title=guide["q"][index], meta=_("ASSIST_STEP_OF", step=step + 1, total=len(steps)), body=steps[step])
            actions.append(button("prev", _("COMMON_PREVIOUS"), "ASSIST_TIP_PREV", enabled=step > 0))
            if step < len(steps) - 1:
                actions.append(button("next", _("COMMON_NEXT"), "ASSIST_TIP_NEXT", primary=True))
            else:
                actions.append(button("done", _("COMMON_DONE"), "ASSIST_TIP_DONE", primary=True))
            if self._goto_target():
                actions.append(button("goto", _("ASSIST_GOTO"), "ASSIST_TIP_GOTO"))
        elif self.reply is not None:
            kind = self.reply["kind"]
            result["meta"] = f"{_('ASSIST_YOU')}: {self.reply['asked']}"
            topic = _topic(self.reply.get("topic", ""))
            if kind == "topic" and topic is not None:
                result.update(title=topic["q"][index], body=resolve(topic["a"][index], classic))
                others = [t for t in (_topic(i) for i in self.reply["others"]) if t is not None]
                if others:
                    result["chipsTitle"] = _("ASSIST_SEE_ALSO")
                    result["chips"] = chips([{"id": t["id"], "label": t["q"][index]} for t in others])
            elif kind == "help":
                result.update(title=help_chapters.title(self.reply["screen"]), body=self.reply["text"])
            elif kind == "status":
                result["body"] = status_answer(self.reply["status"], self.status)[0]
            else:
                result["body"] = _({"hello": "ASSIST_HI", "thanks": "ASSIST_THANKS"}.get(kind, "ASSIST_NONE"))
                result["chips"] = chips(suggestions(index, 3, self.seed))
            if self._goto_target():
                actions.append(button("goto", _("ASSIST_GOTO"), "ASSIST_TIP_GOTO", primary=kind == "status"))
            if topic is not None:
                actions.append(button("show", _("ASSIST_SHOW"), "ASSIST_TIP_SHOW", primary=True))
            actions.append(button("help", _("ASSIST_HELP"), "ASSIST_TIP_HELP"))
            actions.append(button("back", _("ASSIST_BACK"), "ASSIST_TIP_BACK"))
        else:
            known = self.screen in help_chapters.chapter_ids()
            paragraphs = self._paragraphs(self.screen) if known else []
            text = paragraphs[self.tip % len(paragraphs)] if paragraphs else _("ASSIST_HELLO")
            result["title"] = help_chapters.title(self.screen) if known else _("ASSIST_NAME")
            result["body"] = text[:BUBBLE_TEXT - 3] + "…" if len(text) > BUBBLE_TEXT else text
            if self._current_topic() is not None:
                actions.append(button("show", _("ASSIST_SHOW"), "ASSIST_TIP_SHOW", primary=True))
            if len(paragraphs) > 1:
                actions.append(button("more", f"{_('ASSIST_MORE')} ({self.tip % len(paragraphs) + 1}/{len(paragraphs)})", "ASSIST_TIP_MORE"))
            actions.append(button("help", _("ASSIST_HELP"), "ASSIST_TIP_HELP"))
            actions.append(button("hide", _("ASSIST_HIDE"), "ASSIST_TIP_HIDE"))
            result["chipsTitle"] = _("ASSIST_TRY")
            result["chips"] = chips(suggestions(index, 3, self.seed))
        corner = result["corner"]
        if voice:
            speak = bool(prefs["assistant_speak"])
            corner.append({"id": "speak", "label": "🔊" if speak else "🔇", "tip": _("ASSIST_SPEAK_ON" if speak else "ASSIST_SPEAK_OFF"), "on": speak})
            if speak:
                rate = str(prefs["assistant_rate"])
                corner.append({"id": "rate", "label": {"slow": "🐢", "fast": "🐇"}.get(rate, "▶"), "tip": f"{_('ASSIST_RATE')}: {_('PREFS_SPEED_' + rate.upper())}", "on": False})
        pinned = bool(prefs["assistant_pinned"])
        corner.append({"id": "pin", "label": "📌", "tip": _("ASSIST_UNPIN" if pinned else "ASSIST_PIN"), "on": pinned})
        if result["placed"] or pinned:
            corner.append({"id": "home", "label": "↩", "tip": _("ASSIST_HOME"), "on": False})
        return result

    def speech_text(self, view: dict) -> str:
        """What is read aloud: only when the person asked for it and the bubble is open."""
        if not (view["visible"] and view["open"] and self.prefs["assistant_speak"]):
            return ""
        return view["body"] if self.guide is not None or self.reply is not None else f"{view['title']}. {view['body']}"
