# Sprint 3 summary: Dumi (database, blockchain and the al-core API)

The full page, with screenshots, is [Sprint 3 summary - Dumi](https://alprojectcs3.atlassian.net/wiki/spaces/AL/pages/56360961) in Confluence. I own no Sprint 3 Story, so there is no wireframe or test case here: my work was the backend subtasks under Ibrahima's and Nikoloz's stories, and Tasks and Bugs of my own.

## Tickets finished

All 18 are Done in Jira, with their PRs merged into `main`.

| Ticket | What | Parent | PR |
|---|---|---|---|
| [AL-73](https://alprojectcs3.atlassian.net/browse/AL-73) | Support requests endpoint (`POST /core/support-requests`) | AL-45 | [#216](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/216) |
| [AL-74](https://alprojectcs3.atlassian.net/browse/AL-74) | Reviews endpoint (`PUT /core/reviews/me`) | AL-46 | [#218](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/218) |
| [AL-316](https://alprojectcs3.atlassian.net/browse/AL-316) | Seed: Alice's email verified, Ben's not (for the iOS verify-email banner) | Task | [#225](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/225) |
| [AL-212](https://alprojectcs3.atlassian.net/browse/AL-212) | al-core Docker image ready for AWS (non-root, health check, settings table) | Task | [#226](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/226) |
| [AL-284](https://alprojectcs3.atlassian.net/browse/AL-284) | Fill in `auditTxHash` when the audit hash was already on the registry | Task | [#227](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/227) |
| [AL-72](https://alprojectcs3.atlassian.net/browse/AL-72) | Stripe fee intent endpoint and signed webhook that marks the fee paid | AL-44 | [#222](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/222) |
| [AL-181](https://alprojectcs3.atlassian.net/browse/AL-181) | Hosted Firebase project `agentic-lender-a0f1c` and its five demo accounts | Task | [#235](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/235) |
| [AL-321](https://alprojectcs3.atlassian.net/browse/AL-321) | Check the deployed Firestore rules with real sign-ins on the hosted project | Task | [#239](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/239) |
| [AL-322](https://alprojectcs3.atlassian.net/browse/AL-322) | Pass the Stripe settings into the al-core container in the local Docker stack | Task | [#240](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/240) |
| [AL-323](https://alprojectcs3.atlassian.net/browse/AL-323) | Bug: the fee idempotency key had no environment, so shared-sandbox developers got each other's paid intents | Bug | [#246](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/246) |
| [AL-324](https://alprojectcs3.atlassian.net/browse/AL-324) | The container writes the Firebase service account secret to a file at start | Task | [#248](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/248) |
| [AL-68](https://alprojectcs3.atlassian.net/browse/AL-68) | Rate shock over the active portfolio, inside al-ai as agreed with Nic | AL-40 | [#250](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/250) |
| [AL-69](https://alprojectcs3.atlassian.net/browse/AL-69) | House price downturn over the active portfolio, inside al-ai as agreed with Nic | AL-41 | [#256](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/256) |
| [AL-329](https://alprojectcs3.atlassian.net/browse/AL-329) | SCHEMA.md: the `interrupted` failure reason and the stale-run rerun | Task | [#255](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/255) |
| [AL-183](https://alprojectcs3.atlassian.net/browse/AL-183) | Contracts deployed and verified on Polygon Amoy, and a note minted from al-core on AWS | Task | [#258](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/258) |
| [AL-330](https://alprojectcs3.atlassian.net/browse/AL-330) | Bug: a 500's request id had no log line; al-core now logs one JSON line per request | Bug | [#271](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/271) |
| [AL-331](https://alprojectcs3.atlassian.net/browse/AL-331) | Bug: past chain event lookups failed on Amoy; they now search in 10,000-block windows | Bug | [#273](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/273) |
| [AL-334](https://alprojectcs3.atlassian.net/browse/AL-334) | Firestore rules: only underwriters can read `ai_calls` | Task | [#282](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/282) |

## Fixes without a ticket

- [#293](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/293): the hosted admin test expected a Unix path and failed on Windows. Open, waiting for Nic's review.

## What I built

This sprint I finished the backend pieces the iOS app and the portal needed to go live, and put the blockchain on a public testnet.

- **Borrower features for Ibra's screens.** Support requests (AL-73) and app reviews (AL-74). Both validate on the server, and the borrower's id always comes from the token, so nobody can write as someone else.
- **The EUR 150 fast-track fee with Stripe (AL-72).** al-core creates a Stripe payment intent, and only Stripe's signed webhook can mark the fee paid. I tested it against the real Stripe sandbox, not just a fake. When Ibra found that developers sharing the sandbox were being handed each other's paid intents, I fixed the idempotency key (AL-323).
- **Getting al-core ready for AWS.** The Docker image (AL-212), the Firebase service account written to a file at start-up (AL-324), and a request log so an error's id can be found in CloudWatch (AL-330, from Nic's security pass).
- **The hosted Firebase project (AL-181).** Firestore in Belgium so the data stays in the EU, the five demo accounts created by a script, and the deployed rules checked with real signed-in requests (AL-321).
- **Two stress tests for underwriters, inside al-ai.** A rate shock of +100 to +300 basis points (AL-68), and a house price fall of 0 to 40% showing which loans end up above 80% and 90% LTV (AL-69).
- **The contracts on Polygon Amoy (AL-183).** LoanNote and AuditRegistry are deployed and source-verified on Polygonscan, and al-core on AWS has minted a real loan note and written its audit hash there.

## Evidence it works

- **On chain (AL-183):** LoanNote [0x12df…EFD4](https://amoy.polygonscan.com/address/0x12df1c6F6457F337190791527667B8BA4EACEFD4#code) and AuditRegistry [0x0AA9…f3C7](https://amoy.polygonscan.com/address/0x0AA97a061607DF09e1acC208dEf71D7d2D5af3C7#code), both verified. From AWS, Ben's application, approved by Uma on the live portal: [audit hash](https://amoy.polygonscan.com/tx/0x206a0931372d150332db803d8e26f2b5dd55dc5808ed1e7759b20779a5abf192) then [mint, token 2](https://amoy.polygonscan.com/tx/0x8ff90bdec4dffca38bc6867c90009630f46f7822f140c4ae0ed8da0d6ff38a0e). Read back from the contract: EUR 270,000.00, 352 basis points, 360 months, active.
- **Stripe (AL-72, AL-323):** a real sandbox run: the intent is EUR 150.00, the test card payment's webhook marks the fee paid, a declined card leaves it unpaid, and a bad or missing signature is 400. The webhook also returned 200 on AWS.
- **Hosted rules (AL-321, AL-334):** a script signs in as Alice, Bob and Uma on the hosted project and checks every read and write against one table of expected answers. 96 of 96 after AL-334, and 112 of 112 on 27 Nov after the admin rules were added.
- **Amoy lookups (AL-331):** live, the old search from block 0 was refused (`exceed maximum block range: 10000`); the new one found the audit write in 0.2 s and the mint in 0.5 s.
- **Stress tests (AL-68, AL-69):** checked by hand on worked examples, plus sweep tests over every 80% and 90% boundary after Nic's review found two rounding problems.
- **Test suites on `main`:** al-core pytest 981 passed, 8 skipped; Jest 593 passed with the Windows fix (rules, seed and hosted probes under the emulator); Hardhat 47 passing.

## Reviews I did

- al-core and al-ai on Fargate (#253, #257), Nic's seven security fixes (#259 to #265), the ECB timeout (#269) and the committee run log (#270).
- An after-the-fact review of the al-core part of #284 (the admin staff API and admin rules), which merged without a core review: the code was sound, and the hosted rules were checked live afterwards.

## What did not get finished, and why

- The house price fall is tested with hand-checked cases and sweeps, but was not run against the seeded emulator.

## Decisions a marker would ask about

- **Why Polygon Amoy and not Arbitrum Sepolia?** Every faucet I tried for either network wanted real mainnet money, except Polygon's own faucet. Amoy was also already the network our config named.
- **Why no personal data on the chain?** The loan note stores only a SHA-256 of the application id and a salted SHA-256 of the borrower's uid. A public chain is public forever.
- **Why two wallets?** The deployer (the bank, admin of the contracts) stays on my laptop with a backup. al-core's wallet can only mint and write hashes, so if the AWS key leaked, it couldn't take over the contracts.
- **Why only Stripe's signed webhook marks the fee paid?** The app could be modified to claim a payment, but Stripe's signature can't be faked.
- **Why test against real services as well as fakes?** Two bugs only showed up for real: the Stripe idempotency key, which the fake ignored, and Polygon's block format, which local Hardhat never produces.
