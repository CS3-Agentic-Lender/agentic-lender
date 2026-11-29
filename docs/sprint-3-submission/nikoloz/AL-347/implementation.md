# AL-347: As an underwriter or broker, I land on an Overview that shows my work queue and key figures

## What was built

Both Overview pages replace the "Feature placeholder" card. Underwriters see four figures (awaiting decision, AI running, approved this week, average indicative LTV), the oldest applications waiting for their decision, and recent status activity. Brokers see active, awaiting AI, approved and unread figures, the applications that need their attention, and their own clients' status changes. Every broker query carries `where('brokerId', '==', uid)`. Review commit 443474d, answering Nic's review, works out the time afresh for each snapshot and keeps the attention list loading until every listener has answered.

## Pull requests: web portal

| PR | Title | Merged / state | By |
|---|---|---|---|
| [#285](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/285) | AL-347 Add the underwriter and broker overview pages | 2026-11-26 (a36c7d2) | Nikoloz |

## Main files changed

- al-web/src/pages/underwriter/UnderwriterOverview.tsx
- al-web/src/pages/broker/BrokerOverview.tsx
- al-web/src/pages/shared/overviewFigures.ts
- al-web/src/components/overview/StatusActivity.tsx
- al-web/src/context/OverviewContext.tsx
- al-web/src/services/overviewService.ts
- al-web/src/services/clientsService.ts
- al-web/src/hooks/useThreads.ts

## How it was tested

- PR #285 at open (89906c3, 25 Nov): `npm test` passed 1,053 tests in 56 files; `tsc -b`, `npm run build` and betterleaks were clean. Both Overview pages were checked in the browser on the Firebase emulators with the seed data.
- After review commit 443474d (26 Nov), the PR's CI passed: "Web tests" 1,057 tests in 56 files ([run 45733098890](https://github.com/CS3-Agentic-Lender/agentic-lender/actions/runs/45733098890)), the "Portal" build (`tsc -b && vite build`) and "Secret scan".

See test-case.pdf for the result of each criterion, including the checks that were not run.

## Limits and known issues

Merged 26 Nov as a36c7d2. The seeded applications have no `statusHistory`, so on the seed data "Approved this week" stays at 0 and both activity feeds are empty.

## Evidence

PR #285's description, Nic's review and the CI runs on 443474d. File paths are as on `main` at b0d97c2, the end of the sprint.
