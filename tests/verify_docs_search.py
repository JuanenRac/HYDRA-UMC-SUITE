# =============================================================================
# HYDRA-UMC SUITE - tests/verify_docs_search.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
#
# Verifies, without any window, the search of the documentation of the installation in the Help: what a question may be, how the answer of the server is read
# (what is not in the shape of the contract is dropped, an answer that cannot be read is a refusal), what each status of the server means, what the Help
# shows for each outcome, the button that asks, the request the connection sends (a read, with the question and the number of sections) and that every
# sentence exists in the eight languages with the same placeholders.
# =============================================================================
import asyncio
import re
import sys
from pathlib import Path

sys.path.insert(0, ".")

from hydra_suite.i18n import _
from hydra_suite.net.client import HydraConnection
from hydra_suite.panel_logic import docs_search as ds
from hydra_suite.panel_logic import help_levels as hl
from hydra_suite.panel_logic import setup_screens

failures = 0


def check(label, actual, expected):
    global failures
    if actual != expected:
        print(f"FAIL {label}: expected {expected!r}, got {actual!r}")
        failures += 1
    else:
        print(f"ok   {label}")


def passage(**changes):
    item = {"citation": "docs/A.md#one", "source": "docs/A.md", "heading": "One", "text": "Text of one.", "score": 0.5, "coverage": 1.0, "answer": "The sentence."}
    item.update(changes)
    return item


def answer(**changes):
    body = {"question": "q", "answerable": True, "reason": "", "results": [passage()], "corpus": {"release": "1.2.3", "signed": True}}
    body.update(changes)
    return body


# the question
check("an empty or blank question cannot be sent", [ds.question_problem(x) for x in ("", "   ", None, 7)], ["empty"] * 4)
check("a question of up to 500 characters can", [ds.question_problem("a"), ds.question_problem("a" * 500)], [None, None])
check("a longer one cannot", ds.question_problem("a" * 501), "long")
check("spaces around do not count", ds.question_problem(" " + "a" * 500 + " "), None)

# the answer
read = ds.parse_answer(answer())
check("an answer is read with its sections and its corpus", (read["answerable"], len(read["results"]), read["results"][0]["answer"], read["corpus"]), (True, 1, "The sentence.", {"signed": True, "release": "1.2.3"}))
check("a section without a sentence has no answer key", "answer" in ds.parse_answer(answer(results=[passage(answer="")]))["results"][0], False)
check("answerable without sections is not answerable", (ds.parse_answer(answer(results=[]))["answerable"], ds.parse_answer(answer(results=[]))["results"]), (False, []))
check("not answerable keeps the reason and drops the sections", (ds.parse_answer(answer(answerable=False, reason="no match"))["reason"], ds.parse_answer(answer(answerable=False))["results"]), ("no match", []))
check("an answer without corpus has none", ds.parse_answer(answer(corpus=None))["corpus"], None)
check("an unsigned corpus has no release", ds.parse_answer(answer(corpus={"signed": False, "release": 3}))["corpus"], {"signed": False, "release": None})
for label, body in (
    ("not an object", [1]), ("no answerable", {"results": []}), ("answerable that is not a boolean", answer(answerable="yes")), ("results that are not a list", answer(results={})),
    ("a section that is not an object", answer(results=["x"])), ("a section without a citation", answer(results=[passage(citation=3)])), ("a section without a score", answer(results=[passage(score="1")])),
    ("a section with a score that is not finite", answer(results=[passage(score=float("nan"))])), ("a section with a boolean as coverage", answer(results=[passage(coverage=True)])),
):
    check(f"{label} is not an answer", ds.parse_answer(body), None)

# what each status means
check("200 with an answer", ds.outcome_of((200, answer()))["kind"], "answer")
check("200 with something else is a refusal", ds.outcome_of((200, {"x": 1})), {"kind": "refused"})
check("404 and 503 mean the server has no documentation service", [ds.outcome_of((s, {}))["kind"] for s in (404, 503)], ["off", "off"])
check("400 means the question was refused", ds.outcome_of((400, {}))["kind"], "bad")
check("401 and 403 mean the session may not", [ds.outcome_of((s, {}))["kind"] for s in (401, 403)], ["forbidden", "forbidden"])
check("any other status is a refusal", [ds.outcome_of((s, {}))["kind"] for s in (500, 502, 429, 204)], ["refused"] * 4)
check("no connection means wait", [ds.outcome_of(x)["kind"] for x in (None, "x", (1,))], ["wait"] * 3)

