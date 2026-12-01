# Agentic Lender: Sprint 3 submission

MTU Year 3 Group Project 2026/27. Sprint 3 runs from 16 November to 28 November 2026.
Team: Ibrahima Toure (iOS borrower app), Nikoloz Chilachava (web portal), Nicholas Groenewald (AI, valuation and the AWS deployment, group leader), Solomon Sosanya (database and blockchain).

This folder follows the Sprint 2 zip. Nic puts the final zip together. The app is live at `https://agentic-lender.com`, with the API at `https://api.agentic-lender.com`.

## Deadlines

| When | What |
|---|---|
| Friday 27 November | Sprint work due (sprint goal) |
| Saturday 28 November | Everyone hands in their folder and retro input to Nic |
| Sunday 29 November, 23:59 | Nic uploads the zip to Canvas |

## What is in this zip

| Folder | What it holds |
|---|---|
| `sprint-backlog/` | `Jira.csv`: the 74 issues in Sprint 3 including subtasks, taken from Jira on 28 Nov (key, type, summary, status, assignee, priority, story points, parent, labels, dates). |
| `nic/`, `nikoloz/`, `ibrahima/`, `dumi/` | One folder per team member. The **use case** for each Epic is a PDF at the top of the folder. Each **Story** has its own folder named by its Jira key, with `wireframe.png`, `test-case.pdf` and `implementation.pdf`, plus `design.pdf` where it helps. Nic's two deployment Tasks (AL-180, AL-223) have a test case and an implementation page, and the AWS architecture diagram as their design. Dumi owned no Story this sprint, because his work was backend subtasks under other people's stories and Tasks and Bugs of his own. `dumi/sprint-3-summary.pdf` lists his 18 finished tickets with their PRs and evidence. |
| `retrospective/` | The Sprint 3 retrospective and review: `Sprint-3-retrospective.docx` and the same as a PDF. Each person's retrospective, the actions we agreed, the finished and unfinished stories and the burnup chart. |
| `code/` | The code on `main` at the end of the sprint (`git archive`, then a secret scan). |

## What the submission asks for

For each sprint the brief asks for the sprint deliverable and the sprint documentation. This is where each piece lives:

| Asked for | Where it is |
|---|---|
| Sprint deliverable (viable working product, as agreed in the sprint backlog) | `code/` (the code on `main` at the end of the sprint). Also live at `https://agentic-lender.com` |
| Sprint backlog outlining the features to be implemented | `sprint-backlog/Jira.csv` |
| Use case for each feature (an Epic, made of several stories) | One PDF per Epic at the top of the owner's folder |
| For each story: wireframe | `<person>/<story>/wireframe.png` |
| For each story: test case | `<person>/<story>/test-case.pdf` |
| For each story: design, if appropriate | `<person>/<story>/design.pdf` |
| For each story: implementation | `<person>/<story>/implementation.pdf` (merged PR links) plus the code in `code/` |
| Sprint retrospective and review | `retrospective/` |

## Stories in Sprint 3 (wireframe and test case each)

| Story | Owner | Epic | Status | Folder |
|---|---|---|---|---|
| AL-30 As an underwriter, I read each agent's reasoning trail and the committee's consensus | Nikoloz | AL-7 AI Credit Committee | Done | `nikoloz/AL-30/` |
| AL-40 As an underwriter, I apply a +100 to +300 bps rate shock and see how the portfolio holds up | Nikoloz | AL-10 Stress-Testing Simulator | Done | `nikoloz/AL-40/` |
| AL-41 As an underwriter, I simulate a house price downturn and see the change in portfolio LTVs | Nikoloz | AL-10 Stress-Testing Simulator | Done | `nikoloz/AL-41/` |
| AL-44 As a borrower, I pay a fast-track appraisal fee through Stripe Sandbox | Ibrahima | AL-12 Payments | Done | `ibrahima/AL-44/` |
| AL-45 As a borrower, I submit a support request from the app | Ibrahima | AL-13 Support & Reviews | Done | `ibrahima/AL-45/` |
| AL-46 As a borrower, I rate and review the app | Ibrahima | AL-13 Support & Reviews | Done | `ibrahima/AL-46/` |
| AL-196 As an underwriter, I review a HELOC application with its combined LTV and collateral value | Nikoloz | AL-194 Home equity line of credit (HELOC) | Done | `nikoloz/AL-196/` |
| AL-310 iOS: show who sent each message when the lending officer replies | Ibrahima | AL-11 Messaging | Done | `ibrahima/AL-310/` |
| AL-311 As a borrower, I'm told to verify my email after sign-up and can resend the link | Ibrahima | AL-4 Accounts & Roles | Done | `ibrahima/AL-311/` |
| AL-313 As a borrower, I move around the app with a tab bar (Home, Property, Messages, Profile) | Ibrahima | AL-4 Accounts & Roles | Done | `ibrahima/AL-313/` |
| AL-333 As an underwriter, I read a loan file whose committee and loan note are shown as clear 3D views of the stored data | Nikoloz | AL-7 AI Credit Committee | Done | `nikoloz/AL-333/` |
| AL-337 As an admin, I manage staff accounts and handle the app's reviews and support requests | Nic | AL-336 Administration | Done | `nic/AL-337/` |
| AL-347 As an underwriter or broker, I land on an Overview that shows my work queue and key figures | Nikoloz | AL-4 Accounts & Roles | Done | `nikoloz/AL-347/` |
| AL-348 As an underwriter, I run the rate shock on a redesigned page with a 3D view of the portfolio | Nikoloz | AL-10 Stress-Testing Simulator | Done | `nikoloz/AL-348/` |
| AL-349 As an underwriter, I read a tighter loan file with no empty boxes and the affordability figures shown | Nikoloz | AL-8 Origination Pipeline | Done | `nikoloz/AL-349/` |

The deployment Tasks, both Done: AL-223 Set up the shared AWS infrastructure with Terraform (`nic/AL-223/`) and AL-180 Deploy the al-ai service to AWS (`nic/AL-180/`).

## Use cases (one per Epic)

Same ownership rule as Sprint 2: whoever wrote its Sprint 2 use case, then its Sprint 1 use case, then whoever owns most of the Epic's Sprint 3 stories.

| Epic | Feature | Owner | File |
|---|---|---|---|
| AL-4 | Accounts & Roles | Nikoloz | `nikoloz/AL-4-accounts-and-roles.pdf` |
| AL-7 | AI Credit Committee | Nic | `nic/AL-7-ai-credit-committee.pdf` |
| AL-10 | Stress-Testing Simulator | Nikoloz | `nikoloz/AL-10-stress-testing-simulator.pdf` |
| AL-11 | Messaging | Nikoloz | `nikoloz/AL-11-messaging.pdf` |
| AL-12 | Payments | Ibrahima | `ibrahima/AL-12-payments.pdf` |
| AL-13 | Support & Reviews | Ibrahima | `ibrahima/AL-13-support-and-reviews.pdf` |
| AL-15 | Project Infrastructure (the AWS deployment) | Nic | `nic/AL-15-project-infrastructure.pdf` |
| AL-194 | Home equity line of credit (HELOC) | Ibrahima | `ibrahima/AL-194-heloc.pdf` |
| AL-336 | Administration | Nic | `nic/AL-336-administration.pdf` |
| AL-8 | Origination Pipeline | Dumi | Unchanged from Sprint 2: `code/docs/sprint-2-submission/dumi/AL-8-origination-pipeline.pdf`. Its one Sprint 3 story, AL-349, only tidies the loan file screen |
