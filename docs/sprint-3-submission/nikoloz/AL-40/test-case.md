# Test case: AL-40

**Story:** As an underwriter, I apply a +100 to +300 bps rate shock and see how the portfolio holds up

**Tested by:** Nikoloz Chilachava
**Runs:** PR #266 local API browser run and tests (PR merged 24 Nov); PR #286 emulator browser preview with sample responses, and tests (PR merged 26 Nov); PR #292 tests on de7186e and 684b7b5 and CI on 684b7b5 (28 Nov); worked example against the backend function (al-ai as on main at ebcfa88).
**Build:** PR #292 merged into main on 28 Nov (006edb0); end-of-sprint main b0d97c2.

## Preconditions

- Sign in as an underwriter. For the local run, use seeded Firebase emulators and a reachable al-ai.
- Backend: POST /ai/portfolio/rate-shock. The live URL correction (PR #288) merged on 27 Nov.

## Steps

| # | Criterion | Steps | Expected | Actual | Result |
|---|---|---|---|---|---|
| 1 | "A slider sets the shock from +100 to +300 bps in steps of 25; moving it updates the chart within 1 second of receiving a successful backend result." | Move the slider across +100 to +300 bps in 25-bps increments; time the redraw after a successful response. | Valid range and step; chart updates within 1 second of receiving success. | PR #266 tests cover limits, debounce, reset and stale replies. PR #292 review commit 684b7b5 adds a test that the band counts and bar widths change after a second successful answer. Local API run (PR #266) measured 4 applications; +200 gave 41.4% DTI and +300 redrew to 44.2%; the backend answered in 78 ms. Response-to-chart timing was not measured separately, and a browser run of every control was not done. | Partly |
| 2 | "The chart shows how many applications are in each affordability band (comfortable / caution / adverse) before and after the shock." | Compare band totals before and after the rise. | Counts for Comfortable, Caution and Adverse before and after. | PR #292 (merged 28 Nov) adds the "Affordability bands, before and after" chart and a screen-reader table, drawn from the backend's `totals.before` and `totals.after`. Its tests feed totals that differ from the rows, so a count made in the browser would fail; another test checks the chart keeps the last good totals after a failed request. No browser check of the chart was made. | Pass (automated); browser Not run |
| 3 | "A table lists the applications that move into a worse band, with their new repayment and DTI; clicking one opens its loan file." | Read the worse-band rows in "Every application" and follow a loan-file link. | New repayments and DTI; correct loan-file destination. | PR #266 tests cover worse-band ordering and links. On main the table lists all applications, worst band first, with before and after repayment, DTI and bands, and loan-file links. PR #286 tests cover tower selection and table marking. No browser check of the links on the redesigned page was recorded. | Pass (automated); browser Not run on the redesign |
| 4 | "The figures come from the backend rate-shock calculation, and one application's numbers match a hand-checked example." | Compare the backend response with one hand-calculated application. | Displayed values agree with the backend and the hand calculation. | PR #266 local API run, app-deliberated at +200 bps: 4.00% -> 6.00%, EUR 1,265 -> EUR 1,589 a month, DTI 36.2% -> 41.4%. Hand calculation: EUR 1,265.15 -> EUR 1,588.81 and 36.24% -> 41.42%, the same to the cent as al-ai's `rate_shock.run` on the same inputs. The local run used a manually cached 3.9% ECB rate for the application without a stored rate. Full worked example: worked-example.pdf. | Pass |
| 5 | "Only underwriters (bank staff) can open the simulator." | Open the simulator as an underwriter and try as a broker. | Only underwriters can open it. | PR #266 tests cover broker refusal and the 403 response. The underwriter opened it in the PR #266 local API browser run. A broker browser check was not recorded. | Pass (automated; underwriter in the browser); broker browser check Not run |

## Automated test run

PR #266: 33 new tests; npm test passed 756 of 756, then 769 of 769 after merging main; npm run build passed. PR #286: the PR body records 1048 passed; CI on review commit 712a559 passed 1054 in 55 files ([run 45732873541](https://github.com/CS3-Agentic-Lender/agentic-lender/actions/runs/45732873541)). tsc -b, npm run build and betterleaks were clean.

### PR #292

- First commit de7186e: npm test passed 1,103 tests in 58 files, including the two new chart tests; npm run build (including TypeScript) passed; betterleaks found no leaks.
- Review commit 684b7b5 (28 Nov): the "Web tests" CI run passed 1,205 tests in 63 files ([run 46159396153](https://github.com/CS3-Agentic-Lender/agentic-lender/actions/runs/46159396153)). Nikoloz's reply on the PR records 1205 passing, build and betterleaks clean. Nic's approval records 1204 of 1205 in his local run: the one failure was a timeout in `admin-business.test.tsx`, a file the PR does not touch, which passes on its own.
- No browser check of the chart was made.

## Notes

The original local run needed a manually cached ECB mortgage rate of 3.9% after a timeout. The PR #286 redesign removed the band chart; PR #292 restored the before and after affordability bands and merged on 28 Nov. Separate DTI and surplus charts remain removed. PR #288 merged on 27 Nov and the live page now calls the API gateway instead of localhost; a full authenticated hosted calculation has not been recorded.

Jira shows AL-40 resolved on 24 Nov; the band chart was added after review in PR #292, merged 28 Nov.

Criterion wording is quoted from the Jira acceptance criteria.

## Earlier grouped checks

Earlier checks, grouped by area rather than by criterion. The criterion table above is the result.

- **Rate rise**: Steps: Open Stress test; select +200, then +300 bps. Expected: Show returned affordability figures for the selected rise. Actual: PR #266 local API browser run: 4 measured. One loan DTI 36.2% to 41.4% at +200, then 44.2% at +300. Recorded result: Pass (local API run).

- **Controls**: Steps: Use slider, presets, Recalculate and Reset. Expected: Allow +100 to +300 bps; reset to +200; ignore older replies. Actual: PR #266 automated checks cover limits, reset, debounce and stale replies. No separate browser run of every control is recorded. Recorded result: Pass (automated); browser Not run.

- **Results**: Steps: Read the redesigned stage, tiles and Every application. Expected: After-rise DTI towers, 40%/50% rings and accessible figures. Actual: PR #286 emulator browser preview used sample responses. Towers and labels were checked; this was not a live API calculation. Recorded result: Pass (sample preview).

- **States**: Steps: Use failed/empty responses and a broker session. Expected: Show error/empty state; refuse broker access. Actual: PR #266 records an ECB timeout showing an error. Tests cover 403, empty state and broker refusal. Recorded result: Pass (recorded error and automated).

- **Hosted call**: Steps: Run the deployed shock. Expected: Call the API gateway and show a result. Actual: Before PR #288 the live page called localhost:5001. PR #288 merged on 27 Nov and the live page now sends its request to the API gateway. Successful authenticated hosted calculation: Not run. Recorded result: Fixed (fault); full hosted run Not run.
