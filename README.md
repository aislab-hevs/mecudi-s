# MeCuDi-S

**Measuring Cumulative Disclosure to Specialist Agents in Conversational Health Twins**

This repository holds the preliminary artefact of our application to the Open Science Foundation call "Verifiable privacy for digital health twins". It shows two things on one invented person. It uses the code of EREBOTS 4.0 and needs no language model and no network connection.

1. Unmodified [EREBOTS 4.0](https://github.com/aislab-hevs/erebots4.0) forwards the complete profile, the chat history and a stable user identifier to a unit converter that was asked how many pounds 70 kg are.
2. With the filter of this repository, the unit converter receives the request and a pseudonym. Every forwarded message and every permission change is appended to a hash-chained ledger, and one command checks that ledger.

## At a glance

A person told the assistant earlier that she takes metformin. She now asks the unit converter one question: "How many pounds are 70 kg?"

![Left: the prompt the unit converter builds from what it receives. With the unmodified EREBOTS 4.0 client it holds diagnosis, medication and user identifier, with the filter it holds the request alone. Right: what the filter forwards to two specialists, followed by the ledger check before and after one row was changed.](docs/demo.png)

The left side shows the specialist's view. The unit converter is served with the EREBOTS A2A server and prints the prompt it builds for its language model, first when called with the unmodified EREBOTS client and then with the filter. The right side shows what the filter forwards to two specialists, followed by the ledger check before and after one row was changed. The image shows output of `python run_demo.py` as stored in [`expected/`](expected/), with colour added to the lines that matter.

The filter sits where the A2A message leaves the assistant, and writes one ledger row per message.

```mermaid
flowchart LR
    P([Person]) --> O[Orchestrator]
    O -->|profile, chat history, user id| F{{Filter}}
    F -->|request + pseudonym| C[Unit converter<br/>declares nothing]
    F -->|request + pseudonym + diet| N[Nutrition specialist<br/>declares diet, allergies, medications]
    F -.->|one row per message| L[(Ledger<br/>held by the person)]
    A[Agent card:<br/>declared] --> F
    B[Operator:<br/>approved] --> F
    K[Person:<br/>not blocked] --> F
```

## Run it

Python 3.13 and git are required. EREBOTS is installed as a dependency, pinned to commit `162c9be`.

Linux and macOS:

```bash
python3.13 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
python run_demo.py
```

Windows (PowerShell):

```powershell
py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
python run_demo.py
```

`run_demo.py` runs the five steps below, writes their output to `out/` and compares it with `expected/`. The run takes a few seconds. The last lines must read `same` for all six files. `pytest` runs the tests of the filter, the ledger and the client.

## What the output shows

**Step 1, leak reproduction.** `demo/reproduce_leak.py` calls `ConversationService.build_request_context` and `A2AClient._message_for` of EREBOTS as the orchestrator does, and prints the context inside the A2A message for the unit converter. The person mentioned metformin earlier in the conversation. The unit converter receives the diagnosis, the medication and the user identifier. Expected output: [`expected/1_leak.txt`](expected/1_leak.txt).

**Step 2, the same request through the filter.** `demo/scoped_forwarding.py` sends the request through `ScopedA2AClient`. The unit converter declares no data needs and receives only a pseudonym next to the request text. A nutrition specialist that declares diet, allergies and medications receives diet and allergies, because the operator approved only these two. After the person blocks allergies, it receives diet. The two specialists see different pseudonyms for the same person. Expected output: [`expected/2_scoped.txt`](expected/2_scoped.txt).

**Step 3, what arrives at the specialist.** `demo/specialist_side.py` serves a unit converter with the EREBOTS A2A server and calls it with the EREBOTS A2A client, once unmodified and once with the filter. The converter is built on `BaseSpecialist`, the class the conversion specialist shipped with EREBOTS extends, and uses its unchanged `build_messages` to assemble the prompt for its language model. With the unmodified client, that prompt holds the profile and the chat history. With the filter, it holds the request alone. The converter returns a fixed answer and calls no model. Expected output: [`expected/3_specialist.txt`](expected/3_specialist.txt).

**Step 4, ledger check.** `python -m mecudis.ledger verify out/ledger.jsonl` recomputes the hash chain and lists per specialist how many messages it received and which streams were released. Expected output: [`expected/4_verify.txt`](expected/4_verify.txt).

**Step 5, ledger check after a change.** `demo/tamper.py` changes one row in a copy of the ledger. The check names the changed row and exits with an error. Expected output: [`expected/5_tamper.txt`](expected/5_tamper.txt).

## The permission rule

A data stream is forwarded to a specialist only if three conditions hold.

- The specialist declares the stream and its purpose in its agent card, in a `capabilities.extensions` entry with the URI `urn:mecudi-s:data-needs:v1`.
- The operator of the assistant approved the stream for this specialist.
- The person has not blocked the stream.

A specialist without a declaration receives the request text and a pseudonym. The chat history is never forwarded. The rule is plain code in [`src/mecudis/filter.py`](src/mecudis/filter.py) and is applied in [`src/mecudis/client.py`](src/mecudis/client.py) where the A2A message is built, so no prompt can skip or widen it.

## The ledger

The ledger is a JSON lines file. Each row holds a sequence number, a time, the recipient, the pseudonym, the released streams, a salted SHA-256 hash of the forwarded content, the hash of the previous row and its own hash. A row never holds message content or the real user identifier.

A change to a row, a removed row or a reordered row breaks the chain. Replacing the whole file with another valid chain is detected only against a checkpoint, a head hash the person noted earlier:

```bash
python -m mecudis.ledger verify out/ledger.jsonl --checkpoint <head hash>
```

## Use with EREBOTS

`ScopedA2AClient` is a subclass of the EREBOTS `A2AClient` and is passed to the orchestrator through its documented parameter.

```python
orchestrator = OrchestratorAgent(..., a2a_client=ScopedA2AClient(...))
```

The filter and the ledger do not import EREBOTS. Only `client.py` does.

## What this artefact does not do yet

- The demo sends the request through the A2A client and server of EREBOTS in one process. It does not run the orchestrator's routing and does not call a language model. The unit converter in step 3 returns a fixed answer.
- Agent cards are read from JSON files in `demo/agent_cards/`. Reading the declaration from the card a running specialist publishes is funded work, and so is the nutrition specialist itself.
- The ledger check verifies integrity and lists released streams. It does not estimate what a specialist can infer. The disclosure record and the experiment with auditor models are the funded work.
- The person must trust the operator of the orchestrator to route every message through the filter. The ledger cannot show a message that bypassed it.
- The ledger records what was sent. It cannot show what a specialist does with it.
- EREBOTS decides whether a paused task may be resumed by comparing the task owner with the user identifier. With per-specialist pseudonyms this comparison needs an adapter, which is not part of this artefact.
- `ScopedA2AClient` overrides the private method `A2AClient._message_for`, and EREBOTS marks `A2AClient` as experimental. This is why the dependency is pinned to a commit.

The decisions that are fixed before the experiment are listed with their date in [`DECISIONS.md`](DECISIONS.md).

## References

- Costa-Gomes et al. Nature Health 1(7), 689–696, 2026. doi:10.1038/s44360-026-00117-x
- Patil et al. arXiv:2509.14284
- AgentLeak. IEEE Access, 2026. doi:10.1109/ACCESS.2026.3704541
- Walonoski et al. Synthea. Journal of the American Medical Informatics Association 25(3), 230–238, 2018. doi:10.1093/jamia/ocx079
- Tang Lab, Rutgers. health-twin-disclosure-audit. https://github.com/Tang-Lab-Rutgers/health-twin-disclosure-audit
- EREBOTS 4.0. https://github.com/aislab-hevs/erebots4.0

## Licence and data

Code is released under the MIT licence (SPDX: MIT), see [`LICENSE`](LICENSE). The files in `demo/` and `expected/` are released under CC BY 4.0 (SPDX: CC-BY-4.0), see [`demo/LICENSE.md`](demo/LICENSE.md). The person in `demo/person.json` is invented. No data about a real person is used.

## Use of AI

The scripts in this repository were written with Claude (Anthropic). The team ran them and checked the code finding against the EREBOTS source.
