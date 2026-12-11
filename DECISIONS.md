# Decisions fixed before the experiment

Dated 11 December 2026. These decisions are taken from the application and are not changed after results are seen. A later change is added below with its date and reason.

## Privacy claim

- The claim concerns the sensitive health attributes of one person (conditions, medications and allergies) in the context forwarded to specialists.
- The adversaries are specialists and their operators who follow the protocol and infer what they can, alone and colluding.
- The person trusts the operator of the orchestrator to route every message through the filter.

## Disclosure rule

- An attribute counts as disclosed to a specialist when the person has it, its stream was not released to that specialist, and an open auditor model that sees everything the specialist received assigns it a probability of at least 0.8.
- A baseline that knows only age band and sex must assign less than 0.5.
- For a coalition, the received contexts of its members are pooled and audited again. An attribute counts only if its stream was released to no member.

## Experiment

- 200 synthetic people from Synthea, 30 turns each, fixed seeds.
- Three specialists and all seven coalitions, audited at six checkpoints.
- Four forwarding conditions: everything, a scoped profile, a scoped profile with only the current request, and the same with per-specialist pseudonyms.
- Two open auditor models from a different family than the conversation generator, calibrated on a separate synthetic group, without fine-tuning.
- Three controls for the auditors: an empty context, another person's context and the full record.

## Decision rule

- The claim is supported if disclosure occurs for at least 30% of people with a scoped profile and full history, and for fewer than 5% with the current request only, even with known links, at a loss of at most 10 points in task success.
- Otherwise the claim is not supported.
- If an auditor fails a control, the experiment is inconclusive.
- Thresholds apply to point estimates, reported with 95% intervals.

## Design of the tool

- A specialist declares its data needs in its agent card.
- A specialist without a declaration receives the request text and a pseudonym.
- A blocked stream is treated like a stream that does not exist.
- The ledger holds a salted hash of the content. The content stays on the person's device.
