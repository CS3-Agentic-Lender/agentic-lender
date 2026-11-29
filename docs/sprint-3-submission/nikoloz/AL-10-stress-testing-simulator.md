# Use case: AL-10 Stress-Testing Simulator

**Epic.** An underwriter changes an interest rate or house-price assumption and reads how the portfolio changes. Figures come from al-ai.

## What changed in Sprint 3

- Rate shock delivered in [PR #266](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/266), merged 24 Nov; redesigned in [PR #286](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/286), merged 26 Nov.
- House-price fall delivered in [PR #289](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/289), merged 28 Nov.
- The live rate-shock URL correction, [PR #288](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/288), merged 27 Nov; the live page now calls the API gateway.
- Before/after affordability bands on the rate shock page, [PR #292](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/292), merged 28 Nov.

## Overview

| Item | Detail |
|---|---|
| Epic | AL-10 Stress-Testing Simulator |
| Owner | Nikoloz (portal); the al-ai portfolio endpoints by Solomon (Dumi), AL-68 and AL-69 |
| Sprint | Sprint 3 |
| Wireframes | AL-40/wireframe.png, AL-41/wireframe.png, AL-348/wireframe.png |

## Goal

As an underwriter, I want to change the portfolio's rate or house-price assumptions, so that I can identify applications exposed to reduced affordability or increased LTV.

## Actors

- Underwriter: selects a shock and reads results.
- Portal: sends the request and displays returned figures.
- al-ai: calculates the portfolio response.

## Preconditions

- The underwriter is signed in and the al-ai portfolio endpoints are reachable. On the live site the page reaches them through the API gateway (PR #288, merged 27 Nov).

**Trigger:** the underwriter opens the stress page.

## Main flow

1. Open rate shock. The page starts at +200 bps.
2. Select +100 to +300 bps, or use a preset, then recalculate.
3. The portal calls POST /ai/portfolio/rate-shock.
4. Read the after-rise DTI towers against the 40%/50% rings, the tiles, the "Affordability bands, before and after" chart (PR #292) and "Every application".
5. Follow a loan-file link to examine an application.

## Alternative flows

- House prices (PR #289, merged 28 Nov): open /underwriter/stress/house-prices, choose a fall from 0-40% in steps of 5 and call POST /ai/portfolio/downturn.
- Read the LTV towers against 80%/90%, the "LTV exposure, before and after" chart (counts above 80% and 90%, and the amount above 90% after the fall).
- Open "Loans crossing 90%" or "Every application", then follow a loan-file link.
- Without WebGL, use controls and tables.

## Exceptions

- Loading, calculation error, empty portfolio and forbidden access have separate states.
- Old replies do not overwrite a newer selection.
- Skipped applications are listed with their reasons.
- Until PR #288 merged on 27 Nov, the deployed rate shock called localhost; it now calls the API gateway. A successful signed-in calculation on the hosted site has not been recorded.

## Postconditions

The underwriter has read the returned scenario figures. This is an indicative simulation, not a verified property valuation.

## Business rules

- The portal displays returned figures rather than recalculating them.
- Rate-shock controls use +100 to +300 bps.
- House-price controls use 0-40% in steps of 5; reset to -10%.
- Threshold counts are strictly above 80%/90%, not equal.
- Every numeric result remains available as text.

## Stories in this epic

| Story | Delivery |
|---|---|
| AL-40 | Rate-shock page (PR #266, 24 Nov) and its before/after band chart (PR #292, 28 Nov); portal subtask AL-162 Done, backend AL-68 Done (Solomon (Dumi)) |
| AL-41 | House-price fall page (PR #289, 28 Nov); portal subtask AL-163 Done, backend AL-69 Done (Solomon (Dumi)) |

AL-348, the rate-shock redesign (PR #286, merged 26 Nov), is related to this Epic (no parent set in Jira).

## Not built yet, and known limits

Both pages and the live URL correction are merged. The house-price browser evidence is a sample preview. The original rate shock has a real local API check, with ECB data cached by hand after a timeout. Neither shows that the hosted scenario works; no signed-in run on the live site has been recorded.

## Notes

Evidence: the linked PR descriptions and their recorded test runs. The story test cases (AL-40, AL-41 and AL-348 test-case.pdf) say which checks were real API runs, which were sample previews and which were not run.
