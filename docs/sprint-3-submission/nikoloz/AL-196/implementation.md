# AL-196: As an underwriter, I review a HELOC application with its combined LTV and collateral value

## What was built

The pipeline queue shows each application's loan type and has an All / Mortgage / HELOC filter. A HELOC loan file's collateral panel shows the indicative estimated value, the existing balance, the requested credit limit, the combined LTV against the 80% cap, and the stored surveyor and lender-exception conditions, with no asking-price comparison. The DTI breakdown, committee, sign-off, mint and audit pack are the same components as for a mortgage. The funded Loan note card shows "Loan type: HELOC". In Sprint 3 the whole loan file, HELOC panels included, was restyled in PR #280.

## Pull requests: web portal

| PR | Title | Merged | Sprint | By |
|---|---|---|---|---|
| [#141](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/141) | AL-213 Show the loan type in the queue and the HELOC collateral in the loan file | 2026-10-30 (113e7ed) | Sprint 2 | Nikoloz |
| [#190](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/190) | AL-213 Show the stored HELOC policy conditions and drop the asking price row | 2026-11-12 (c4b50da) | Sprint 2 | Nikoloz |
| [#206](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/206) | AL-213 Show the loan type on the funded loan note | 2026-11-15 (19ae889) | Sprint 2 | Nikoloz |
| [#280](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/280) | AL-333 Restyle the loan file with the 3D committee and blockchain stages | 2026-11-23 (3efeea3) | Sprint 3 | Nikoloz |

## Main files changed

- al-web/src/pages/shared/LoanFilePage.tsx
- al-web/src/components/lending/HelocCollateral.tsx
- al-web/src/components/lending/LoanNotePanel.tsx

## How it was tested

PR #206: npm test passed 721 tests in the branch run and 96 in a fresh focused run of the panel and loan file; npm run build passed with the Vite bundle-size warning; betterleaks clean. On 17 Nov the HELOC was minted in the browser on main at 3718b76, which contains PR #206: the Loan note card showed "Loan type: HELOC" (AL-213 Jira comment, 17 Nov). No test-suite count was recorded for that browser check.

See test-case.pdf for the browser, automated and Not run results by criterion.

## Limits and known issues

Signing off a HELOC has not been run in the browser, because the seed's only HELOC is already Underwriter Approved; it uses the same panel and endpoint as a mortgage. The committee content still needs checking on a real run (see the AL-30 test case).

## Evidence

The linked PR descriptions, the AL-213 and AL-196 Jira comments of 17 and 26 Nov, and end-of-sprint main at b0d97c2.
