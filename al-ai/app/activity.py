"""Each committee step's activity trail: short lines written at real events while the step runs (al-core/SCHEMA.md, `steps.<step>.activity`).

The committee opens a trail around each step (`for_step`), and the code doing the work calls `note` at the moment something
happens: a model call starts or fails, a rate or a search comes back, a vote is read. A line is never made up or timed. Code
running outside a step (the local runner's own calls, the tests of one agent) has no trail open, so `note` does nothing there.
The lines are progress only: a sink that fails is logged and the step goes on.
"""

import logging
import re
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Callable, Iterator

log = logging.getLogger("al-ai.activity")

MAX_TEXT = 200  # one short line in the portal; a long provider error is cut, the whole of it is in ai_calls and the run log

Sink = Callable[[str], None]
_sink: ContextVar[Sink | None] = ContextVar("activity_sink", default=None)


@contextmanager
def for_step(sink: Sink | None) -> Iterator[None]:
    """Send every `note` made inside the block, on this thread, to `sink`. The two agent steps run on their own threads, so each keeps its own."""
    token = _sink.set(sink)
    try:
        yield
    finally:
        _sink.reset(token)


def note(text: str) -> None:
    sink = _sink.get()
    if sink is None:
        return
    try:
        sink(text if len(text) <= MAX_TEXT else text[: MAX_TEXT - 1] + "…")
    except Exception:
        log.exception("could not save an activity line")


def calling(provider: str, model: str, attempt: int) -> None:
    note(f"Calling {provider} {model}" + (f" (attempt {attempt})" if attempt > 1 else ""))


def attempt_ended(attempt: dict) -> None:
    """The line for one model attempt that has just ended, from the attempt the retry loop logs."""
    outcome, error = attempt["outcome"], attempt.get("error")
    if outcome == "ok":
        note(f"Reply accepted after {attempt['duration_s']:.1f} s")
    elif outcome == "invalid_reply":
        note("Reply rejected: it didn't match the expected format")
    elif outcome == "missing_key":
        note(f"Not sent: {error}")
    else:
        note(provider_error_line(attempt["provider"], error))


def provider_error_line(provider: str, error: str | None) -> str:
    return f"{provider} error: {short_reason(error)}"


def failure_reason(step: dict) -> str:
    """The reason on a failed step's last trail line. A step that ran out of retries on rejected replies gets a fixed reason:
    the rejection message can quote the model's own words, and brokers can read the trail."""
    attempts = step.get("attempts") or []
    if attempts and attempts[-1].get("outcome") == "invalid_reply":
        return "the reply didn't match the expected format"
    return short_reason(step.get("error"))


def short_reason(error: str | None) -> str:
    """An error as a few plain words for the trail, which brokers can read: the HTTP status when there is one, otherwise the
    first line up to its first colon, so a provider's body or a quoted reply never reaches it. The whole error stays in ai_calls
    and the run log."""
    status = re.search(r"HTTP (\d{3})", error or "")
    if status:
        return f"HTTP {status.group(1)}"
    head = (error or "no details").splitlines()[0].split(":", 1)[0]
    if head.count("(") > head.count(")"):
        head = head[: head.rfind("(")]
    head = head.strip() or "no details"
    return head if len(head) <= 80 else head[:79] + "…"


def waiting(pause_s: float) -> None:
    note(f"Waiting {pause_s:.0f} s before retrying")
