# Test case: AL-196

## Sprint 3 update

**Tested by:** Nikoloz Chilachava
**Sources:** browser check on main at 3718b76 on 17 Nov (AL-213 Jira comment, 17 Nov); criteria review on main at ebcfa88 on 26 Nov (AL-196 and AL-213 Jira comments, 26 Nov); Sprint 2 browser runs of 29 Oct, 10 Nov and 15 Nov below.

On 17 Nov the remaining criterion 5 gap was re-checked in the browser on main at 3718b76, which contains PR #206, with the emulators from main's seed, the al-core API from main and a fresh local Hardhat chain. As the underwriter, the seeded HELOC `app-approved` was minted from the portal: the header turned Funded, the Loan note card showed "Loan type: HELOC" with token id 1 on the local Hardhat chain, and the audit pack section appeared. The 26 Nov criteria review on main found all five criteria met in the code, and the story and its web subtask were set Done that day. Signing off a HELOC in the browser remains untested, because the seeded HELOC was already Underwriter Approved.

| # | Criterion | Steps | Expected | Actual | Result |
|---|---|---|---|---|---|
| 1 | "The pipeline queue shows the loan type and can be filtered by it." | Open the pipeline and filter by HELOC. | Loan type column and working type filter. | Browser, 29 Oct: all 7 applications showed a type; the HELOC filter showed 1 of 7. The 26 Nov review found the Type column and filter on main. No Sprint 3 browser run. | Pass (Sprint 2 browser run) |
| 2 | "A HELOC loan file shows the estimated value (indicative), the existing balance, the requested limit, combined LTV and the 80% cap, and no asking price comparison." | Read a HELOC collateral panel. | Indicative estimated value, balance, limit, combined LTV, 80% cap; no asking-price comparison. | Browser, 10 Nov: €415,000 indicative estimate, €180,000 balance, €60,000 limit, combined LTV 57.8% against the 80% cap; no asking-price row. The 26 Nov review found the same on main. No Sprint 3 browser run. | Pass (Sprint 2 browser run) |
| 3 | "The DTI breakdown and the AI deliberation console work the same as for a mortgage." | Read the HELOC DTI and the committee as an underwriter. | Same DTI and deliberation components as a mortgage. | Browser, 10 Nov: DTI 20.1% and 21%, and the same committee console as a mortgage. The 26 Nov review found the same components on main. The committee content still needs a check on a real run (AL-30 test case). | Pass (Sprint 2 browser run) |
| 4 | "A cap breach shows the 'requires lender exception review' condition clearly." | Inspect a stored CLTV_CAP breach. | "Requires lender exception review" displayed clearly. | Browser, 10 Nov, with `CLTV_CAP` added by hand in the emulator: the condition showed. The 26 Nov review found main also keeps the surveyor condition. | Pass (Sprint 2 browser run) |
| 5 | "Sign-off, mint and the audit pack work as for a mortgage and show the loan type." | Sign off a HELOC, mint and download its audit pack; inspect the loan type. | Mortgage-equivalent flow and HELOC type shown. | Browser, 17 Nov on main at 3718b76: minted the seeded HELOC; the Loan note card showed "Loan type: HELOC" and the audit pack section appeared. The audit pack download (`loan_type` `heloc`, `verified` true) was checked on the fix branch on 15 Nov. A HELOC sign-off was not run in the browser because the seeded HELOC was already approved. PR #206: 721 suite tests, 96 focused, build and leak scan passed. | Partly |

PR #206 (merged 15 Nov) supplies the loan type row: 721 tests passed in the branch run, a fresh focused run passed 96, npm run build passed and betterleaks was clean. No test-suite count was recorded for the 17 Nov browser check.

