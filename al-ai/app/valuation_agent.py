"""The valuation agent step: one committee step that explains numbers our own code already worked out.

Code works out the price gap, the "price needs review" flag and both loan to value figures (app.valuation_checks). The
model only explains whether the price is in line and how sure the estimate is, and may suggest a condition. Whatever it
replies is checked against the schema and against the figures we gave it, and it can never clear a flag the code set.

A bad reply gets one retry with the error shown. A provider error that may clear (a timeout or an outage or a rate
limit) gets up to two retries with a pause. After that the step fails with the reason. There is no other model to fall
back to: moving the step to another provider is an edit to agents.json made by a person. Every attempt is logged.
"""

import json
import logging
import re
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Callable

from app import activity, affordability, valuation_checks
from app import retry_policy
from app.llm import clients, config

log = logging.getLogger("al-ai.valuation-agent")

# v2 adds the HELOC rules. v1 stays in prompts/ because the saved runs and logs name it.
PROMPT_VERSION = "valuation-agent-v2"
PROMPT_PATH = Path(__file__).parent / "prompts" / "valuation_agent_v2.md"
PROMPT = PROMPT_PATH.read_text()

SYSTEM = "You are a careful analyst. You reply only with one JSON object that matches the schema."
RATINGS = ("strong", "adequate", "weak", "unsupported")
RECOMMENDATIONS = ("Approve", "Conditionally Approve", "Decline")
LOAN_TYPES = ("mortgage", "heloc")
SCHEMA = {
    "type": "object",
    "properties": {
        "rating": {"type": "string", "enum": list(RATINGS)},
        "recommendation": {"type": "string", "enum": list(RECOMMENDATIONS)},
        "conditions": {"type": "array", "items": {"type": "string"}},
        "explanation": {"type": "string"},
    },
    "required": ["rating", "recommendation", "conditions", "explanation"],
    "additionalProperties": False,
}
MAX_ITEMS = 5
MAX_SENTENCE = 300
MAX_EXPLANATION = 900
# Figures that are not in DATA but are ours to say: the basis reads "2024 asking-price estimate".
POLICY_NUMBERS = {2024.0}
INVALID_REPLY_RETRIES = retry_policy.INVALID_REPLY_RETRIES
PROVIDER_RETRIES = retry_policy.PROVIDER_RETRIES
BACKOFF_S = retry_policy.BACKOFF_S
RETRYABLE_CLIENT_ERRORS = {408, 429}  # any other 4xx (a wrong key, a bad request) will not be fixed by asking again


class ReplyRejected(ValueError):
    """The model replied, but not with something we accept. The message is shown to the model on the retry."""


