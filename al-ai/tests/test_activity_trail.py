"""Each committee step's activity trail (al-core/SCHEMA.md `steps.<step>.activity`): the lines a store is told while the run goes.

Fake providers, as in the committee tests: no network, no keys. The Firestore side is in test_auto_start.py.
"""

import re

from app import activity, retry_policy
from app import market_agent as ma

import test_committee as tc
import test_market_agent as tm


class TrailStore(tc.MemoryRunStore):
    def __init__(self, broken=False):
        super().__init__()
        self.lines, self.broken = [], broken

    def save_activity(self, application_id, run_id, step, text):
        if self.broken:
            raise RuntimeError("firestore said no")
        self.lines.append((step, text))

    def trail(self, step):
        return [text for name, text in self.lines if name == step]


def shape(lines):
    """The lines with their measured seconds blanked, so a test can compare them exactly."""
    return [re.sub(r"\d+\.\d s", "N s", line) for line in lines]


def test_a_complete_run_tells_each_step_what_really_happened_in_order():
    record, _, store = tc.go(tc.MORTGAGE, store=TrailStore())
    assert record["status"] == "complete"
    valuation = record["steps"]["valuation_model"]
    breaches = record["steps"]["calculations"]["output"]["breaches"]
    assert shape(store.trail("validate")) == ["Application file checked: mortgage, " + tc.MORTGAGE["property"]["county"], "Done in N s"]
    assert shape(store.trail("valuation_model")) == [
        f"Valuation model {valuation['model_version']}: estimate €{valuation['output']['estimate_eur']:,.0f}", "Done in N s"]
    assert shape(store.trail("market")) == [
        "ECB rates read: main refinancing 2.15%, Irish new mortgages 4% (2026-09)",
        "Reusing today's Market & Macro report market-test: no new search or model call",
        "Outlook: stable",
        "Done in N s",
    ]
    assert shape(store.trail("calculations")) == [
        "Repayments worked out at the 4% benchmark rate",
        "Policy rules LTI_CAP, LTV_CAP checked: " + (f"broken {', '.join(breaches)}" if breaches else "none broken"),
        "Done in N s",
    ]
    assert shape(store.trail("affordability")) == [
        "Calling ollama qwen3.5:9b", "Reply accepted after N s", "Vote: Conditionally Approve, rating adequate", "Done in N s"]
    assert shape(store.trail("valuation_agent")) == [
        "Calling groq openai/gpt-oss-120b", "Reply accepted after N s", "Vote: Conditionally Approve, rating adequate", "Done in N s"]
    assert shape(store.trail("strategist")) == ["Calling gemini gemini-3.1-flash-lite", "Reply accepted after N s", "Vote: Approve", "Done in N s"]
    gate = record["steps"]["policy_gate"]["output"]
    moved = "Policy gate kept Approve" if gate["effective"] == "Approve" else f"Policy gate moved Approve to {gate['effective']}"
    assert shape(store.trail("policy_gate")) == [moved, "Done in N s"]


def test_a_provider_error_shows_the_error_the_wait_and_the_second_attempt():
    providers = tc.Providers()
    providers.replies["ollama.test"] = [(503, b"busy"), tc.AFFORDABILITY]
    record, _, store = tc.go(tc.MORTGAGE, providers, store=TrailStore())
    assert record["status"] == "complete"
    lines = shape(store.trail("affordability"))
    assert lines[0] == "Calling ollama qwen3.5:9b" and lines[1] == "ollama error: HTTP 503"
    assert lines[2:] == [f"Waiting {retry_policy.pause_before_retry(0, None, None, 503):.0f} s before retrying", "Calling ollama qwen3.5:9b (attempt 2)", "Reply accepted after N s",
                         "Vote: Conditionally Approve, rating adequate", "Done in N s"]