The step 5 Fail in the Sprint 2 record below is superseded by the 17 Nov check above. Sprint 3 changed the loan file layout (PR #280), so a new low-fidelity wireframe is supplied.

## Sprint 2 record

The steps and outcomes below are the Sprint 2 record. The Actual result column summarises the original notes.

**Story:** As an underwriter, I review a HELOC application with its combined LTV and collateral value

**Tested by:** Nikoloz Chilachava  
**Date run:** 29 Oct 2026 (step 1) and 10 Nov 2026 (steps 2 to 5)  
**Build:** step 1 on the HELOC queue and collateral work merged into `main` on 30 Oct 2026 (PR #141); steps 2 to 5 on `feature/AL-213-heloc-policy-conditions` at commit `d5acc93` (PR #190, merged on 12 Nov)  
**Re-run:** 15 Nov 2026 (step 5) with `main` at `f41a283` for the emulators and the al-core API, and a local Hardhat node.

## Preconditions

- Firebase emulators started with the seed data from main's al-core (`firebase emulators:start --project demo-al --import=./seed-data` in `al-core`), and the portal running (`npm run dev` in `al-web`). Seeded logins use the demo password from `al-core/scripts/seed.js`.
- For step 5: the al-core API running locally against the emulators, and a local Hardhat node with the contracts deployed (`npm run deploy:local` in `al-core/chain`).
- Signed in as uma@test.com (underwriter). The seeded HELOC is `app-approved` (Ben Walsh, broker ciara@test.com).

## Steps

| # | Criterion | Steps | Expected result | Automated check | Actual result | Result |
|---|---|---|---|---|---|---|
| 1 | 1 | Open the pipeline queue and set the loan type filter to HELOC. | Every row shows its loan type, and the filter shows only HELOC applications. | pipeline-queue.test.tsx | 7 types shown; HELOC filter 1 of 7. | Pass |
| 2 | 2 | Open the loan file for `app-approved`. | The estimated value (indicative), the existing balance, the requested limit, combined LTV and the 80% cap, and no asking price comparison. | HelocCollateral.test.tsx, loan-file.test.tsx | CLTV 57.8%, 80% cap, no asking price. | Pass |
| 3 | 3 | On the same file, read the DTI breakdown and the Committee section. | Both work the same as for a mortgage. | loan-file.test.tsx, CommitteeConsole.test.tsx | DTI 20.1%/21%; shared committee. | Pass |
| 4 | 4 | Add `CLTV_CAP` to the review's stored breaches in the Emulator UI and reload. | The "requires lender exception review" condition shows clearly. | HelocCollateral.test.tsx | CLTV_CAP warning after emulator edit. | Pass |
| 5 | 5 | Sign off, mint and download the audit pack for the HELOC. | They work as for a mortgage and show the loan type. | SignOffPanel.test.tsx, loan-file.test.tsx, AuditPackActions.test.tsx, auditExports.test.ts | Mint/export worked; type row missing on main; sign-off not run. | Fail |

## Automated test run

al-web Vitest on `feature/AL-213-heloc-policy-conditions` at `d5acc93`, 10 Nov 2026: **494 passed, 0 failed**. The build (`npm run build`: `tsc -b` then `vite build`) passed.

## Notes

- Step 1: all 7 seeded applications showed a loan type, and the HELOC filter showed 1 of 7 (29 Oct).
- Step 2: estimated value €415,000 labelled "indicative estimate of a 2024 asking price, not a valuation", existing balance €180,000, credit limit €60,000, combined LTV 57.8% against the 80% cap. No asking price row. Conditions listed "Requires an independent surveyor's valuation (HELOC)".
- Step 3: the DTI breakdown showed 20.1% and 21%. The Committee section showed the HELOC's run with the same console as a mortgage; the console's own gaps are in the AL-30 test case.
- Step 4: with `CLTV_CAP` added by hand, "Requires lender exception review: the combined LTV is above the 80% cap (CLTV_CAP)." showed in the conditions.
- Step 5: the mint and the audit pack worked on this HELOC (AL-37 and AL-38 test cases in the Sprint 2 submission: token id 2, and the CSV holds `loan_type` `heloc`). Sign-off uses the same panel as a mortgage; `app-approved` is already Underwriter Approved in the seed, so sign-off was not run on a HELOC in the browser. Fail: the Loan note card does not show the loan type yet.
- Step 5, re-run on 15 Nov, before the fix merged: a fail on `main`, where the Loan note card has no loan type row for any loan (the panel never had one, so mortgages are missing it too). The fix is on the branch `feature/AL-213-loan-note-loan-type` (commit `82444c1`): the card gets a "Loan type" row filled from the application's stored `loanType`, the same value the mint puts on the note. On that branch I minted `app-approved` on a local chain and the card showed "Loan type: HELOC" with token id 1; the seeded mortgages `app-funded` and `app-closed` showed "Loan type: Mortgage"; and the audit pack for the HELOC came back with `loan_type` `heloc` and `verified` true. al-web Vitest on the branch: 721 passed, 0 failed, and the build passed. The fix merged in PR #206 on 15 Nov, so the Loan type row is on `main`. The HELOC sign-off in the browser is still not run (see the Sprint 3 table).
- The emulator edits were made by hand. Re-import the seed data to reset them.