# what the Help shows
check("before a question nothing is shown", ds.checks(None), [])
shown = ds.checks(ds.outcome_of((200, answer(results=[passage(), passage(heading="", text="t" * 700, answer="", citation="docs/B.md#two", source="docs/B.md")]))))
check("a summary then one check for each section", [c["id"] for c in shown], ["docs:summary", "docs:1", "docs:2"])
check("the summary counts the sections and says the corpus is signed", (shown[0]["label"], shown[0]["hint"]), (_("HELP_DOCS_SECTIONS", count=2), _("HELP_DOCS_CORPUS_SIGNED", release="1.2.3")))
check("a section says its sentence, its text and where it comes from", shown[1]["hint"].split("\n"), ["The sentence.", "Text of one.", _("HELP_DOCS_FROM", source="docs/A.md") + " docs/A.md#one"])
check("a section without heading is named by its document and a long text is cut", (shown[2]["label"], shown[2]["hint"].split("\n")[0].endswith("..."), len(shown[2]["hint"].split("\n")[0])), ("docs/B.md", True, ds.EXCERPT + 3))
check("an unsigned corpus says so", ds.checks(ds.outcome_of((200, answer(corpus={"signed": False}))))[0]["hint"], _("HELP_DOCS_CORPUS_UNSIGNED"))
check("no corpus says nothing of it", ds.checks(ds.outcome_of((200, answer(corpus=None))))[0]["hint"], "")
nothing = ds.checks(ds.outcome_of((200, answer(answerable=False, reason="no match"))))
check("nothing found says so with the reason", (nothing[0]["id"], nothing[0]["hint"]), ("docs:nothing", _("HELP_DOCS_NOTHING") + "\n" + _("HELP_DOCS_REASON", reason="no match")))
check("nothing found without a reason says only that", ds.checks(ds.outcome_of((200, answer(answerable=False))))[0]["hint"], _("HELP_DOCS_NOTHING"))
for kind in ds.FAILURES:
    text = ds.checks({"kind": kind})[0]
    check(f"the failure {kind} has its own sentence", (text["state"], text["hint"] != "" and not text["hint"].startswith("HELP_DOCS_")), ("warn", True))
check("the sentence of a refused question says the limit", str(ds.MAX_QUESTION) in ds.failure_text("bad"), True)
check("an unknown failure is read as a refusal", ds.failure_text("zzz"), ds.failure_text("refused"))

# the button and the Help
check("the button is on for a question and off for none or while one is awaited", [ds.buttons(q, b)[0]["enabled"] for q, b in (("how", False), ("", False), ("how", True))], [True, False, False])
check("the button says it is searching while it waits", (ds.buttons("a", False)[0]["label"], ds.buttons("a", True)[0]["label"]), (_("HELP_DOCS_ASK"), _("HELP_DOCS_ASKING")))
base = setup_screens.empty_view("HELP_TITLE", "HELP_INTRO")
check("without the search the Help has no such button", hl.view("all", "", base)["buttons"], [])
withdocs = hl.view("all", "can bus", base, False, "", "all", False, False, {"busy": False, "outcome": None})
check("with the search the Help offers the button, on for the words typed", [(b["id"], b["enabled"]) for b in withdocs["buttons"]], [("docs_ask", True)])
check("an empty box turns it off", hl.view("all", "  ", base, False, "", "all", False, False, {"busy": False, "outcome": None})["buttons"][0]["enabled"], False)
check("the answer comes above the chapters", [c["id"] for c in hl.view("all", "", base, False, "", "all", False, False, {"busy": False, "outcome": ds.outcome_of((200, answer()))})["checks"]][:2], ["docs:summary", "docs:1"])
check("the reading buttons come after the one that asks", [b["id"] for b in hl.view("all", "x", base, False, "", "all", True, False, {"busy": False, "outcome": None})["buttons"]], ["docs_ask", "speak", "stop_speaking"])
check("the Help text without the search is what it was", hl.view("basic", "", base)["checks"], hl.view("basic", "", base, False, "", "all", False, False, None)["checks"])


# the request of the connection
class Stub:
    def __init__(self):
        self.calls = []

    async def _request_json(self, method, path, **kwargs):
        self.calls.append((method, path, kwargs))
        return 200, {}


stub = Stub()
result = asyncio.run(HydraConnection.fetch_docs_search(stub, "how do I wire the CAN bus?", 3))
check("the connection reads /api/docs/search with the question and the number of sections", stub.calls, [("GET", "/api/docs/search", {"auth": True, "params": {"q": "how do I wire the CAN bus?", "top_k": "3"}})])
check("the connection gives back what the request gave", result, (200, {}))
stub = Stub()
asyncio.run(HydraConnection.fetch_docs_search(stub, "q"))
check("five sections are asked for by default", stub.calls[0][2]["params"]["top_k"], str(ds.TOP_K))

# the eight languages
KEYS = ["HELP_DOCS_TITLE", "HELP_DOCS_ASK", "HELP_DOCS_ASKING", "HELP_DOCS_NOTHING", "HELP_DOCS_REASON", "HELP_DOCS_SECTIONS", "HELP_DOCS_FROM", "HELP_DOCS_CORPUS_SIGNED", "HELP_DOCS_CORPUS_UNSIGNED"]
KEYS += [f"HELP_DOCS_ERROR_{kind.upper()}" for kind in ds.FAILURES]


def read_file(path):
    values = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.startswith("#"):
            key, _sep, value = line.partition("=")
            values[key] = value
    return values


holes = lambda text: sorted(re.findall(r"\{\w+\}", text))
english = read_file(Path("language/english.lng"))
for path in sorted(Path("language").glob("*.lng")):
    values = read_file(path)
    check(f"{path.name} has every sentence of the search", [k for k in KEYS if not values.get(k, "").strip()], [])
    check(f"{path.name} keeps the placeholders of English", [k for k in KEYS if holes(values.get(k, "")) != holes(english[k])], [])
    if path.name != "english.lng":
        check(f"{path.name} translates the search (no long sentence left in English)", [k for k in KEYS if values[k] == english[k] and len(english[k]) > 25], [])
        check(f"{path.name} names the button in the Help text of the screen", values["HELP_DOCS_ASK"] in values["HELP_CH_SETUP_HELP_MEDIUM"], True)

print(f"FAILURES: {failures}")
sys.exit(1 if failures else 0)
