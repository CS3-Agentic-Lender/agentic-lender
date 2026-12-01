# AL-41: As an underwriter, I simulate a house price downturn and see the change in portfolio LTVs

## What was built

PR #289 (merged 28 Nov) adds the "House price fall" page at /underwriter/stress/house-prices and its "House prices" navigation entry. It has a 0 to 40% fall control in steps of 5 with presets, a 3D stage with one LTV tower per application and 80% and 90% rings, threshold tiles, an "LTV exposure, before and after" chart, a "Loans crossing 90%" table with loan-file links, "Every application" and an expandable "Calculation and display timing" panel. It calls POST /ai/portfolio/downturn and shows the backend's figures and threshold flags without recalculating them. The 2D exposure chart and the tables still work without WebGL.

## Pull requests: web portal

| PR | Title | Merged | By |
|---|---|---|---|
| [#288](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/288) | Send the live rate shock to the API gateway instead of localhost | 2026-11-27 (45106f2) | Nikoloz |
| [#289](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/289) | AL-163 Add the house price fall page with a 3D stage | 2026-11-28 (2978b1c) | Nikoloz |

## Main files changed

- al-web/src/pages/underwriter/HousePriceFallPage.tsx (PR #289)
- al-web/src/components/stress/HousePriceStage.tsx (PR #289)
- al-web/src/components/stress/housePriceScene.ts (PR #289)
- al-web/src/components/stress/LtvExposureChart.tsx (PR #289)
- al-web/src/components/stress/DownturnResultsTable.tsx (PR #289)
- al-web/src/services/stressService.ts (PR #289)
- al-web/src/routes.tsx and al-web/src/components/PortalHeader.tsx (PR #289)
- .github/workflows/portal.yml and al-web/src/services/stressService.ts (PR #288, deployment URL correction)

## How it was tested

PR #289 has two commits: 84aee32 (26 Nov) and the review commit 47fe7d7 (27 Nov), which added the exposure chart and the separate request and display timings. After the review commit, npm test passed 1,169 tests in 62 files, the build (including TypeScript) passed and betterleaks found no leaks (PR body); the PR's "Web tests" CI run on 47fe7d7 passed the same 1,169 tests in 62 files ([run 45916400453](https://github.com/CS3-Agentic-Lender/agentic-lender/actions/runs/45916400453)). A controlled-clock integration test records a 280 ms request, 0 ms from response to the chart update and 8 ms to the 3D scene update. Nic's approval (27 Nov) confirmed that the test fails when the scene update is delayed by 1.5 seconds.

See test-case.pdf for the browser, automated and Not run results by criterion.

## Limits and known issues

No real al-ai downturn calculation has been run through the page; the browser preview used sample responses. The timing figures come from an automated test, not a live browser measurement. LTV is indicative and model based, not a verified valuation.

## Evidence

The linked PR descriptions, reviews and CI runs, and end-of-sprint main at b0d97c2.
