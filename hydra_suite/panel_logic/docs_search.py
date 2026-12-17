# =============================================================================
# HYDRA-UMC SUITE - panel_logic/docs_search.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
#
# The search of the documentation of the installation, without any window toolkit: GET /api/docs/search of the server (which asks HYDRA-UMC-DOCS-QA)
# gives back the sections of the documentation that match a question, each with where it comes from, or says that nothing answers it. It only reads:
# nothing is generated and nothing is sent to a machine. The answer is read defensively (what is not in the shape of the contract is dropped, and an
# answer that cannot be read at all is treated as a refusal), the same way HYDRA-UMC STUDIO reads it. Every outcome is a plain dict and the checks of
# the Help draw it with the generic screen.
# =============================================================================
from __future__ import annotations

import math

from hydra_suite.i18n import _

#: The most characters of a question the server takes, and the number of sections asked for.
MAX_QUESTION = 500
TOP_K = 5
#: How much of a section the Help shows (the rest is in the document it comes from).
EXCERPT = 600

#: What came of asking: the answer, or why there is none. off: the server has no documentation service (or an older server); bad: the question was
#: refused; forbidden: the session may not; refused: the service did not answer like the documentation service; wait: no connection; no_server: no
#: server is chosen.
FAILURES = ("off", "bad", "forbidden", "refused", "wait", "no_server")


def question_problem(question: object) -> str | None:
    """Why a question cannot be sent: it is empty or longer than the server takes."""
    text = question.strip() if isinstance(question, str) else ""
    if not text:
        return "empty"
    return "long" if len(text) > MAX_QUESTION else None


def _number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _passage(raw: object) -> dict | None:
    if not isinstance(raw, dict):
        return None
    for key in ("citation", "source", "heading", "text"):
        if not isinstance(raw.get(key), str):
            return None
    if not (_number(raw.get("score")) and _number(raw.get("coverage"))):
        return None
    passage = {key: raw[key] for key in ("citation", "source", "heading", "text")}
    if isinstance(raw.get("answer"), str) and raw["answer"]:
        passage["answer"] = raw["answer"]
    return passage


def parse_answer(data: object) -> dict | None:
    """The answer of the server, or None when it is not one. An answer that says it is answerable but holds no section is read as not answerable."""
    if not isinstance(data, dict) or not isinstance(data.get("answerable"), bool) or not isinstance(data.get("results"), list):
        return None
    results = []
    for item in data["results"]:
        passage = _passage(item)
        if passage is None:
            return None
        results.append(passage)
    answerable = data["answerable"] and bool(results)
    corpus = data.get("corpus")
    answer = {
        "answerable": answerable,
        "reason": "" if answerable else (data["reason"] if isinstance(data.get("reason"), str) else ""),
        "results": results if answerable else [],
        "corpus": None,
    }
    if isinstance(corpus, dict) and isinstance(corpus.get("signed"), bool):
        release = corpus.get("release")
        answer["corpus"] = {"signed": corpus["signed"], "release": release if isinstance(release, str) else None}
    return answer


def outcome_of(result: object) -> dict:
    """What came of the request: `result` is (status, body) as the client gives it, or None when there was no connection."""
    if not isinstance(result, tuple) or len(result) != 2:
        return {"kind": "wait"}
    status, body = result
    if status == 200:
        answer = parse_answer(body)
        return {"kind": "answer", "answer": answer} if answer else {"kind": "refused"}
    if status in (404, 503):
        return {"kind": "off"}
    if status == 400:
        return {"kind": "bad"}
    if status in (401, 403):
        return {"kind": "forbidden"}
    return {"kind": "refused"}


def failure_text(kind: str) -> str:
    return _("HELP_DOCS_ERROR_" + (kind if kind in FAILURES else "refused").upper(), max=MAX_QUESTION)


def checks(outcome: dict | None) -> list[dict]:
    """The checks of the Help that show an outcome: nothing before a question was asked."""
    if not isinstance(outcome, dict):
        return []
    kind = outcome.get("kind")
    if kind != "answer":
        return [{"id": "docs:error", "state": "warn", "label": _("HELP_DOCS_TITLE"), "hint": failure_text(str(kind))}]
    answer = outcome["answer"]
    if not answer["answerable"]:
        hint = _("HELP_DOCS_NOTHING") + (("\n" + _("HELP_DOCS_REASON", reason=answer["reason"])) if answer["reason"] else "")
        return [{"id": "docs:nothing", "state": "info", "label": _("HELP_DOCS_TITLE"), "hint": hint}]
    found = [{"id": "docs:summary", "state": "info", "label": _("HELP_DOCS_SECTIONS", count=len(answer["results"])), "hint": _corpus_line(answer["corpus"])}]
    for index, item in enumerate(answer["results"], 1):
        text = item["text"] if len(item["text"]) <= EXCERPT else item["text"][:EXCERPT] + "..."
        lines = ([item["answer"]] if item.get("answer") else []) + [text, _("HELP_DOCS_FROM", source=item["source"]) + " " + item["citation"]]
        found.append({"id": f"docs:{index}", "state": "info", "label": item["heading"] or item["source"], "hint": "\n".join(lines)})
    return found


def _corpus_line(corpus: dict | None) -> str:
    if not corpus:
        return ""
    if corpus["signed"]:
        return _("HELP_DOCS_CORPUS_SIGNED", release=corpus["release"] or "?")
    return _("HELP_DOCS_CORPUS_UNSIGNED")


def buttons(question: object, busy: bool) -> list[dict]:
    """The button that asks: it is on when the question can be sent and no answer is awaited."""
    return [{"id": "docs_ask", "label": _("HELP_DOCS_ASKING") if busy else _("HELP_DOCS_ASK"), "enabled": question_problem(question) is None and not busy, "danger": False, "confirm": ""}]
