# Test case: AL-349

**Story:** As an underwriter, I read a tighter loan file with no empty boxes and the affordability figures shown

**Tested by:** Nikoloz Chilachava  
**Date run:** 26 Nov 2026 (`npm test` on the rebased PR #287 branch at 5531162, and CI on review commit d65bb1d)  
**Build:** PR #287 branch (5531162, then d65bb1d), merged to `main` as 9a9a18f on 26 Nov.

## Preconditions

- Loan files opened as an underwriter, with and without stored valuation and affordability figures.
- A missing figure stays missing; nothing is filled in.

## Steps

| # | Criterion | Steps | Expected | Actual | Result |
|---|---|---|---|---|---|
| 1 | "No card renders a large empty area when its data is missing." | Open cards with missing data. | No large empty card area. | PR #287's collapsed-card and page tests passed. A browser check of a card with missing data was not run. | Pass (automated); browser Not run |
| 2 | "Empty concerns and conditions show the single line; non-empty lists show as before." | Compare empty and populated concerns and conditions. | One line when empty; lists as before otherwise. | PR #287's test for the single line "No concerns or conditions raised" passed. Non-empty lists keep the existing rendering. A browser check was not run. | Pass (automated); browser Not run |
| 3 | "Run details open and close by keyboard and mouse, and the IDs can be copied." | Toggle "Run details" by keyboard and mouse and copy the stored IDs. | The disclosure works and the IDs copy. | PR #287's disclosure and copy tests passed. A manual keyboard and mouse run was not recorded. | Pass (automated); browser Not run |
| 4 | "Affordability figures come from the stored run; a missing figure says it is not stored." | Read the affordability values and a record with missing fields; check their source. | Values from the stored run; a missing value says "Not stored". | The missing-field and figure tests passed. The run does not store its calculations, so the values come from the underwriting review's `dtiBreakdown` (written by the run's calculations step) and the run's policy-gate breaches, and the screen says so. The literal "from the stored run" wording is therefore only partly met. Review commit d65bb1d shows the figures only when this run's agent result is stored and takes DTI from `dtiBreakdown`; a browser re-test of that fix was not run. | Partly |
| 5 | "The logo returns to the Overview from any page." | Click the logo from each role's pages. | The role's Overview opens. | PR #287's logo-link tests for each role passed; the logo stays plain for other roles. A browser run over every page was not recorded. | Pass (automated); browser Not run |
| 6 | "npm test and npm run build pass, and the loan file is checked in the browser on the emulators." | Run `npm test` and `npm run build`; check the loan file on the emulators. | Tests and build pass, and the loan file is checked in the browser. | At PR open: 1,042 tests in 53 files passed (one first-run timeout passed alone); `tsc -b`, build and betterleaks clean. CI on d65bb1d: 1,046 tests in 53 files, build and secret scan green ([run 45733156363](https://github.com/CS3-Agentic-Lender/agentic-lender/actions/runs/45733156363)). No Sprint 3 browser check on the emulators was recorded, so the loading and review-fix checks were not run in the browser. | Partly |

## Automated test run

- PR #287 at open (5531162): `npm test` passed 1,042 tests in 53 files. One timeout on the first run passed when run alone. `tsc -b`, `npm run build` and betterleaks clean.
- CI on review commit d65bb1d: "Web tests" passed 1,046 tests in 53 files; "Portal" (`tsc -b && vite build`) and "Secret scan" green.

## Notes

Merged 26 Nov as 9a9a18f. Criterion wording is quoted from the Jira acceptance criteria.

## Checks by page area

The same evidence, grouped by page area.

- **Valuation**: Steps: Read a loan file with no stored valuation. Expected: One-line notice; Collateral fills the row. Actual: PR #287's collapsed-card and full-page tests passed. Result: Pass (automated); browser Not run.

- **Empty lists**: Steps: Read an agent with no concerns or conditions. Expected: One "No concerns or conditions raised" line. Actual: PR #287's empty-line test passed. Result: Pass (automated); browser Not run.

- **Run details**: Steps: Open "Run details"; copy an ID. Expected: The disclosure opens and the stored ID copies. Actual: PR #287's disclosure and copy tests passed. Result: Pass (automated); browser Not run.

- **Affordability**: Steps: Read the Affordability tab, also with missing fields. Expected: Repayment, DTI against 40%, stressed DTI against 50%, surplus and breaches; "Not stored" for a missing figure. Actual: PR #287's figure and missing-value tests passed. Review commit d65bb1d fixes the DTI source, the surplus bar and stale figures after a failed re-run. Result: Pass (automated); review-fix browser re-test Not run.

- **Loading**: Steps: Delay the review loading, then fail a re-run. Expected: No layout jump and no stale figures. Actual: The fixes are in d65bb1d; a browser re-test was not run. Result: Not run (browser).

- **Home link**: Steps: Click the header logo as each role. Expected: The broker or underwriter Overview; a plain logo for other roles. Actual: PR #287's logo-link tests passed. Result: Pass (automated); browser Not run.
