# Use case: AL-4 Accounts & Roles

**Epic.** A borrower registers and signs in on iOS. Portal staff sign in and see the tools and client files allowed by their role.

## What changed in Sprint 3

- AL-311: Home shows a verification reminder for an unverified password account, with Resend email and a 60-second cooldown. Verified and Google-only accounts do not show the banner. Returning to the foreground reloads the account. [PR #244](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/244), merged 18 Nov, 6abd00d.
- AL-313: Home, Property, Messages and Profile tabs each have their own navigation stack. Messages has the unread badge. Switching tabs retains each stack. [PR #237](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/237), merged 18 Nov, dd2fe0d.
- Related to this Epic (no parent set in Jira): AL-347 replaced both portal role Overview placeholders, for brokers and underwriters (PR #285, merged 26 Nov, a36c7d2). See `nikoloz/AL-347/implementation.pdf` and `test-case.pdf`.

## Overview

| Item | Detail |
|---|---|
| Epic | AL-4 Accounts & Roles |
| Owner | Nikoloz (use case and portal); Ibrahima (mobile); Solomon (Dumi) (core role and assignment rules) |
| Sprint | Sprint 3 update to the Sprint 2 use case |
| Source | main at ebcfa88; structure follows the Sprint 2 use case, `code/docs/sprint-2-submission/nikoloz/AL-4-accounts-and-roles.pdf` in this zip |

## Goal

As a borrower, broker or underwriter, I want to sign in and see the tools for my role, so that client information stays private and I can find my work.

## Actors

- Borrower: registers, signs in and uses the iOS tabs.
- Broker: uses the portal for their own clients.
- Underwriter: uses the portfolio and loan files.
- Firebase Auth: authenticates the person and supplies role claims.
- al-core and Firestore rules: enforce stored profile, assignment and access rules.

## Preconditions

The app or portal can reach Firebase. The account has its assigned role. Seeded emulator accounts can be used for local checks.

**Trigger:** a person opens the app or portal and signs in.

## Main flow

1. The borrower registers or signs in using the app's Firebase authentication.
2. The signed-in borrower opens Home. An unverified password account sees the verification reminder.
3. The borrower can resend the verification email. The banner shows "Sent. Check your inbox." during its 60-second cooldown.
4. After following the email link, returning to the app reloads the account and removes the banner once verified.
5. The borrower moves between Home, Property, Messages and Profile. Each tab retains its navigation; Messages shows unread count.
6. A broker or underwriter signs in to the portal. Their role leads to the broker or underwriter Overview. (An admin goes to the admin portal instead; see Nic's Administration use case, `nic/AL-336-administration.pdf`.)
7. Brokers open their own client files; underwriters open the portfolio and permitted loan files.

## Alternative flows

- A Google-only or verified account does not show the verification reminder.
- The borrower can switch tabs while the resend cooldown is retained by MainTabView.
- The original registration, broker selection and portal role flows continue; these Sprint 3 changes add reminder and navigation behaviour.

## Exceptions

- A resend failure shows "We couldn't send the email. Try again in a moment."
- Role guards and Firestore rules continue to restrict portal data to the caller's role and assignments.

## Postconditions

The signed-in person reaches their role's tools. A verified account no longer needs the reminder; tab navigation remains available.

## Business rules

- Firebase role claims determine role access.
- Email reminder visibility uses password-provider membership and verification state.
- Resend waits 60 seconds after a successful send.
- Each mobile tab has its own navigation stack.
- A broker's data is scoped by brokerId.

## Stories in this epic

AL-311 and AL-313 are the mobile changes in this update. The registration, portal access and broker-selection stories are in the Sprint 2 use case (`code/docs/sprint-2-submission/nikoloz/AL-4-accounts-and-roles.pdf`).

## Test evidence

Ibrahima's simulator and automated tests for the mobile flows are in his own test cases (`ibrahima/AL-311/test-case.pdf` and `ibrahima/AL-313/test-case.pdf`); this document does not repeat them.

## Notes

The mobile behaviour described here is in Home/EmailVerificationModel.swift, Screens/VerifyEmailBanner.swift and Screens/MainTabView.swift under al-mobile/AgenticLender.
