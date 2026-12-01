# Test case: AL-347

**Story:** As an underwriter or broker, I land on an Overview that shows my work queue and key figures

**Tested by:** Nikoloz Chilachava  
**Date run:** 25 Nov 2026 (browser check and `npm test` on the PR #285 branch at 89906c3); 26 Nov 2026 (CI on review commit 443474d)  
**Build:** PR #285 branch (89906c3, then 443474d), merged to `main` as a36c7d2 on 26 Nov.

## Preconditions

- Firebase emulators with the seed data. Signed in as Uma (underwriter), then Bob (broker).
- The seeded applications have no `statusHistory`, so history-based figures and the activity feeds have nothing to show on the seed data.

## Steps

| # | Criterion | Steps | Expected | Actual | Result |
|---|---|---|---|---|---|
| 1 | "Every number and row comes from stored data for the signed-in user; nothing is invented." | Compare both Overview pages with the signed-in user's stored data. | Only the user's stored figures and rows. | Browser: Uma saw 1 awaiting decision, 0 AI running, 0 approved this week and 79.6% average LTV across 5 applications; Bob saw 2 active, 1 awaiting AI, 1 approved and 1 unread. Fixture tests cover every figure. The activity feed was empty on the seed data; a browser check with stored history was not run. | Pass (browser and automated); populated activity feed in the browser Not run |
| 2 | "An underwriter sees the underwriter Overview and a broker sees only their own clients' data." | Sign in as Uma, then Bob; check the page and the data scope. | Underwriter Overview for Uma; Bob sees only his own clients. | Both pages checked in the browser on the emulators. Tests cover broker isolation. Every broker query carries `brokerId`. | Pass (browser and automated) |
| 3 | "Each list row opens the right loan file or client." | Follow the links in the decision, attention and activity lists. | The right loan file or client opens. | Browser: Alice Byrne showed in "Needs your decision" (Uma) and "Needs attention" (Bob). Automated list-order and link checks passed. Following the links in the browser, and a populated activity feed, were not run. | Pass (automated); links in the browser Not run |
| 4 | "Loading, empty and error states each render without layout jumps." | Exercise loading, empty and failed queries. | Stable loading, empty and error layout. | PR #285 tests cover these states. Review commit 443474d keeps the broker's attention list loading until the runs and message listeners have answered, so it no longer shows a false empty message. Layout movement was not measured in the browser. | Pass (automated); browser layout check Not run |
| 5 | "Clicking the logo returns to the Overview from any page." | Click the header logo from each role's pages. | The role's Overview opens. | Delivered by AL-349 in PR #287; its automated logo-link checks for each role passed. A browser run over every page was not recorded. | Pass (automated, PR #287); browser Not run |
| 6 | "npm test and npm run build pass, and both pages are checked in the browser on the emulators." | Run `npm test` and `npm run build`; check both pages on the emulators. | Tests and build pass; both pages checked in the browser. | At PR open: 1,053 tests in 56 files passed; `tsc -b`, build and betterleaks clean. CI on 443474d: 1,057 tests in 56 files, build and secret scan green ([run 45733098890](https://github.com/CS3-Agentic-Lender/agentic-lender/actions/runs/45733098890)). Both pages checked on the seeded emulators on 25 Nov. | Pass |

## Automated test run

- PR #285 at open (89906c3): `npm test` passed 1,053 tests in 56 files; `tsc -b`, `npm run build` and betterleaks clean.
- CI on review commit 443474d: "Web tests" passed 1,057 tests in 56 files; "Portal" (`tsc -b && vite build`) and "Secret scan" green.
- New tests: `overview.test.tsx`, `overviewFigures.test.ts` and `overviewService.test.ts`.

## Notes

Merged 26 Nov as a36c7d2. Criterion wording is quoted from the Jira acceptance criteria.

## Checks by page area

The same evidence, grouped by page area.

- **Figures**: Steps: Open the underwriter Overview. Expected: Four role figures. Actual: Browser: 1 awaiting decision / 0 AI running / 0 approved this week / 79.6% average LTV across 5. Result: Pass (browser).

- **Work queue**: Steps: Read "Needs your decision"; follow its link. Expected: AI Deliberated applications, oldest first. Actual: Browser showed Alice Byrne; tests cover order and links. Result: Pass (automated); row seen in the browser, link not followed in the browser.

- **Activity**: Steps: Read "Recent activity". Expected: Newest `statusHistory` move first. Actual: Tests cover this with fixtures. The seed feed was empty. Result: Pass (automated); populated feed in the browser Not run.

- **Broker view**: Steps: Open the broker Overview. Expected: Active, awaiting AI, approved, unread and "Needs attention". Actual: Browser: Bob 2 / 1 / 1 / 1 unread; Alice Byrne under "Needs attention". Result: Pass (browser).

- **Isolation and states**: Steps: Check broker isolation and the loading, empty and error states. Expected: Only own clients; lists wait for their listeners. Actual: Tests cover isolation and states. Review commit 443474d works out the time per snapshot and waits for every listener. Result: Pass (automated).
