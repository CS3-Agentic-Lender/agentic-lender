# AL-348: As an underwriter, I run the rate shock on a redesigned page with a 3D view of the portfolio

## What was built

A light page surrounds one dark 3D stage with docked controls. Towers use after-rise DTI and grow from before values; rings mark 40%/50%. Tiles and Every application retain the numbers. Tower clicks mark rows. Review 712a559 retains true capped DTI and control focus. Separate DTI/surplus charts were dropped by the owner.

## Pull requests: web portal

| PR | Title | Merged / state | By |
|---|---|---|---|
| [#286](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/286) | AL-348 Restyle the rate shock with a 3D view of the portfolio | 2026-11-26 (ebcfa88) | Nikoloz |
| [#288](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/288) | Send the live rate shock to the API gateway instead of localhost | 2026-11-27 (45106f2) | Nikoloz |

## Main files changed

- al-web/src/pages/underwriter/RateShockPage.tsx
- al-web/src/components/stress/RateShockStage.tsx
- al-web/src/components/stress/rateShockScene.ts
- al-web/src/components/stress/rateShockFigures.ts
- al-web/src/components/stress/ShockResultsTable.tsx
- al-web/src/styles.css
- #288 (merged 27 Nov): .github/workflows/portal.yml and al-web/src/services/stressService.ts (deployment URL correction).

## How it was tested

Commands run in al-web for PR #286: npm test 1048 passed (PR description); after review fix 712a559 the PR's "Web tests" CI run reported 1054 passed ([run 45732873541](https://github.com/CS3-Agentic-Lender/agentic-lender/actions/runs/45732873541)). Unrelated admin test timeouts passed when run alone. tsc -b, npm run build and betterleaks clean; three.js remains lazy-loaded.

See test-case.pdf for the browser (26 Nov, ebcfa88), sample-preview, automated and Not run results. Sources: the linked PRs and main at ebcfa88.

## Limits and known issues

Merged 26 Nov, ebcfa88. The page presents the existing rate-shock response.

Before PR #288 the live page called localhost:5001. PR #288 (merged 27 Nov, 45106f2) points the live page at the API gateway. A full authenticated calculation on the hosted site has not been recorded.