def build_facts(
    *,
    county: str,
    property_type: str,
    bedrooms: int,
    floor_area_m2: float,
    ber: str,
    routing_key: str,
    asking_price_eur: float | None,
    loan_eur: float,
    estimate_eur: float,
    review_threshold: float,
    support_warnings: tuple[str, ...] = (),
    loan_type: str = "mortgage",
    existing_mortgage_balance_eur: float | None = None,
) -> dict:
    """The only figures the agent sees. Code works them all out and the model quotes them. No name or full Eircode goes in.

    For a HELOC `loan_eur` is the requested credit line. There is no asking price, so there is no gap and no purchase LTV:
    the home is judged on combined LTV (what is owed plus the line, over the estimate) against the 80% HELOC cap.
    """
    if loan_type not in LOAN_TYPES:
        raise ValueError(f"loan_type must be one of {list(LOAN_TYPES)}")
    home = {
        "county": county, "property_type": property_type, "bedrooms": bedrooms, "floor_area_m2": floor_area_m2, "ber": ber,
        "eircode_area": routing_key, "loan_type": loan_type, "estimate_basis": "2024 asking-price estimate",
        "estimate_eur": round(estimate_eur, 2),
    }
    if loan_type == "heloc":
        if asking_price_eur is not None:
            raise ValueError("a HELOC has no asking price")
        if existing_mortgage_balance_eur is None:
            raise ValueError("a HELOC needs the existing mortgage balance")
        cltv = affordability.combined_ltv(existing_mortgage_balance_eur, loan_eur, estimate_eur)
        return home | {
            "existing_mortgage_balance_eur": round(existing_mortgage_balance_eur, 2),
            "line_eur": round(loan_eur, 2),
            "combined_ltv_pct": round(cltv * 100, 2),
            "combined_ltv_limit_pct": round(affordability.HELOC_LTV_CAP * 100, 2),
            "combined_ltv_within_limit": cltv <= affordability.HELOC_LTV_CAP,
            "support_warnings": list(support_warnings),
        }
    if existing_mortgage_balance_eur is not None:
        raise ValueError("an existing mortgage balance is for a HELOC only")
    c = valuation_checks.check_valuation(
        estimate=estimate_eur, loan=loan_eur, asking_price=asking_price_eur,
        review_threshold=review_threshold, support_warnings=tuple(support_warnings),
    )
    pct = lambda x: None if x is None else round(x * 100, 2)  # noqa: E731
    return home | {
        "asking_price_eur": None if asking_price_eur is None else round(asking_price_eur, 2),
        "loan_eur": round(loan_eur, 2),
        "price_gap_pct": pct(c.price_gap),
        "review_threshold_pct": pct(review_threshold),
        "price_needs_review": c.needs_review,
        "purchase_ltv_pct": pct(c.purchase_ltv),
        "purchase_ltv_within_limit": c.purchase_ltv_within_limit,
        "model_ltv_pct": pct(c.model_ltv),
        "model_ltv_within_limit": c.model_ltv_within_limit,
        "ltv_limit_pct": round(valuation_checks.LTV_LIMIT * 100, 2),
        "support_warnings": list(c.support_warnings),
    }


def build_prompt(facts: dict) -> str:
    return PROMPT.replace("{data}", json.dumps(facts, indent=2))


def _numbers(text: str) -> list[float]:
    return [float(n.replace(",", "")) for n in re.findall(r"\d+(?:,\d{3})*(?:\.\d+)?", text)]


def _allowed_numbers(facts: dict) -> set[float]:
    allowed = set(POLICY_NUMBERS)
    for value in facts.values():
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            # _numbers() drops the sign, so compare sizes. A rounded form is fine too ("100.6" for 100.59).
            allowed |= {abs(float(value)), round(abs(value), 0), round(abs(value), 1)}
    # Digits inside a text fact are given too: the Eircode area "D24" and the BER "C1" are in DATA, so "D24" and "C1" are not invented figures.
    for value in facts.values():
        for text in value if isinstance(value, list) else [value]:
            if isinstance(text, str):
                allowed |= set(_numbers(text))
    return allowed


