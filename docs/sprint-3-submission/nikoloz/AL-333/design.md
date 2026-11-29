# Design: AL-333

## Design decision

Use a council on a dark stage for the committee and a 3D chain in the Loan note. Voting pillars, a Macro observer, centre recommendation and policy-gate ring sit beside text tabs. The chain highlights only this loan's two records.

## Alternatives considered

Several previews were made, including orb and table options. Nikoloz chose "Council on the dark stage" and a chain rather than a brass coin he disliked.

## Why this was chosen

The selected layout distinguishes agent roles and represents stored loan records.

## Implementation limits

three.js 0.170.0 loads lazily. Scenes pause off screen, release WebGL and respect reduced motion. Text retains the facts without WebGL. Phones can scroll over the stage.

## Evidence

[PR #280](https://github.com/CS3-Agentic-Lender/agentic-lender/pull/280), merged 23 Nov (3efeea3).

Team decision 23 Nov: underwriters see the committee's votes and reasoning; brokers should see the outcome and conditions. PR #280 hid the committee from brokers, who keep the underwriter's decision on the file. A broker view of the committee's recommendation and conditions was not built: both reviewers of PR #280 (Nic and Ibrahima) noted this, and it remains open.
