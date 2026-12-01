# AL-40: As an underwriter, I apply a +100 to +300 bps rate shock and see how the portfolio holds up

## What was built

The underwriter chooses a rise of +100 to +300 bps and the page calls POST /ai/portfolio/rate-shock. The original band chart page (PR #266) was redesigned in PR #286 as a light page with a dark 3D stage, docked controls, one DTI tower per application, 40% and 50% threshold rings, summary tiles and an "Every application" table. The portal displays the figures the backend returns and recalculates none of them. PR #292 (merged 28 Nov) adds an "Affordability bands, before and after" chart between the tiles and the table, drawn from the response's before and after band totals; it keeps the last good totals on screen when a later request fails.

## Pull requests: web portal

| PR | Title | Merged | By |
|---|---|---|---|
| [#266](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/266) | AL-162 Add the rate shock page with the affordability band chart | 2026-11-24 (8ff3e12) | Nikoloz |
| [#286](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/286) | AL-348 Restyle the rate shock with a 3D view of the portfolio | 2026-11-26 (ebcfa88) | Nikoloz |
| [#288](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/288) | Send the live rate shock to the API gateway instead of localhost | 2026-11-27 (45106f2) | Nikoloz |
| [#292](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/292) | AL-40 Show the affordability bands before and after the shock | 2026-11-28 (006edb0) | Nikoloz |

## Main files changed

- al-web/src/pages/underwriter/RateShockPage.tsx
- al-web/src/context/StressContext.tsx
- al-web/src/components/stress/RateShockStage.tsx
- al-web/src/components/stress/ShockResultsTable.tsx
- al-web/src/components/stress/BandShiftChart.tsx (PR #292)
- al-web/src/services/stressService.ts
- .github/workflows/portal.yml and al-web/src/services/stressService.ts (PR #288, deployment URL correction)

## How it was tested

PR #266: 33 new tests; npm test passed 756 of 756, then 769 of 769 after merging main; npm run build passed. PR #286: the PR body records 1048 passed; the PR's "Web tests" CI run on review commit 712a559 passed 1054 tests in 55 files ([run 45732873541](https://github.com/CS3-Agentic-Lender/agentic-lender/actions/runs/45732873541)).

PR #292 has two commits, de7186e and 684b7b5 (merged as 006edb0). On the first commit npm test passed 1,103 tests in 58 files. On 684b7b5, after the review fixes, the "Web tests" CI run passed 1,205 tests in 63 files ([run 46159396153](https://github.com/CS3-Agentic-Lender/agentic-lender/actions/runs/46159396153)), and Nikoloz's reply on the PR (28 Nov) records 1205 tests passing with build and betterleaks clean. Nic's approval (28 Nov) records 1204 of 1205 in his local run; the one failure was a timeout in `admin-business.test.tsx` under the full run, a file this PR does not touch, which passes on its own.

See test-case.pdf for the browser, automated and Not run results by criterion. The hand check for criterion 4 is in worked-example.pdf.

## Limits and known issues

The original local run needed a manually cached ECB mortgage rate of 3.9% after a timeout. The PR #286 redesign first replaced the band chart, and PR #292 brought the before and after bands back; separate DTI and surplus charts were dropped by the owner.

Before PR #288 the live page called localhost:5001. PR #288 merged on 27 Nov and the live page now calls the API gateway; a full authenticated hosted calculation has not been recorded.

Jira shows AL-40 resolved on 24 Nov; the band chart in PR #292 was added after review and merged on 28 Nov.

## Evidence

The linked PR descriptions, reviews and CI runs, and end-of-sprint main at b0d97c2.