def check_reply(reply, facts: dict) -> dict:
    """Check a parsed reply. Raises ReplyRejected with a message the model can act on."""
    if not isinstance(reply, dict):
        raise ReplyRejected("the reply must be one JSON object")
    if set(reply) != {"rating", "recommendation", "conditions", "explanation"}:
        raise ReplyRejected('the fields must be exactly "rating", "recommendation", "conditions" and "explanation"')
    if not isinstance(reply["rating"], str) or reply["rating"] not in RATINGS:
        raise ReplyRejected(f'"rating" must be one of {list(RATINGS)}')
    if not isinstance(reply["recommendation"], str) or reply["recommendation"] not in RECOMMENDATIONS:
        raise ReplyRejected(f'"recommendation" must be one of {list(RECOMMENDATIONS)}')
    conditions, explanation = reply["conditions"], reply["explanation"]
    if not isinstance(conditions, list) or len(conditions) > MAX_ITEMS:
        raise ReplyRejected(f'"conditions" must be a list of at most {MAX_ITEMS} sentences')
    for item in conditions:
        if not isinstance(item, str) or not item.strip() or len(item) > MAX_SENTENCE:
            raise ReplyRejected('every item in "conditions" must be a short, non-empty sentence')
    if not isinstance(explanation, str) or not explanation.strip() or len(explanation) > MAX_EXPLANATION:
        raise ReplyRejected(f'"explanation" must be a non-empty text of at most {MAX_EXPLANATION} characters')
    allowed = _allowed_numbers(facts)
    for item in [*conditions, explanation]:
        for n in _numbers(item):
            if n not in allowed:
                raise ReplyRejected(f'"{item}" quotes {n:g}, which is not in DATA')
    # Code decides what a review flag or an LTV over the limit means. The reply cannot clear it.
    flags = ("price_needs_review", "purchase_ltv_within_limit", "model_ltv_within_limit", "combined_ltv_within_limit")
    blocked = facts.get(flags[0]) is True or any(facts.get(name) is False for name in flags[1:])
    if blocked and reply["recommendation"] == "Approve":
        raise ReplyRejected("you cannot recommend Approve when price_needs_review is true or a loan to value is over the limit")
    return reply


@dataclass
class AgentResult:
    ok: bool
    reply: dict | None
    failure_reason: str | None
    attempts: list[dict] = field(default_factory=list)


def _retryable(exc: clients.LlmError) -> bool:
    return exc.status is None or exc.status >= 500 or exc.status in RETRYABLE_CLIENT_ERRORS


def run(
    facts: dict,
    *,
    run_id: str,
    agent: config.AgentModel | None = None,
    transport: clients.Transport = clients.urllib_transport,
    env: dict | None = None,
    sleep: Callable[[float], None] = time.sleep,
    budget: retry_policy.Budget | None = None,
    context: dict | None = None,
    record: Callable[[dict, dict], None] | None = None,
) -> AgentResult:
    """Run the step with the model agents.json names for the valuation agent. Never calls any other model.

    `context` (run_id, application_id, broker_id) is added to every logged attempt, the same as the shared retry loop does.
    `record(attempt, request)` saves each attempt as an `ai_calls` document, as in agent_loop.run_step; if it raises, the step fails."""
    agent = agent or config.load().agent("valuation")
    prompt = build_prompt(facts)
    attempts: list[dict] = []
    error = None  # why the last reply was rejected, shown to the model on the retry
    invalid_retries = provider_retries = 0
    while True:
        if budget is not None and budget.remaining() <= 0:
            return AgentResult(False, None, budget.reason(), attempts)
        sent = prompt if error is None else f"{prompt}\n\nYour previous reply was rejected: {error}. Reply again with only the corrected JSON object."
        t0 = time.monotonic()
        attempt = {
            "run_id": run_id, "attempt": len(attempts) + 1, "provider": agent.provider, "model": agent.model,
            "prompt_version": PROMPT_VERSION, "started_at": datetime.now(UTC).isoformat(), **(context or {}), "raw_reply": None, "parsed_reply": None,
            "request_id": None, "input_tokens": None, "output_tokens": None, "outcome": None, "error": None,
        }
        retry, retry_after, status = False, None, None
        activity.calling(agent.provider, agent.model, attempt["attempt"])
        try:
            got = clients.complete_json(agent.provider, agent.model, SYSTEM, sent, SCHEMA, transport=transport, env=env, timeout=retry_policy.call_timeout(budget))
            attempt.update(raw_reply=got.raw_reply, request_id=got.request_id, input_tokens=got.input_tokens, output_tokens=got.output_tokens)
            attempt["parsed_reply"] = check_reply(got.parsed, facts)
            attempt["outcome"] = "ok"
        except ReplyRejected as exc:
            attempt.update(outcome="invalid_reply", error=str(exc))
            error, invalid_retries, retry = str(exc), invalid_retries + 1, invalid_retries < INVALID_REPLY_RETRIES
        except clients.InvalidReply as exc:  # not JSON, or JSON that breaks the schema
            attempt.update(outcome="invalid_reply", error=str(exc), raw_reply=exc.raw_reply, request_id=exc.request_id,
                           input_tokens=exc.input_tokens, output_tokens=exc.output_tokens)
            error, invalid_retries, retry = str(exc), invalid_retries + 1, invalid_retries < INVALID_REPLY_RETRIES
        except clients.MissingKey as exc:  # nothing was sent and asking again cannot help
            attempt.update(outcome="missing_key", error=str(exc))
        except clients.LlmError as exc:  # a timeout or an outage or a rate limit, or a wrong key
            attempt.update(outcome="provider_error", error=str(exc))
            retry = _retryable(exc) and retry_policy.retries_left(exc.status, provider_retries)
            retry_after, status = exc.retry_after, exc.status
        attempt["duration_s"] = round(time.monotonic() - t0, 3)
        attempts.append(attempt)
        log.info(json.dumps(attempt))
        activity.attempt_ended(attempt)
        if record is not None:
            try:
                record(attempt, {"system": SYSTEM, "prompt": sent, "schema": SCHEMA})
            except Exception as exc:
                return AgentResult(False, None, f"the AI call could not be logged: {exc}", attempts)
        if attempt["outcome"] == "ok":
            return AgentResult(True, attempt["parsed_reply"], None, attempts)
        if not retry:
            return AgentResult(False, None, attempt["error"], attempts)
        if attempt["outcome"] == "provider_error":
            pause = retry_policy.pause_before_retry(provider_retries, retry_after, budget, status)
            if pause is None:
                return AgentResult(False, None, budget.reason(), attempts)
            activity.waiting(pause)
            sleep(pause)
            provider_retries += 1


