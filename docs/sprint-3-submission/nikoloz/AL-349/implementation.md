# AL-349: As an underwriter, I read a tighter loan file with no empty boxes and the affordability figures shown

## What was built

An empty valuation card becomes a one-line notice, and Collateral takes the full row. An agent with no concerns or conditions shows the single line "No concerns or conditions raised". The run IDs and times move into a "Run details" disclosure, with copyable IDs. The Affordability tab shows the monthly repayment, DTI against 40%, stressed DTI against 50%, the monthly surplus and the policy breaches; a missing figure reads "Not stored". The header logo links to the role's Overview. Review commit d65bb1d, answering Nic's review, stops a failed re-run from showing the previous run's figures, takes DTI from the same stored breakdown as the other figures, keeps the layout steady while the review loads, and adds the surplus bar.

## Pull requests: web portal

| PR | Title | Merged / state | By |
|---|---|---|---|
| [#287](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/287) | AL-349 Tighten the loan file and show the affordability figures | 2026-11-26 (9a9a18f) | Nikoloz |

## Main files changed

- al-web/src/components/lending/AffordabilityFigures.tsx
- al-web/src/components/lending/AgentVote.tsx
- al-web/src/components/lending/CommitteeConsole.tsx
- al-web/src/components/lending/ValuationBreakdown.tsx
- al-web/src/pages/shared/LoanFilePage.tsx
- al-web/src/components/PortalHeader.tsx
- al-web/src/services/loanFileService.ts

## How it was tested

- PR #287 at open (rebased branch at 5531162, 26 Nov): `npm test` passed 1,042 tests in 53 files. One timeout on the first run passed when run alone (the known load flake). `tsc -b`, `npm run build` and betterleaks were clean.
- After review commit d65bb1d (26 Nov), the PR's CI passed: "Web tests" 1,046 tests in 53 files ([run 45733156363](https://github.com/CS3-Agentic-Lender/agentic-lender/actions/runs/45733156363)), the "Portal" build (`tsc -b && vite build`) and "Secret scan".

See test-case.pdf for the result of each criterion, including the checks that were not run.

## Limits and known issues

Merged 26 Nov as 9a9a18f. The committee run record does not store its calculations. The Affordability tab therefore reads the underwriting review's `dtiBreakdown`, which the run's calculations step writes, and the breaches stored with the run's policy gate. The tab says so on screen.

## Evidence

PR #287's description, Nic's review and the CI runs on d65bb1d. File paths are as on `main` at b0d97c2, the end of the sprint.
