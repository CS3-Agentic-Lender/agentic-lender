# AL-30: As an underwriter, I read each agent's reasoning trail and the committee's consensus

## What was built

The loan file reads the stored committee run: each agent's vote, rating, concerns, conditions, report, provider and model, the logged calls, the Market & Macro outlook and sources, the credit memo under its headings and the policy gate. Clicking a pillar on the 3D council selects the matching text tab. Under the 23 Nov team decision the committee shows only to underwriters (read-only to admins); a broker sees the underwriter's decision on the file, not the votes or reasoning. The "Re-run" button on a failed run was added in PR #290, merged 28 Nov.

## Pull requests: web portal

| PR | Title | Merged | Sprint | By |
|---|---|---|---|---|
| [#195](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/195) | AL-156 Add the committee deliberation console to the loan file | 2026-11-12 (596230b) | Sprint 2 | Nikoloz |
| [#207](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/207) | AL-156 Render the stored credit memo under its headings | 2026-11-15 (3417f5c) | Sprint 2 | Nikoloz |
| [#280](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/280) | AL-333 Restyle the loan file with the 3D committee and blockchain stages | 2026-11-23 (3efeea3) | Sprint 3 | Nikoloz |
| [#290](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/290) | AL-30 Let an underwriter re-run a failed committee run | 2026-11-28 (5ab2d30) | Sprint 3 | Nikoloz |

## Main files changed

- al-web/src/components/lending/CommitteeConsole.tsx
- al-web/src/components/lending/CreditMemo.tsx
- al-web/src/components/lending/CommitteeStage.tsx
- al-web/src/services/committeeService.ts
- al-web/src/services/committeeRunService.ts (PR #290)
- al-web/src/context/CommitteeContext.tsx (PR #290)

## How it was tested

PR #290: 74 tests passed in the two touched files. Locally the full suite passed 1127 of 1133 in both runs, with five files timing out under load and passing alone; the PR's "Web tests" CI run on fcc5c96 passed all 1133 tests in 59 files ([run 45898340879](https://github.com/CS3-Agentic-Lender/agentic-lender/actions/runs/45898340879)). tsc -b, the build and betterleaks were clean. Nic's approval (26 Nov) checked the request, the 201 response and every error case against al-ai.

PR #207: 717 tests in the branch run and 14 in a fresh focused run; the production build passed with the bundle-size warning. PR #280: 780 tests, then 792 after the review fixes.

See test-case.pdf for the browser, automated and Not run results by criterion.

## Limits and known issues

The memo headings, Market & Macro sources and failed-run Re-run have not been checked on a real committee run in the browser; PR #290's hosted check was a CORS preflight only. One sign-out alert test failed under load on untouched main at the time; it was fixed separately in PR #291 on 28 Nov.

Jira shows AL-30 resolved on 27 Nov; PR #290 merged the next day, 28 Nov.

## Evidence

The linked PR descriptions, reviews and CI runs, and end-of-sprint main at b0d97c2.
