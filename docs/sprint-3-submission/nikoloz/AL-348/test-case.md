# Test case: AL-348

**Story:** As an underwriter, I run the rate shock on a redesigned page with a 3D view of the portfolio

**Tested by:** Nikoloz Chilachava (recorded evidence)  
**Browser checks:** 26 Nov 2026, on main at ebcfa88 (PR #286 merged).  
**Later change:** PR #288 (merged 27 Nov, 45106f2) changed only where the live page sends its request; see "Hosted call" below.

## Preconditions

- Open merged rate shock as an underwriter.
- PR #286 browser preview used sample responses on emulators.

## Steps

| # | Criterion | Steps | Expected | Actual | Result |
|---|---|---|---|---|---|
| 1 | "All figures come from the rate-shock response; nothing is invented." | Compare tiles, towers and table against the rate-shock response. | Every displayed figure comes from the response. | PR #286 sample-response browser preview and scene-figure tests passed; towers/labels checked. Review 712a559 preserves true capped DTI. Separate review-fix browser re-test remains Not run. | Pass |
| 2 | "The slider, presets and buttons work by keyboard with visible focus." | Use keyboard on slider, presets, Reset, Recalculate and retry; inspect focus. | All controls keyboard usable with visible retained focus. | Main uses native slider/buttons and focus-visible styling; review 712a559 retains focus. PR evidence covers controls but does not record a complete manual keyboard/focus run. 26 Nov browser check on main ebcfa88 (sample results, see Notes): Tab from the page heading reached the slider; ArrowRight moved it 200 to 225 bps, End to 300, Home to 100, and the page ran the new value once the slider stopped ("Showing +100 bps."). Tab reached +100, +200, +300, Recalculate and Reset in that order; Enter and Space ran the presets, Enter ran Recalculate and Reset (back to +200). With a failed result, Tab reached Try again and Enter re-ran it; focus then moved to Recalculate. Every focused control matched :focus-visible with a 3px light-brass outline on the dark panel. Evidence: evidence/1-keyboard-focus-visible.png shows the focus outline on the "+300" preset; the towers had not been drawn when this frame was captured, so the image evidences focus only. | Pass |
| 3 | "Text is at least 16px for body copy with 4.5:1 contrast; reduced motion turns animation off." | Measure body text and contrast; enable reduced motion. | At least 16px, 4.5:1 contrast, animation disabled. | Implementation contains text-base and reduced-motion handling. 26 Nov browser check on main ebcfa88: a script measured every visible text node on the page (109) at 1280px and 375px. Smallest font 16px. Lowest contrast 6.49:1 at 375px; at 1280px, where the control panel sits over the dark stage, the lowest enabled control text is 7.16:1 and the disabled-looking Reset is 5.40:1 (measured against the stage colour behind the panel). Reduced motion: the OS setting was not changed; instead `matchMedia('(prefers-reduced-motion: reduce)')` was made to match before the page opened. With normal motion the scene's frame requests kept rising (1, 37, 45, 55); with reduced motion they stopped at 36 once the towers were drawn at full height (32, 36, 36, 36). CSS animations under the real OS setting were not checked. Evidence: evidence/2-reduced-motion-towers-static.png. | Pass (reduced motion emulated in the page, not via the OS setting) |
| 4 | "It works at 375px wide with no horizontal scroll." | Open the rate-shock page at 375px and check horizontal overflow. | No horizontal scrolling. | 26 Nov browser check on main ebcfa88 at 375 x 812 (Chromium phone emulation): `document.documentElement.scrollWidth` stayed 375 at five scroll positions from top to bottom; no element inside the page runs past the right edge outside a scroll container; the slider, presets, Recalculate and Reset all sit within the width. Real phone not checked. Evidence: evidence/3-phone-375-no-horizontal-scroll.png. | Pass (Chromium, phone emulation) |
| 5 | "Loading, error and no-WebGL states render without breaking the controls." | Exercise loading, failed/empty result, absent WebGL and lost context. | Controls remain usable and states render. | PR #286 automated controls, empty-stage, failure, no-WebGL and lost-context checks passed; scene freeing/tower selection also tested. No successful hosted re-test recorded. 26 Nov browser check on main ebcfa88 (sample results; the sample service was made slow or to fail on purpose): while +100 bps was loading, the panel showed "Calculating +100 bps…" and kept the previous towers on the stage; Recalculate was marked unavailable (aria-disabled) until the run finished. Reset stayed available, because +100 is not the default: Reset is marked unavailable only at the default +200. The slider and presets still worked (choosing +300 mid-load ran +300). A preset or slider run updates the figures in place; the skeleton covers the figures only on the first load, Recalculate and Try again, which `al-web/src/rate-shock.test.tsx` on main checks ("shows a skeleton while +200 bps runs on opening", "covers the figures with the skeleton while Recalculate runs", "updates the figures in place for a slider run, without the skeleton"). A failed run showed an alert ("The +100 bps rate shock could not be calculated", last result kept); the error text in the screenshot, "Sample failure for the browser check.", comes from the sample service. The towers dropped and dimmed as designed, all controls stayed enabled and Try again recovered. With WebGL switched off in the page the stage shows "3D view unavailable — figures are in the table below.", the table and tiles still render, the +100 preset still ran, and there were no page errors. Lost context was not exercised in the browser. Evidence: evidence/4-loading-state.png, evidence/5-error-state-try-again.png, evidence/6-no-webgl-fallback.png. | Pass |
| 6 | "npm test and npm run build pass, and the page is checked in the browser." | Review recorded npm test/build and browser preview. | Tests/build pass and page checked in browser. | PR #286: 1048 tests (PR description); after review fix 712a559 the "Web tests" CI run reported 1054 passed ([run 45732873541](https://github.com/CS3-Agentic-Lender/agentic-lender/actions/runs/45732873541)). Unrelated admin test timeouts passed when run alone; tsc/build/leak scan clean. Emulator sample preview checked; review-fix browser re-test Not run. | Pass |

## Automated test run

PR #286: npm test 1048 passed (PR description), then 1054 in the CI run on 712a559 (run 45732873541). Unrelated admin test timeouts passed when run alone. tsc -b, npm run build and betterleaks clean; three.js remains lazy-loaded.

## Notes

Merged 26 Nov, ebcfa88. The page presents the existing rate-shock response.

Rows 2 to 5 include browser checks run on 26 Nov 2026 against main at ebcfa88: Vite dev server, Firebase Auth and Firestore emulators with the seeded data, Chromium (desktop), signed in as the seeded underwriter. al-ai does not run locally, so for these checks the page was fed sample results: in a throwaway copy of main, `StressContext.tsx` returned `shockFixture(bps)` from `components/stress/rateShockFixture` (optionally delayed or made to fail) instead of calling al-ai. The sample uses fixed rates (4.00% to 6.00%) whatever the shock, so figures in these screenshots are sample data, not portfolio results. That copy was deleted afterwards and nothing was committed. The browser window was in the background, so animation frames were sampled only when a screenshot was taken; the frame counts in row 3 come from those sampled frames and show whether the loop was still running, not a continuous frame rate. Screenshots are in `evidence/`. Rows 1 and 6 rely on the checks recorded on PR #286. Criterion wording is quoted from the Jira acceptance criteria.

## Checks by area

These are the checks recorded on PR #286, grouped by area of the page. They support the criterion table above and do not replace it.

- **Controls**: Steps: Read page and docked controls. Expected: Light page, dark stage, slider, presets, Recalculate and Reset. Actual: PR #286 records sample preview; tests cover controls. Recorded result: Pass (preview and automated).

- **Towers**: Steps: Read towers and 40%/50% rings. Expected: After-rise DTI height; retain true labels when capped. Actual: Preview checked tallest-label clearance. Review fix 712a559 keeps true capped DTI and focus. Separate review-fix browser re-test was not recorded. Recorded result: Pass (preview); review-fix browser re-test Not run.

- **Table link**: Steps: Click a tower; read Every application. Expected: Scroll to and mark row; all figures available as text. Actual: PR #286 records click and scene-figure tests. Recorded result: Pass (automated).

- **Fallback**: Steps: Remove WebGL or lose its context. Expected: Controls still work; show table fallback. Actual: RateShockStage.test.tsx covers both states. Recorded result: Pass (automated).

- **States**: Steps: Leave the page; use empty or failed results. Expected: Free scene; show empty/error state. Actual: PR #286 records scene-freeing, empty-stage and failure tests. Recorded result: Pass (automated).

- **Hosted call**: Steps: Run against live API. Expected: Successful authenticated calculation. Actual: Before PR #288 the live page called localhost:5001. PR #288 (merged 27 Nov, 45106f2, after the 26 Nov browser checks) points it at the API gateway; the PR records the gateway answering an unauthenticated request. A successful authenticated calculation on the hosted site has not been recorded. Recorded result: request address fixed by #288; full hosted run Not run.
