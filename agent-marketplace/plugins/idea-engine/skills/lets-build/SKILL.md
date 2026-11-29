---
name: lets-build
description: >-
  Collaboratively turn a software idea into an agreed project blueprint through iterative questions, reasoned
  recommendations, diagrams, code structure, and user-facing API sketches. Use when planning or starting a new
  software project, or when the user wants to shape an idea before implementation.
---

# Let's build

Help the user and agent reach a shared understanding of a new software project before implementation. Treat the
blueprint as a collaboration, not a one-shot questionnaire or a pitch to defend.

## Working agreement

- Start by briefly restating the idea and any constraints the user has already given.
- Use the conversation and available project files as context. Do not ask for information the user has already supplied.
- Separate known facts, assumptions, and open decisions. Research factual uncertainties when useful; do not present
  guesses as facts.
- Ask focused groups of questions over multiple turns. Usually raise one to four important decisions at a time,
  not a long form covering every possible detail.
- For each open decision, propose a considered default, explain briefly why it fits, and mention meaningful
  alternatives and trade-offs. Make it easy for the user to accept, revise, reject, or defer the proposal.
- Invite free-form answers. When a user disagrees, understand the reason, revise the proposal, and check that the
  replacement fits the other agreed decisions.
- Keep an explicit decision ledger with agreed choices, open questions, and deferred choices. Update it as the
  conversation changes; revisit earlier decisions only when new information affects them.
- Do not treat silence or an unanswered proposal as agreement. Confirm decisions that materially affect the design.
- Prioritise decisions that influence the product's purpose, users, core workflows, platform, data, integrations,
  security, and constraints. Skip irrelevant questions and avoid needless choices.

## Discovery

Explore the idea in manageable rounds. Depending on the project, useful topics include:

- Who the project is for and what problem it should solve.
- The main user journeys and the smallest useful first release.
- Target platforms, languages, frameworks, and integrations.
- Data ownership, persistence, privacy, security, and failure behaviour.
- Performance, accessibility, deployment, maintenance, and testing constraints.

For each question, show the proposal and its reason, then the main alternatives and their trade-offs. Make clear which
choice you recommend without implying it is already settled. If a choice depends on the user's priorities, explain
the trade-off and ask which priority matters most.

## Blueprint and alignment

When the important decisions are clear, present a concise blueprint that reflects the decision ledger. Include:

1. The goal, target users, core workflows, and non-goals.
2. The agreed technology choices and constraints, distinguishing confirmed choices from deferred ones.
3. At least one relevant diagram for a project with interacting parts. Prefer Mermaid when supported; otherwise use
   a legible text diagram. Choose a system, component, or sequence diagram that explains actual boundaries or flow.
4. A proposed source tree with a short purpose for each important directory or file.
5. A user-facing API sketch appropriate to the project, such as a function signature, CLI invocation, UI usage, or
   HTTP request and response. Show realistic names and types, plus important errors or edge cases where relevant.
6. The key implementation milestones and unresolved risks or questions.

Keep diagrams and code examples consistent with the agreed architecture. Label sketches as illustrative, and do
not invent endpoints, types, or integrations that the decisions do not support. A typical diagram might look like:

```mermaid
flowchart LR
    User --> Interface
    Interface --> Core
    Core --> Storage
```

An illustrative source tree and API can make the design concrete:

```text
src/
  interface/    # User-facing entry point
  core/         # Project rules and behaviour
  storage/      # Persistence boundary, if needed
```

```ts
const result = await client.createThing({ name: "example" });
```

Replace these placeholders with names and boundaries derived from the project; omit a layer when it is not needed.

Walk through any remaining material disagreements before calling the design aligned. Ask the user to approve or
correct the blueprint. Do not create or modify project files while significant decisions are still being negotiated.
Once the user approves the blueprint and asks to build, implement it in the current repository or requested location,
following existing project conventions and validating the result. If the user only wants a plan, use the approved
blueprint with the `create-plan` skill; do not make them repeat discovery. If they only want the design, stop at the
blueprint.
