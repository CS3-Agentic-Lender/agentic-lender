# Test case: AL-41

**Story:** As an underwriter, I simulate a house price downturn and see the change in portfolio LTVs

**Tested by:** Nikoloz Chilachava
**Runs:** PR #289 emulator browser preview with sample responses (recorded by 26 Nov, before the review commit); PR #289 tests after review commit 47fe7d7 and its CI run (27 Nov).
**Build:** PR #289 merged into main on 28 Nov (2978b1c); end-of-sprint main b0d97c2.

## Preconditions

- Sign in as an underwriter and open "House prices" (/underwriter/stress/house-prices).
- The browser preview used the Firebase emulators and sample downturn responses, not a real al-ai run.

## Steps

| # | Criterion | Steps | Expected | Actual | Result |
|---|---|---|---|---|---|
| 1 | "A slider sets a price fall from 0% to 40% in steps of 5, and the chart updates within 1 second of receiving a successful backend result." | Move the 0-40% slider in steps of 5 and time rendering after success. | Valid range and step; chart updates within 1 second after success. | PR #289 tests cover the slider, presets, keyboard, boundaries and reset. A controlled-clock integration test records a 280 ms request, 0 ms from response to the chart update and 8 ms to the 3D scene update; Nic's approval (27 Nov) confirmed it fails when the scene update is delayed by 1.5 seconds. The sample preview at -10% showed the expected figures. A live browser timing and a real API run were not done. | Partly (automated timing evidence; live run Not run) |
| 2 | "The chart shows the count and total loan amount above 80% and above 90% LTV, before and after the fall." | Read counts and loan amounts above 80% and 90% before and after the fall. | Both counts and total loan amounts at both thresholds, before and after. | Sample preview: 4 tested, above 80% 3 -> 3, above 90% 1 -> 2, EUR 370,000 above 90% after. On main the "Above 80%" and "Above 90%" tiles show the count before -> after with the loan amounts before -> after underneath, and "Loan amount above 90% after" has its own tile. The "LTV exposure, before and after" chart draws the counts only. Tests check the counts and the amount above 90% after; the before and after amount lines are not checked by a test or recorded in the browser. | Partly |
| 3 | "A table lists the loans that cross 90% LTV, each linking to its loan file." | Read "Loans crossing 90%" and follow each loan-file link. | Crossing loans listed with correct loan-file links. | PR #289 sample preview showed LN-1003 at 90.00% -> 100.00% with a link. Tests cover the crossing links and the exact 80% and 90% boundaries. | Pass (sample preview and automated); real API Not run |

## Automated test run

PR #289, after review commit 47fe7d7 (27 Nov): npm test passed 1,169 tests in 62 files; npm run build (including TypeScript) passed; staged and branch-range betterleaks scans found no leaks (PR body). The "Web tests" CI run on 47fe7d7 passed 1,169 tests in 62 files ([run 45916400453](https://github.com/CS3-Agentic-Lender/agentic-lender/actions/runs/45916400453)). Three new regression tests cover the backend totals without WebGL, the chart while loading or after a failure, request versus display timing, repeat calculations and late scene start-up. Nic's first review (26 Nov) recorded 1162 tests passing on 84aee32.

## Notes

PR #289 merged on 28 Nov, after the live URL correction in PR #288 (27 Nov). No hosted or real al-ai calculation has been recorded. LTV is indicative and model based, not a verified valuation.

Criterion wording is quoted from the Jira acceptance criteria.

## Earlier grouped checks

Earlier checks, grouped by area rather than by criterion. The criterion table above is the result.

- **Results**: Steps: Open /underwriter/stress/house-prices; choose -10%. Expected: Show tested count, threshold counts and exposure. Actual: PR #289 sample preview: 4 tested; above 80% 3 to 3; above 90% 1 to 2; EUR 370,000 above 90% after. Recorded result: Pass (sample preview).

- **Controls**: Steps: Use slider, presets 0/-10/-20/-30/-40 and reset. Expected: Allow 0-40% in steps of 5; reset to -10%. Actual: PR #289 records slider, preset, keyboard, boundary and reset tests. Recorded result: Pass (automated).

- **Crossing loans**: Steps: Read Loans crossing 90%; open its link. Expected: List loans moving from at most 90% to above 90%. Actual: Sample preview: LN-1003 at 90.00% to 100.00% with a link. Tests cover links and exact 80%/90% boundaries. Recorded result: Pass (preview and automated).

- **Fallback**: Steps: Read stage/table; remove WebGL. Expected: After-fall LTV towers; controls and tables remain; show indicative-value warning. Actual: PR #289 records no-WebGL and tower-click tests. Separate manual fallback run: Not run. Recorded result: Pass (automated); manual fallback Not run.

- **States**: Steps: Use loading, failed, empty and 403 responses; delay an old reply. Expected: Show correct state; ignore stale replies. Actual: PR #289 records automated state coverage. Separate real-service failure run: Not run. Recorded result: Pass (automated); real-service check Not run.

- **Real API**: Steps: Send a real downturn request and repeat hosted after merge. Expected: Use POST /ai/portfolio/downturn and display its figures. Actual: Not run. The browser preview used sample results. PR #289 merged on 28 Nov and the shared live URL fix #288 on 27 Nov; no hosted run has been recorded. Recorded result: Not run.
