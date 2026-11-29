---
name: create-plan
description: >-
  Turn an approved lets-build blueprint into a sequenced, actionable implementation plan with dependencies,
  deliverables, acceptance criteria, and validation. Use after the user and agent have aligned on a new project's
  design and the user wants a plan before implementation.
---

# Create plan

Turn the approved project blueprint into a clear sequence of work. Use the `lets-build` conversation and its agreed
decisions as the source of truth; do not restart discovery or silently change the design.

## Before planning

- Read the approved blueprint, decision ledger, and any relevant project files or conventions.
- Preserve agreed scope, architecture, technology choices, constraints, and non-goals.
- If the blueprint is unavailable, ask the user to provide it or continue from the existing conversation when possible.
- If a critical decision is unresolved, identify it and ask a focused question with a recommended answer and trade-offs.
  Leave minor uncertainties as explicit assumptions rather than blocking the whole plan.
- If major design decisions are still open, return to `lets-build` rather than inventing a solution in the plan.

## Build the plan

Organise work into a small number of milestones or phases, in dependency order. For each task, state:

- The concrete outcome or deliverable.
- The important dependency, if any.
- How completion will be verified, including relevant tests or checks.

Make tasks specific, achievable, and traceable to the approved goals. Include setup, core behaviour, user-facing
interfaces, data or integrations, tests, documentation, and release work only when they apply. Identify the critical
path, risks, and decisions that remain deferred. Do not invent dates, estimates, or extra scope unless requested.

## Present the plan

Use this structure, omitting sections that do not apply:

1. **Goal and scope:** what the plan delivers and what it excludes.
2. **Assumptions and open decisions:** distinguish confirmed decisions from assumptions and blockers.
3. **Milestones:** ordered tasks with dependencies and completion checks.
4. **Validation:** cross-cutting test, quality, and release checks.
5. **Risks:** the main uncertainties and how the plan handles them.

Keep the plan concise enough to scan but detailed enough to start work without repeating project discovery. If the user
wants the plan saved, ask where or use the destination they specified. Do not create project files or begin
implementation unless the user asks.