def made_up_application() -> dict:
    """A made-up application for a real run: a Cork semi-D, valued by the saved model, with the estimate worked out here and never typed in."""
    from app import valuation_model

    home = dict(county="Cork", property_type="Semi-D", bedrooms=3, floor_area_m2=111.0, ber="B")
    routing_key = "T12"
    estimate = valuation_model.estimate_value(*home.values(), routing_key)
    return build_facts(
        **home, routing_key=routing_key, asking_price_eur=round(estimate * 1.12, -3), loan_eur=round(estimate * 0.95, -3), estimate_eur=estimate,
        review_threshold=valuation_model.review_threshold(),
    )


def main(argv: list[str]) -> int:
    """A real run on a made-up application: cd al-ai && uv run python -m app.valuation_agent [provider ...]. Results go to docs/valuation-agent-runs.json."""
    from app.llm import smoke

    env = smoke.load_env()
    cfg = config.load()
    agents = [cfg.agent("valuation")] if not argv else [config.AgentModel(p, cfg.smoke_models()[p]) for p in argv]
    facts = made_up_application()
    runs = []
    for agent in agents:
        result = run(facts, agent=agent, run_id=f"demo-{agent.provider}", env=env)
        last = result.attempts[-1]
        print(f"{'passed' if result.ok else 'FAILED':7} {agent.provider:7} {agent.model:24} attempts={len(result.attempts)} {last['duration_s']}s "
              f"request {last['request_id']} {result.failure_reason or ''}")
        runs.append({"provider": agent.provider, "model": agent.model, "ok": result.ok, "failure_reason": result.failure_reason,
                     "reply": result.reply, "attempts": result.attempts})
    out = smoke.AL_AI / "docs" / "valuation-agent-runs.json"
    out.write_text(json.dumps({"what": "Real runs of the valuation agent step on one made-up application. No keys are stored here.",
                               "facts": facts, "runs": runs}, indent=1) + "\n")
    print("saved", out)
    return 0 if all(r["ok"] for r in runs) else 1


if __name__ == "__main__":
    import sys

    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    sys.exit(main(sys.argv[1:]))
