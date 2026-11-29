# Sprint 3 retrospective and review

**Team:** Nic (AI, valuation and the AWS deployment), Dumi (database, blockchain and the al-core API), Ibrahima (iOS borrower app), Nikoloz (web portal)  
**Sprint 3:** ended Saturday 28 November 2026  
**Retrospective call:** Saturday 28 November 2026, 21:00, all four of us  
**Jira:** AL-174

This document has three parts: what we agreed as a team on the call, the sprint review (finished and unfinished stories, burnup chart), and each person's own retrospective, unchanged, in the order Nic, Dumi, Ibrahima, Nikoloz.

## 1. Team summary

### What the four of us found in common

- **The live system found faults the tests could not.** Every one of us has an example. Nic: the ECB timeout, Gemini "busy", the missing DTI breakdown and the wrong chain-keys secret. Dumi: Amoy block data and the RPC log-search limit. Ibrahima: the Messages badge for a brand-new borrower and the Gemini timeout on the hosted build. Nikoloz: the rate shock page calling localhost on the live site. All of these only showed up once the app ran on AWS, Polygon Amoy or the simulator.
- **Work arrived in bursts instead of spread through the sprint.** 19 of Nic's 30 PRs merged between 23 and 26 November, 19 of Ibrahima's 20 between 16 and 18 November, and three of Nikoloz's feature PRs (plus a test fix) merged on the last day. That left little time to build on each other's work and to collect evidence.
- **A change to someone else's subsystem went in without its owner's review.** The al-core admin rules merged inside #284 before Dumi saw them. Nic and Dumi both name it, and both already commit to the fix.
- **Reviews kept catching real bugs** before they shipped: an old AI run overwriting a re-run (#278), the closed-application timeline (#280), stale affordability figures after a failed re-run, and listener readiness and loading states in the portal.
- **Evidence and test cases were written late.** Nic wrote his Sprint 3 test cases on 23 November, and Nikoloz's live re-test of AL-30 and the HELOC browser sign-off are still open.

### Sprint 2 team actions: did they happen?

| Sprint 2 action | Result |
|---|---|
| When a PR merges, the next one merges `main` in and re-runs its tests before approval (everyone) | Done. Dumi and Ibrahima both did it (Ibrahima tested #283 with `main` merged in, 1443 passing). |
| Blocking questions at the top of the ticket and in `#dev` the same day (everyone) | Done (Dumi). |
| Post the retro and submission dates on day one (Nic and Dumi) | Done: posted at the start of the sprint. |
| Spread PR delivery through the sprint (Ibrahima, Nic) | Not met by Ibrahima or Nic. |
| Update each test case when its PR merges (Nic) | Not met. |
| One ticket, one branch from `main`, one PR, no stacks (Nikoloz) | Met by Nikoloz. Not met in #284, which covered three tickets. |
| Get the emulator tests running in al-ai CI (Nic, with Dumi) | Not done. Carried forward below. |

### Actions we agreed on the call

Each person proposed these actions in their own part, and on the call on 28 November the team agreed to keep all of them. All 17 are listed here, some shortened, with the owner the team agreed.

| Action | Owner | How we'll know |
|---|---|---|
| Do a full live run (submit, committee, approval, mint) straight after every deploy, not only the health checks. | Nic | Each deploy has a run id and a mint result written down. |
| The person who builds a feature checks it on the deployed site, including its API requests and environment variables. | Everyone | Each story's test case has a live-site row. |
| Rehearse the demo end to end on the live site before 4 January: a borrower applies, the committee runs, the underwriter signs off and a note is minted on Amoy. | Everyone | One full run works with no fixes on the day. |
| Any change to `firestore.rules` or other al-core files goes on its own ticket and PR to Dumi, whoever writes it. | Everyone (agreed by Nic and Dumi, 26 Nov) | No al-core change merges without Dumi's review. |
| Run the hosted rules check (`check-hosted-rules.js`) after every rules deploy. | Dumi | Each deploy has a passing check recorded on its ticket. |
| Check the Figma frames against the tickets at sprint planning. | Ibrahima | No story is added mid-sprint because of something already in Figma. |
| Agree endpoint shapes with the backend owner before starting the client side of a story. | Ibrahima, with Dumi | No client story waits on an undecided endpoint. |
| Add a retry or a longer timeout to the committee's cloud LLM calls. | Nic, with Ibrahima | A slow Gemini reply no longer fails a run. |
| Take the AL-27 three-month rate limit to the team: fix the code or reword the criterion. | Nic | A ticket exists, and the code and the criterion agree before 20 Dec. |
| Get al-ai's CI to start the Firestore emulator so `test_auto_start` runs there. | Nic, with Dumi | The al-ai CI run includes those tests. |
| Record full-suite and single-file test results separately, and investigate tests that time out under load. | Nikoloz | Test cases say which kind of run each result is. |
| Run `./deploy/al down` at the end of the sprint and `up` again for demo week. | Nic | AL-223 criterion 6 is met. |
| Run the hosted build early in the sprint, not only in the last week. | Ibrahima | The first hosted run is in the sprint's first week. |
| Test every acceptance criterion before a story counts as finished. | Everyone (proposed by Nikoloz) | No Done story has a criterion still marked Not run. |
| Collect screenshots, test results and other evidence during the sprint, not at the end. | Everyone (proposed by Nikoloz) | Each story's evidence is in its folder before its PR merges. |
| Avoid deleting Jira tickets; if one is replaced, link the old ticket to the new one. | Everyone (proposed by Nikoloz) | No work is lost from the board between sprints. |
| Check your own work more thoroughly before asking for a review. | Everyone (proposed by Nikoloz) | Fewer avoidable fix commits after the first review. |

## 2. Sprint review

### Finished stories

Taken from each person's part. Every ticket listed here is Done in Jira. The infrastructure fix PRs #259 to #265 had no ticket of their own.

| Owner | Work Done |
|---|---|
| Nic | AL-337 admin portal (#284), AL-223 shared AWS infrastructure and AL-180 al-ai on AWS (the deployment), the seven infrastructure fix PRs (#259 to #265) |
| Dumi | AL-183 contracts on Polygon Amoy with a note minted from AWS, AL-331 Amoy RPC fixes, AL-334 brokers cannot read AI calls, AL-330 request-id logging, AL-72 Stripe fee intent and webhook, AL-323 Stripe fee key fix, AL-322 Stripe settings in the Docker stack, AL-73 support requests endpoint, AL-74 reviews endpoint, AL-68 rate shock, AL-69 house price downturn, AL-181 hosted Firebase project, AL-321 live check of the hosted rules, AL-212 al-core Docker image for AWS, AL-324 service account file in the container, AL-284 auditTxHash recovery, AL-316 seed verified emails, AL-329 SCHEMA failure reasons (all 18 listed with PRs in dumi/sprint-3-summary.md) |
| Ibrahima | AL-44 fast-track fee, AL-45 support request, AL-46 rate and review, AL-310 message sender, AL-311 verify email, AL-313 tab bar, AL-184 demo build on the live backend |
| Nikoloz | AL-333 3D loan file (#280), AL-347 overview pages (#285), AL-348 rate shock redesign (#286), AL-349 loan file and affordability (#287), AL-40 affordability bands (#292), AL-41 / AL-163 house price fall page (#289), AL-30 committee re-run (#290), AL-196 / AL-213 HELOC review (#141, #190, #206, merged before Sprint 3 and closed in Sprint 3) |

### Unfinished or still open

| Item | Owner | State |
|---|---|---|
| AL-335: the Messages badge does not appear for a brand-new borrower's first message | Ibrahima | Found 24 Nov, open |
| AL-317: the 500-character review limit counts emoji differently in the app and al-core | Ibrahima | Open |
| AL-30: live re-test of criteria 1 to 4 | Nikoloz | Code merged and Done; live re-test still to do |
| AL-196 / AL-213: HELOC browser sign-off | Nikoloz | Needs a HELOC application that is not already approved |
| AL-27: three-month rate limit | Nic | The code and the criterion still disagree |
| al-ai CI emulator tests | Nic, with Dumi | Not started |
| AL-223 criterion 6: `./deploy/al down` at the end of the sprint, `up` again for demo week | Nic | Ticket Done; the down/up step is still to happen |

### Burnup chart

Our Jira space is team-managed, so it offers a burnup report rather than a burndown. It shows the same thing from the other side: completed work rising towards the scope line.

![Sprint 3 burnup report from Jira, story points, 16 to 28 November 2026](burnup.png)

What the chart shows, read from the Jira report:

- **Scope:** the sprint started with 31 story points on 16 November. It rose to about 47 around 26 November, when stories added during the sprint were pointed.
- **Completed:** about 7 points were done by 18 November. The line then stayed flat until about 24 November, and most of the work was completed between 24 and 28 November. Completed work met the scope line on the last day.
- **What it tells us:** the flat stretch and the late climb confirm the first theme above, that work bunched at the end of the sprint. It is part of why we agreed to run the live system straight after each deploy and to rehearse the demo well before 4 January, rather than leaving both checks to the end.

<div style="page-break-before: always"></div>

# Sprint 3 retrospective: Nic (AI, valuation and the AWS deployment)

## Check on my Sprint 2 actions

1. **Update each test case when its PR merges:** not really. I wrote my Sprint 3 test cases up on 23 Nov, near the end of the sprint, same as last time.
2. **Decide the AL-27 three-month rate limit with the team:** didn't happen. I never made a ticket for it, so the code and the criterion still disagree.
3. **Open connection PRs earlier:** no. #278 (saving the model estimate and DTI breakdown) merged on 23 Nov and the admin portal (#284) on 25 Nov.
4. **Get the emulator tests running in CI:** not done. Only the al-core workflow starts the Firestore emulator. The al-ai one doesn't, so the `test_auto_start` tests still don't run in CI.

## What went well

- The app has been live on AWS since 23 Nov. The portal is at `https://agentic-lender.com` and the API at `https://api.agentic-lender.com`. It's all Terraform and anyone on the team can run it with `./deploy/al up`, `deploy`, `status` and `down` without knowing Terraform.
- I practised the Terraform on Floci (an AWS emulator that runs locally) before running it on the real account. Floci couldn't do the Amplify portal or the budget action, so those two only ran on the real account.
- Taking it down and bringing it back up is quick. On 23 Nov `down` took 4 min 12 s and `up` took 3 min 22 s, and both health checks answered 200 after.
- On 23 Nov I went through the infrastructure for security and cost problems and fixed seven in their own small PRs (#259 to #265):
  - the WAF was storing live Firebase tokens in its samples
  - the budget had no action, so it could only send emails
  - the image build ran as the admin deploy role
  - al-ai ran as root
  - old images could be deleted before the demo
  - a missing settings file could wipe the alarm emails
  - `./deploy/al` didn't show the old and new values before asking.
- The first loan note was minted from AWS on 23 Nov (token 2 on Polygon Amoy). The affordability agent ran on Bedrock and the other agents on Groq and Gemini.
- I merged 30 PRs between 16 and 26 Nov and reviewed 41 of the team's PRs that merged in that time.
- Seamus asked for an admin page. I agreed what it would do with Dumi and Nikoloz before building it and it went in as AL-337.

## What did not go well

- The first live runs found five faults the tests hadn't:
  - the committee timed out waiting on a slow first reply from the ECB
  - it gave up when Gemini answered "busy" three times
  - a failed run had no way to re-run
  - the committee never saved the model estimate or the DTI breakdown
  - the chain-keys secret held the wallet address instead of its private key.
  
  The missing DTI breakdown only showed up when Dumi's first mint from AWS was refused.
- #284 went in under AL-337 with the al-core rules change inside it. We'd agreed AL-338 and AL-339 would be their own PRs to Dumi, so he only got to review the core side after it merged. He said the code was fine but it's his directory and he should have seen it first.
- #284 also carried the smoother loading (AL-343) and the live committee progress (AL-344), so one PR covered three tickets.
- My work bunched up at the end again. 19 of my 30 PRs merged between 23 and 26 Nov, which left the others little time to build on them.
- #220 went on a `feature/` branch when it should have been a `fix/` one.

## What I learned

- Tests passing isn't the same as it working live. A real application taken from submit to mint on the deployed app is a test of its own, and it should happen straight after the first deploy, not at the end.
- AWS budgets only send emails. To actually stop anything you have to attach an action yourself, so `./deploy/al down` is still the real off switch.
- If a change touches someone else's directory it gets its own PR to them, even when they've already agreed to the work.

## Actions for the rest of the project (final code 20 Dec, demo 4 Jan)

| Action | Owner | How we'll know |
|---|---|---|
| Run `./deploy/al down` at the end of the sprint and `up` again for demo week. | Me | AL-223 criterion 6 is met. |
| Any change to `firestore.rules` or other al-core files goes on its own ticket and PR to Dumi. | Me | Dumi reviews every al-core change before it merges. |
| Take the AL-27 three-month rate limit to the team: fix the code or reword the criterion. | Me | A ticket exists and the code and the criterion agree before 20 Dec. |
| Do a full live run (submit, committee, approval, mint) after every deploy, not just the health checks. | Me | Each deploy has a run id and a mint result written down. |
| Get al-ai's CI to start the Firestore emulator so `test_auto_start` runs there. | Me, with Dumi | The al-ai CI run includes the `test_auto_start` tests. |

<div style="page-break-before: always"></div>

# Sprint 3 retrospective: Dumi (database, blockchain and the al-core API)

## What went well

- Both contracts are on Polygon Amoy and verified, and a loan note has been minted from the live AWS deployment, not only from my laptop (AL-183). The audit hash went on the registry first, then the note was minted, which is the order the design asked for.
- Running against the real testnet found two faults the tests could not: Amoy blocks carry extra data that web3.py rejects by default, and the public RPC refuses log searches over more than 10,000 blocks. I fixed both (AL-331) with a windowed search, and tests that copy the RPC's limit.
- The order of deploys was planned. The rule that stops brokers reading the AI calls (AL-334) was deployed only after the portal stopped asking for them (#280), so nobody saw a permission error. A live check of 96 requests against the hosted rules passed afterwards.
- A 500 error can now be traced: every request writes one log line with its request id (AL-330), so the id a user sees can be found in the AWS logs.
- The Stripe webhook was tested end to end on AWS and returned 200 (AL-72).

## What did not go well

- I pasted wallet keys into Slack once. I deleted the messages and replaced the minter wallet the same day, and from then on secrets went only by one-time Bitwarden Sends. Nothing was lost, since they were testnet wallets, but it should not have happened.
- The first mint from AWS failed with "no rate yet", because al-ai never wrote the rate the mint reads. This only showed in the live run, and needed a fix on Nic's side before the mint could work.
- Two of my pull request descriptions (#255, #256) named other tickets' keys, which our rules forbid, because Jira can close the wrong ticket. I caught and removed them, but they should not have been written.
- The admin work for al-core (the staff API and the admin rules) merged inside a web pull request (#284) with no core review, although we had agreed it would come to me as its own pull requests. I reviewed it after it merged: the code was sound, but a rules change should never merge unseen by the person who owns the rules.
- Getting test POL took longer than it should have. Most faucets wanted mainnet funds, and only the official Polygon faucet worked.

## What I learned

- **A testnet is not a local chain.** Real RPC limits and block formats only show up against the real network, so a live run belongs early in the ticket, not at the end.
- **Plan the deploy order when a rules change and a UI change depend on each other.** Deploying the rules first would have broken the broker's screen.
- **Secrets need a channel of their own,** decided before they are needed, not when someone asks for them.

## Sprint 2 actions: did they happen?

| Action | Result |
|---|---|
| Merge `main` in and re-run the tests before approving the next PR | Done: the next PR merged `main` in and re-ran its tests before approval |
| Put the blocking questions at the top of the ticket and ask in `#dev` the same day | Done: blocking questions went at the top of the ticket and into `#dev` the same day |
| Post the retro and submission dates on day one | Done: the dates were posted at the start of the sprint |
| Contracts on a public testnet (AL-183), al-core image ready for AWS (AL-212) | Done: both contracts verified on Amoy, al-core running on AWS, and a note minted from it |

## Actions for after Sprint 3

| Action | Owner | How we'll know |
|---|---|---|
| Any change to `firestore.rules` goes in its own pull request with a core review, whoever writes it. | Everyone (agreed with Nic, 26 Nov) | No rules change merges without my review. |
| Run the live check of the hosted rules (`check-hosted-rules.js`) after every rules deploy. | Me | Each deploy has a passing check recorded on its ticket. |
| Rehearse the demo end to end on the live site before 4 January: a borrower applies, the committee runs, the underwriter signs off and a note is minted on Amoy. | Everyone | One full run works with no fixes on the day. |

<div style="page-break-before: always"></div>

# Sprint 3 retrospective: Ibrahima (iOS borrower app)

## Check on my Sprint 2 actions

| Action | What happened |
|---|---|
| Spread PR delivery evenly through the sprint. | Not met. 19 of my 20 Sprint 3 PRs were opened and merged between 16 and 18 November. |
| Read the parent story's latest criteria before starting a subtask. | Met. Each Sprint 3 story was built against its own criteria, and each test case checks them row by row. |
| Before approving an older branch, merge the latest `main` into it and re-run the tests. | Met. I tested #283 with `main` merged in (1443 passing) before approving it. |
| Complete AL-310: show who sent each message. | Done (#208, 16 Nov). |

## What went well

- **The whole demo journey ran on the live backend.** On 23 November the demo build on the simulator went all the way through against the hosted Firebase project, the API on AWS and Polygon Amoy: Google sign-in, profile, broker choice, submit, the fast-track fee, the AI committee, the underwriter's decision and the loan note minted as token #3. The status screen followed every step live. That closed AL-184.
- **Stripe worked on AWS, not only locally.** The fast-track fee (AL-44) was paid in Stripe's sandbox on the hosted build, and the app showed the receipt only after al-core's webhook on AWS had marked the fee paid, as the criteria ask. The app holds only the publishable test key.
- **My reviews caught real bugs before they shipped.** On #278 I spotted that an old AI run could overwrite a re-run's results, which Nic fixed in #283 with a Firestore transaction. On #280 I found that a closed application's timeline was wrong, and the fix went in with a test over every status.
- **All six of my Sprint 3 stories are Done:** AL-44, 45, 46, 310, 311 and 313, each with a test case. The unit tests are at 786 passing on `main`, and the 8 end-to-end UI tests pass on the local stack.

## What did not go well

- **Some bugs were found late, at test or review time instead of while building.** The Messages badge doesn't appear for a brand-new borrower's first message (AL-335): I only found it in the AL-313 simulator run on 24 November. The 500-character review limit counts emoji differently in the app and al-core (AL-317), which came up in review.
- **A story was added mid-sprint.** AL-313 (the tab bar) was added on 16 November because 54 Figma frames showed a tab bar that no ticket covered. It was the right call, but it changed the sprint after it started.
- **The demo run hit a Gemini timeout.** The first committee run on the hosted build failed at the strategist step, and the demo journey had to wait for Nic to re-run it.
- **I waited on other subsystems before I could test end to end.** The support form (AL-45) and reviews (AL-46) waited on Dumi's endpoints, and the demo build (AL-184) was blocked until the hosted project and the API on AWS were up.

## What I learned

- **Running the real app finds what the unit tests miss.** The badge bug passed every unit test and only showed on the simulator with a brand-new borrower.
- **The designs and the backlog need to match.** If a frame shows something, a ticket should cover it before the sprint starts.
- **The hosted stack behaves differently from the local one.** Timeouts and slow cloud calls only showed up on the live backend, late in the sprint.

## Actions for the next sprint

| Action | Owner | How we'll know |
|---|---|---|
| Check the Figma frames against the tickets at sprint planning, so every screen in the designs has a ticket. | Me | No story is added mid-sprint because of something already in Figma. |
| Run the hosted build early in the sprint, not only in the last week. | Me | The first hosted run is in the sprint's first week. |
| Ask Nic for a retry or a longer timeout on the committee's cloud LLM calls. | Me, with Nic | A slow Gemini reply no longer fails a run. |
| Agree the endpoint shapes with the backend owner before starting the iOS side of a story. | Me, with Dumi | No iOS story waits on an endpoint whose shape is still undecided. |

<div style="page-break-before: always"></div>

# Sprint 3 Retrospective: Nikoloz (Web Portal)

**Evidence last updated:** 28 November 2026  
**Main commit:** `006edb0`

## What went well

Overall, I think Sprint 3 went well in terms of the amount of work completed on the web portal. A lot of functionality was added, and we also improved some of the existing features based on feedback during code reviews.

- Fixed the audit pack download functionality in PR #231 so that the file URL is properly revoked after the download is triggered.
- Fixed subscription timing issues affecting the loan file and client file tests in PR #232.
- Updated the underwriter queue so that fast-track applications are displayed first in PR #233.
- Implemented the rate shock page with affordability results in PR #266 and later redesigned it with 3D visualisations in PR #286. The backend functionality was already implemented in PR #250.
- Added production API URL validation and updated the AWS Amplify build documentation in PR #268.
- Completed the 3D loan file in PR #280. This included the voting agent pillars, Market & Macro observer, policy gate and a chain view using stored hashes. Keyboard accessibility and text alternatives were also included. This PR had 792 passing tests recorded and was approved by Ibrahima and Nic.
- Completed the underwriter and broker overview pages in PR #285. Both dashboards were checked using emulator data to make sure the displayed figures matched the sample applications.
- Improved the loan file layout and affordability figures in PR #287. Empty valuation sections now collapse, and repayment, DTI, stressed DTI, surplus and policy breaches are displayed using the stored figures rather than recalculated values.
- Fixed the production rate shock API issue in PR #288. The fix was merged on 27 November and verified on the live website, with requests now going to the API gateway instead of localhost.
- Completed the house price fall page for AL-163 in PR #289, which was merged on 28 November. This included a 3D portfolio view, a 2D exposure chart, before and after LTV figures and accessibility improvements. The recorded full test suite passed all 1,169 tests.
- Enabled underwriters to re-run failed committee runs in PR #290, which was merged on 28 November. The implementation included loading states, error handling and protection against duplicate requests.
- Completed the before and after affordability bands chart for AL-40 in PR #292. This was merged on 28 November, with 1,103 passing tests recorded and an accessibility table for screen-reader users.
- The HELOC review and its subtask were marked as Done on 26 November. All five acceptance criteria were reported as met on main, although the final browser sign-off still needs to be tested.

Code reviews were also useful throughout this sprint. A number of issues were identified that could have been missed during development, including incorrect timeline behaviour, stale affordability figures after failed re-runs, listener readiness and loading state issues. These were addressed in the relevant PRs.

By the end of the sprint, all the Jira stories covered in my review were marked as Done. The remaining PRs were also merged, which was a good improvement compared to where we were on 26 November.

## What did not go well

Although we completed a good amount of work, there were still some issues during the sprint that could have been handled better.

- AL-191 was deleted from Jira, which resulted in PR #279 being closed and replaced by AL-333 and PR #280. This created unnecessary confusion when tracking the completed work.
- The live rate shock page was attempting to connect to localhost because the `VITE_AI_BASE_URL` environment variable was missing from `portal.yml`. Although this was eventually fixed and verified live through PR #288, it was something that could have been identified earlier through production testing.
- The house price fall page and committee re-run functionality were only merged on 28 November. This left less time for final acceptance testing and collecting submission evidence.
- Some admin and broker-client tests timed out when running the entire test suite on the laptop, even though they passed when run individually. This made it difficult to get consistent local test results.
- Some PRs required additional changes after the initial review. For example, PR #286 reached 1,054 passing tests after the review fixes were completed. PRs #285 and #287 also required further changes.
- The HELOC browser sign-off could not be completed because the seeded HELOC application was already approved.
- Although AL-30 was marked as Done in Jira and PR #290 was merged, the live retest of acceptance criteria 1 to 4 still needs to be completed.
- Some submission evidence was completed quite late in the sprint. This reduced the amount of time available to review everything before the submission deadline.

Most of these issues were resolved before the end of the sprint, but I think better planning and earlier testing would have reduced some of the pressure towards the deadline.

## What I learned

One of the biggest things I took away from this sprint is that just because something works locally does not necessarily mean it will work in production. The rate shock issue was a good example of this. The feature was implemented, but a missing environment variable caused problems on the live website. Going forward, I think we need to spend more time checking the actual deployed application rather than relying entirely on local tests.

I also learned that there is a difference between a test passing individually and the entire test suite passing. Some tests timed out when running everything together, so it is important to be clear about which tests were actually completed successfully rather than just reporting that everything passed.

The code reviews also showed me the importance of considering different scenarios when implementing a feature. It is not enough to only test what happens when everything works correctly. We also need to consider failed requests, loading states, outdated data and how the application behaves when something goes wrong.

Another area we still need to improve is following up on unfinished work from previous sprints. AL-30 is an example of this, as some of its original Sprint 2 test steps still need to be completed. Having a merged PR does not always mean that every acceptance criterion has been fully tested.

## Actions for the next sprint

There are a few things I would like us to improve going into the next sprint.

- **Production testing:** The person responsible for implementing a feature should also check that it works on the deployed website, including checking API requests and environment variables.
- **Testing consistency:** Record full-suite and individual test results separately. Investigate tests that regularly time out instead of treating an individual pass as proof that the full suite passes.
- **Acceptance criteria:** Make sure all acceptance criteria are tested before considering a story fully completed.
- **Submission evidence:** Collect screenshots, test results and other evidence throughout the sprint rather than leaving everything until the end.
- **Jira management:** Avoid deleting existing tickets when possible. If a ticket needs to be replaced, clearly link the original ticket to the replacement so that the work remains easy to track.
- **Code reviews:** Carry out more thorough checks before requesting a review to reduce the number of avoidable fixes afterwards.

These are improvements I would suggest discussing with the team before agreeing on the final actions for the next sprint.

## Sprint Review: Finished and Unfinished Stories

### Completed development work

| Story / Subtask | Description | Pull Request | Jira Status |
|---|---|---|---|
| AL-333 | 3D loan file | #280 | Done |
| AL-347 | Underwriter and broker overview pages | #285 | Done |
| AL-348 | Rate shock page redesign | #286 | Done |
| AL-349 | Loan file and affordability improvements | #287 | Done |
| AL-196 | HELOC application review | #141, #190, #206 (merged before Sprint 3; reviewed and closed in Sprint 3) | Done |
| AL-213 | HELOC web integration | #141, #190, #206 (merged before Sprint 3; reviewed and closed in Sprint 3) | Done |
| AL-40 | Rate shock and affordability bands | #266, #286, #292 | Done |
| AL-41 | House price downturn simulation | #256 (backend, Dumi), #289 (AL-163) | Done |
| AL-163 | House price downturn web page | #289 | Done |
| AL-30 | Committee functionality and re-run | #290 (re-run implementation) | Done |

PR #288 was a separate production API fix supporting the rate shock functionality.

AL-191 and PR #279 are not counted separately because they were replaced by AL-333 and PR #280. AL-163 and AL-213 are listed for implementation coverage and should not be counted as additional completed stories.

All the Jira statuses listed above were confirmed on 28 November 2026.

### Outstanding acceptance testing

Although the development work has been merged and the relevant Jira stories are marked as Done, there are still some manual testing checks outstanding.

| Story | Remaining testing |
|---|---|
| AL-30 | Complete the live retest of acceptance criteria 1 to 4. |
| AL-196 / AL-213 | Complete the HELOC browser sign-off using an application that has not already been approved. |

These are outstanding testing and evidence requirements rather than unfinished development work. There are no unmerged implementation PRs among the stories covered in this review.

## Burnup chart (my own work)

From my own work, a noticeable amount of development was completed towards the end of the sprint, with PRs #289, #290 and #292 all being merged on 28 November. This shows why we should aim to complete reviews and acceptance testing earlier, rather than having several features finalised close to the submission deadline.

## Overall Reflection

I think Sprint 3 was productive, particularly in terms of the improvements made to the web portal. We added a good amount of functionality and improved the overall usability of the application. The feedback received during code reviews also helped improve the quality of the features we delivered.

However, I think we could have managed testing, deployment checks and submission evidence better. Some issues were only identified towards the end of the sprint, which created additional work that could potentially have been avoided.

For the next sprint, I would like us to focus not only on completing features but also on making sure they are properly tested, documented and working in production before we consider them finished.