def test_a_failed_step_ends_its_trail_with_the_reason_and_the_steps_it_skips_have_none():
    record, _, store = tc.go(tc.MORTGAGE, tc.Providers(ollama=(500, b"down")), store=TrailStore())
    assert record["failed_step"] == "affordability"
    last = shape(store.trail("affordability"))[-1]
    assert last == "Failed after N s: HTTP 500"
    assert store.trail("strategist") == [] and store.trail("policy_gate") == []


def test_a_store_that_cannot_save_activity_never_fails_the_run(caplog):
    with caplog.at_level("ERROR", logger="al-ai.activity"):
        record, _, store = tc.go(tc.MORTGAGE, store=TrailStore(broken=True))
    assert record["status"] == "complete" and store.saved == [record]
    assert "activity" in caplog.text


def test_a_store_without_save_activity_runs_as_before():
    record, _, store = tc.go(tc.MORTGAGE)
    assert record["status"] == "complete" and store.saved == [record]


def test_a_new_market_report_shows_each_search_and_its_results():
    lines = []
    with activity.for_step(lines.append):
        got = tm.go(tm.Net())
    assert got.ok
    assert shape(lines) == [
        f"Searching the web: {ma.QUERIES[0]}", f"{len(tm.HITS)} search results",
        f"Searching the web: {ma.QUERIES[1]}", f"{len(tm.HITS)} search results",
        "Calling gemini gemini-3.1-flash-lite", "Reply accepted after N s",
    ]


def test_a_long_line_is_cut_to_the_limit_and_nothing_is_noted_outside_a_step():
    lines = []
    activity.note("nobody is listening")
    with activity.for_step(lines.append):
        activity.note("x" * 500)
    assert len(lines) == 1 and len(lines[0]) == activity.MAX_TEXT and lines[0].endswith("…")


def test_a_provider_error_line_never_carries_the_raw_body():
    body = 'gemini answered HTTP 503: { "error": { "code": 503, "message": "This model is currently experiencing high demand." } }'
    assert activity.provider_error_line("gemini", body) == "gemini error: HTTP 503"
    assert activity.provider_error_line("groq", "connection reset by peer") == "groq error: connection reset by peer"
    assert len(activity.provider_error_line("groq", "x" * 300)) <= len("groq error: ") + 80


def test_a_rejected_reply_line_never_quotes_the_reply():
    lines = []
    with activity.for_step(lines.append):
        activity.attempt_ended({"outcome": "invalid_reply", "error": "expected a vote, got: 'the borrower Ann Lee earns 92k'", "provider": "groq"})
    assert lines == ["Reply rejected: it didn't match the expected format"]


def test_no_provider_body_reaches_any_trail_line_of_a_failed_step():
    planted = b"PLANTED-SECRET-BODY borrower Ann Lee"
    record, _, store = tc.go(tc.MORTGAGE, tc.Providers(ollama=(500, planted)), store=TrailStore())
    assert record["failed_step"] == "affordability"
    assert not any("PLANTED" in line for line in store.trail("affordability"))


def test_a_reason_without_a_status_keeps_only_its_first_words():
    assert activity.short_reason("search timed out: {'query': 'Ann Lee 92k'}") == "search timed out"
    assert activity.short_reason(None) == "no details"


def test_a_reason_cut_inside_brackets_drops_the_open_bracket():
    assert activity.short_reason("the ECB could not be reached (URLError: <urlopen error timed out>)") == "the ECB could not be reached"
    assert activity.short_reason("model busy (retry later)") == "model busy (retry later)"


def test_a_step_that_runs_out_of_rejected_replies_never_quotes_the_model():
    planted = {**tc.AFFORDABILITY, "concerns": ["PLANTED Ann Lee earns 987654 a year"]}
    record, _, store = tc.go(tc.MORTGAGE, tc.Providers(ollama=planted), store=TrailStore())
    assert record["failed_step"] == "affordability"
    lines = store.trail("affordability")
    assert not any("PLANTED" in line or "987654" in line for line in lines)
    assert shape(lines)[-1] == "Failed after N s: the reply didn't match the expected format"
