# AL-333: As an underwriter, I read a loan file whose committee and loan note are shown as clear 3D views of the stored data

## What was built

The loan file has a 3D committee council and chain inside the Loan note card. Pillars use stored votes; Macro observes. Only this loan's two chain records are highlighted, with stored hashes and valid Amoy links. Text tabs and note details retain the facts without WebGL. Review fix 40813ee preserves the declined outcome in a Closed timeline.

## Pull requests: web portal

| PR | Title | Merged / state | By |
|---|---|---|---|
| [#280](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/280) | AL-333 Restyle the loan file with the 3D committee and blockchain stages | 2026-11-23 (3efeea3) | Nikoloz |

## Main files changed

- al-web/src/pages/shared/LoanFilePage.tsx
- al-web/src/components/lending/CommitteeStage.tsx
- al-web/src/components/lending/ChainStage.tsx
- al-web/src/components/lending/council/councilScene.ts
- al-web/src/components/lending/council/chainScene.ts
- al-web/src/components/lending/StatusTimeline.tsx
- al-web/src/styles.css

## How it was tested

Commands run in al-web for PR #280: npx tsc -b clean; npm test 780 passed in 34 files; npm run build passed; betterleaks clean. After review, Nic's runs on 20864f2 recorded 792 of 792 passing, and Ibrahima and Nic approved. No later full-suite count was recorded.

See test-case.pdf for the browser, sample-preview, automated and Not run results. Sources: the linked PR and its reviews, and main at ebcfa88.

## Limits and known issues

Merged 23 Nov at 23:55, 3efeea3. The 23 Nov team decision supersedes the older broker-access wording in the PR body: the committee is shown to underwriters only. Brokers see the underwriter's decision (timeline and the Decision row), but the committee's recommendation and conditions are not shown to them on a mortgage file, although the team agreed they should be. Both reviewers noted this on PR #280; it was not built in Sprint 3. Since AL-337 (PR #284), admins can also open the loan file read-only: they see the committee but no controls.

A real phone and non-Chromium browsers were not checked. Run locally against the hosted data, the API calls were refused by CORS, as expected. The scene represents stored records, not a new transaction.
