# AL-41: As an underwriter, I simulate a house price downturn and see the change in portfolio LTVs

## What was built

PR #289 (merged 28 Nov) adds /underwriter/stress/house-prices, 0-40% fall controls in steps of 5, presets, LTV towers with 80%/90% rings, threshold tiles, crossing-loan links and Every application. It calls POST /ai/portfolio/downturn.

## Pull requests: web portal

| PR | Title | Merged / state | By |
|---|---|---|---|
| [#289](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/289) | AL-163 Add the house price fall page with a 3D stage | merged 28 Nov | Nikoloz |
| [#288](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/288) | Send the live rate shock to the API gateway instead of localhost | merged 27 Nov | Nikoloz |

## Main files changed

- al-web/src/pages/underwriter/HousePriceFallPage.tsx (PR #289)
- al-web/src/components/stress/HousePriceStage.tsx (PR #289)
- al-web/src/components/stress/housePriceScene.ts (PR #289)
- al-web/src/components/stress/DownturnResultsTable.tsx (PR #289)
- al-web/src/services/stressService.ts (PR #289)
- al-web/src/routes.tsx (PR #289)
- #288 (merged 27 Nov): .github/workflows/portal.yml and al-web/src/services/stressService.ts (deployment URL correction).

## How it was tested

Recorded commands were run in al-web, not during document preparation. PR #289: 61 new tests; npm test 1159-1161 passed per run. One to three files timed out under load and passed alone. tsc -b, npm run build and betterleaks clean. These were recorded on the PR branch before it merged on 28 Nov.

See test-case.md for individual browser, sample-preview, automated and Not run results.

## Limits and known issues

The portal page merged on 28 Nov (PR #289). Backend Done is not a test of this page. LTV is indicative and model based, not a verified valuation.

## Evidence

The linked PR descriptions, origin/main at ebcfa88, and the merge of #289 on 28 Nov (2978b1c). Test counts are historical evidence, not new submission-preparation runs.
