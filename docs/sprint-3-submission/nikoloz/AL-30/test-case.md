# Test case: AL-30

## Sprint 3 update

**Tested by:** Nikoloz Chilachava  
**Sources:** criteria review on main at ebcfa88 on 26 Nov (AL-30 Jira status comment, 26 Nov); PR #290 tests and CI on fcc5c96 (26 Nov), merged 28 Nov as 5ab2d30; Sprint 2 browser runs of 10 and 15 Nov below.

No browser run against a real committee run was made in Sprint 3. The 26 Nov review found criteria 1 to 3 met in the code on main; for criteria 2 to 4 a check on a real run is still needed.

Still standing from Sprint 2: the 15 Nov browser Pass for criterion 1 on main at f41a283, where every stored field for the three voting agents matched `ai_runs/run-app-approved`. It was run on the console before the 23 Nov redesign (PR #280), so it is not counted as a Sprint 3 result.

| # | Criterion | Steps | Expected | Actual | Result |
|---|---|---|---|---|---|
| 1 | "For an application's latest committee run, the console shows each agent's vote (Approve / Conditionally Approve / Decline), rating, concerns, conditions and report, with the provider and model that produced it." | Open the latest run as an underwriter; inspect each voting agent. | All named stored fields appear for each agent. | 26 Nov review of main ebcfa88: all named fields and the prompt version are shown for each voting agent. 15 Nov browser Pass on seeded data (Sprint 2 record below). | Not run in Sprint 3 (Sprint 2 browser Pass) |
| 2 | "The three votes sit side by side with an 'agents disagree' marker when they differ; the Market & Macro report shows its outlook and source links but no vote." | Compare votes and open a real Market & Macro report. | Side-by-side votes, disagreement marker, outlook and source links; no Macro vote. | 26 Nov review of main ebcfa88: votes side by side on the committee stage with "Votes disagree"; Market & Macro shows its outlook and dated source links from its logged call, and no vote. The 15 Nov seed had no stored sources (Fail). Real-run check not done. | Not run |
| 3 | "The strategist's memo shows under its fixed headings, with its original and effective recommendation and any condition the policy gate added." | Read a real strategist memo and policy gate. | Fixed headings, original/effective recommendation and added conditions. | 26 Nov review of main ebcfa88: memo under its stored headings, original and effective recommendation, and the policy gate's changes and conditions. The seeded memo has no headings (Fail on 15 Nov); a hand-made memo in the real format was checked in the browser on the fix branch (PR #207). Real-run check not done. | Not run |
| 4 | "'View calls' lists every logged AI call for the run (time, agent, model, outcome); a failed run shows the failed step and reason with a 'Re-run' button." | Open "View calls" and a failed run; select "Re-run". | Every logged call, failure step and reason, and a working re-run. | "View calls" and the failure details were seen in the browser on 15 Nov; "Re-run" was then disabled (Fail). PR #290 (merged 28 Nov) enables it: its tests cover underwriter-only access, one call per double click, the pending state and each error; Nic's review (26 Nov) checked the request and responses against al-ai. A browser re-run on a real failed run was not done. | Not run in the browser (automated tests pass) |
| 5 | "A broker sees the console only for their own clients' applications." | Compare the original criterion with the agreed access rule. | The 23 Nov team decision applies: the committee shows only to underwriters (read-only to admins); a broker sees the decision, not the committee. | Changed by the team on 23 Nov (team-decision comment on AL-333, 23 Nov; AL-30 status comment, 26 Nov). On main the loan file renders the console only for an underwriter or admin, and a PR #280 test checks that a broker never gets it. The AL-333 test case records a 26 Nov browser check as the seeded broker: no committee tabs or votes. The 15 Nov own-client broker Pass tested the earlier rule. | Changed by team decision |

PR #290: 74 tests pass in the two touched files. Locally the full suite passed 1127 of 1133 in both runs; five failing files passed alone after load timeouts, and the sign-out alert test on /broker also failed on untouched main (fixed separately in PR #291 on 28 Nov). The PR's CI run on fcc5c96 passed 1133 of 1133 in 59 files ([run 45898340879](https://github.com/CS3-Agentic-Lender/agentic-lender/actions/runs/45898340879)). The hosted CORS preflight to the re-run route returned 200 with POST allowed; this is not a completed committee run. tsc -b, build and betterleaks clean.

Jira shows AL-30 resolved on 27 Nov; PR #290 merged on 28 Nov.

## Sprint 2 record

The steps and outcomes below are the Sprint 2 record. The Actual result column summarises the original notes. Step 5 tested the broker rule that applied before the 23 Nov team decision.

**Story:** As an underwriter, I read each agent's reasoning trail and the committee's consensus

**Tested by:** Nikoloz Chilachava  
**Date run:** 10 Nov 2026  
**Build:** `feature/AL-156-deliberation-console` at commit `32029c4` (PR #195, then open; merged 12 Nov)  
**Re-run:** 15 Nov 2026 on `main` at `f41a283` (after #195 merged on 12 Nov), emulators started from main's seed.

## Preconditions

- Firebase emulators started with the seed data from main's al-core (`firebase emulators:start --project demo-al --import=./seed-data` in `al-core`), and the portal running (`npm run dev` in `al-web`). Seeded logins use the demo password from `al-core/scripts/seed.js`.
- Signed in as ciara@test.com (broker), whose client Ben Walsh owns the HELOC application `app-approved`, which has a seeded committee run `run-app-approved`.

## Steps

| # | Criterion | Steps | Expected result | Automated check | Actual result | Result |
|---|---|---|---|---|---|---|
| 1 | 1 | Open the loan file for `app-approved` and open the Committee section. | Each voting agent shows its vote, rating, concerns, conditions and report, with the provider and model that produced it. | CommitteeConsole.test.tsx, committeeService.test.ts | Stored fields matched seeded run. | Pass |
| 2 | 2 | Look at the three votes and the Market & Macro report. | The three votes sit side by side with a disagreement marker when they differ. Market & Macro shows its outlook and source links, and no vote. | CommitteeConsole.test.tsx | Disagreement shown; sources not stored. | Fail |
| 3 | 3 | Read the strategist's credit memo. | The memo shows under its fixed headings, with the original and effective recommendation and any condition the policy gate added. | CommitteeConsole.test.tsx | Seeded memo lacked headings. | Fail |
| 4 | 4 | Open "View calls". Then open a failed run. | Every logged AI call for the run is listed (time, agent, model, outcome). A failed run shows the failed step and reason with a "Re-run" button. | CommitteeConsole.test.tsx, committeeService.test.ts | Calls/failure shown; Re-run disabled. | Fail |
| 5 | 5 | As ciara@test.com, open the console on her own client's application, then try an application of another broker's client. | The console shows for her own client only. | committeeService.test.ts, loan-file.test.tsx | Own client allowed; other broker refused. | Pass |

## Automated test run

al-web Vitest on `feature/AL-156-deliberation-console` at `32029c4`, 10 Nov 2026: **454 passed, 0 failed**. The build (`npm run build`: `tsc -b` then `vite build`) passed.

## Notes

- The run shown: `run-app-approved`, status Complete, started 26/9/2026 10:00, finished 10:06.
- Step 1: seen in the browser: Affordability voted Approve, rating strong, provider ollama, model qwen3.5:9b. Valuation voted Conditionally Approve, rating adequate, concern "There is no asking price, so the value rests on the model estimate alone.", provider mistral, model mistral-small-4. Strategist voted Approve, rating and concerns "Not applicable to the strategist", provider gemini. Re-run on 15 Nov on `main`: for each of the three voting agents the screen showed the vote, rating, concerns, conditions ("None recorded" where the stored list is empty), report, provider, model and prompt version, and every value matched the stored run document `ai_runs/run-app-approved` read from the emulator. The seeded reports are still placeholder text ("Seeded affordability report for app-approved."), so this checks that the stored fields are shown, not what a real report reads like.
- Step 2: "Votes disagree" showed, and Market & Macro showed "Context only. Market & Macro does not vote." Fail: the screen says "Macro sources are not stored." because the backend does not store the source links yet.
- Step 3: the original recommendation (Approve) and the effective one (Conditionally Approve) showed, and the credit memo showed. Fail: the memo does not show under its fixed headings. The seeded memo is placeholder text. Correction on 15 Nov to what I wrote here on 10 Nov (that the backend does not store the headings): a real run does store them. al-ai writes the memo as one text with six `## heading` lines, and the portal on `main` prints that text as it is, so the headings would show as plain lines; the seeded memo has no headings at all. The portal part is fixed on the branch `feature/AL-156-credit-memo-headings` (commit `a1db6e7`, merged in PR #207 on 15 Nov), checked in the browser against a memo in that format added to the emulator by hand: the six headings showed in order with their text. Fixed on `main` by PR #207; a check on a real run is still needed (criterion 3 in the Sprint 3 table above).
- Step 4: "View calls" listed four calls with provider and model: affordability 1200 ms, valuation 1650 ms, market 2100 ms, strategist 2550 ms. Re-run on 15 Nov on `main`: on `app-deliberated` the list showed the four calls with agent, call id, provider, model, latency, time and the call output. No failed run is seeded (all five seeded runs are complete), so I added one by hand to the emulator for `app-applied` (status failed, step `valuation_agent`, a made-up reason) and removed it afterwards. The Committee section showed "Run status: Failed", "Failed step: valuation_agent" and the reason. Fail: the "Re-run" button is there but disabled, with "Re-running is not available yet.", because the re-run endpoint was not built in al-ai at the time. Fixed since: the re-run endpoint exists and the working button merged in PR #290 on 28 Nov; the live re-test is still to do (criterion 4 above).
- Step 5: the console showed for Ciara's own client. Run on 15 Nov on `main`. In the portal, Ciara opened `app-approved` (her client Ben) and the Committee section and "View calls" showed. Opening `app-funded` and `app-deliberated` (Bob's client Alice) by URL gave "Application not available", with no Committee section, and the underwriter URL sent her to "Not allowed". The check does not rest on the screen: reading through Firestore with Ciara's token, `ai_runs/run-app-approved` and its four `ai_calls` came back, while `ai_runs/run-app-funded`, `ai_runs/run-app-deliberated`, their calls and the applications themselves were refused by the rules (403, also when the query asked for `brokerId` broker1). The same held the other way round: Bob was refused `ai_runs/run-app-approved`. With no token the read was refused too.
- No console errors during the run.
