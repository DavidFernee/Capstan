# RFC: Schooner Agents — AI agents as native, safe, first-class programs

**Status:** decisions AG-D1 to AG-D7 approved by David (7 December 2026); nothing here is implemented or proved
**Date:** 2026-12-07
**Programme:** Schooner
**Suite position:** RFC 13 of the Schooner suite (added at David's request, 7 December 2026)
**Builds on:** AC-D12 (AI agents run on Schooner), SE-D4 (agents act through typed interfaces and never
satisfy the session policy for the user's own approvals), DS10/DS11 (human-scale egress per destination),
[protected by default](../architecture/PROTECTED-BY-DEFAULT.md) D1 and D3 (every input classified and
`Tainted`), [processes](RFC-schooner-processes.md), [files](RFC-schooner-files.md),
[session](RFC-schooner-session.md), [audit](RFC-schooner-audit.md)

## 1. Summary

David wants AI agents (Claude, ChatGPT and others) to work natively in Schooner, and much better than
they do on other operating systems. On today's systems an agent either drives the screen like a person
(slow, brittle, and able to click anything) or is handed broad credentials (fast, and dangerous). Its
biggest unsolved risk is **prompt injection**: text it reads, in a web page, an email or a file, that
it mistakes for instructions.

Schooner can do better on every count because it already has what agents lack elsewhere: typed
interfaces to everything, capabilities instead of ambient authority, provenance and classification on
every input, copy-on-write storage, a trusted path, budgets, and a complete audit record. This RFC
assembles them into an agent component named **Mate** (David's choice, 7 December 2026).

## 2. What makes it better

| On other systems | On Schooner |
|---|---|
| Agents scrape screens or call ad-hoc APIs | Every service exposes **typed, self-describing actions** an agent calls directly (§3) |
| Agents get the user's whole account or API keys | Agents get a **task grant**: exactly the capabilities, budget and time a task needs (§4) |
| Prompt injection can turn read text into actions | **Instructions and data are separated by the system**, and untrusted data cannot steer consequential actions or carry private data out (§5) |
| Mistakes are permanent | Every change is **staged and reversible** until committed (§6) |
| Approval prompts are written by the agent | Approvals are **described by the system** from the typed action, on the trusted path (§7) |
| Hard to see what an agent did | A **complete, plain-language record** of every action and why (§8) |

## 3. Agent-native interfaces

- **Every Schooner service is already a typed IPC interface** (kernel core §6). Mate publishes each
  interface's actions with their argument and result types, generated from the Capstan types, as a
  machine-readable catalogue an agent can read. Storage, Shroud, Bosun's Locker, the network client,
  calendars, mail and applications that opt in all appear the same way.
- An agent calls an action with a typed value; Schooner checks the type before the service sees it.
  There is no string to parse and no screen to scrape.
- **Bridges for existing agent ecosystems.** A bridge presents the catalogue in the formats agents
  already speak (for example the Model Context Protocol), so existing agents work without being
  rewritten, while every call still passes through §4 to §8.
- **Applications declare agent actions in their manifest**, so a program can offer "summarise this
  document" or "file this expense" as typed actions rather than hoping an agent finds the right button.

## 4. Task grants: least authority for every task

When a person gives an agent a task, Schooner gives the agent a **task grant**, built on the trusted path
(SE-D1):

| Part | Example |
|---|---|
| Capabilities | read the folder *Receipts 2026*; write one new spreadsheet; open connections to the bank's site |
| Budgets | CPU, memory, storage, money or model tokens, and per-destination network limits (DS11) |
| Lifetime | until the task completes, or 2 hours, whichever is first |
| Classification ceiling | no data above OFFICIAL: Sensitive |
| Approval policy | which actions need the person's approval (§7) |

- The grant is the agent's **only** authority. It cannot see other files, other sites or other programs.
- **Sub-agents** receive attenuated parts of the grant, never more (kernel core §5: rights only shrink).
- When the task ends or the grant expires, Schooner **revokes everything** (kernel core §8). An agent
  keeps nothing between tasks except what the person lets it remember (§9).
- Agents from any vendor get the same treatment. Mate is model-agnostic.

### 4.1 Every action is attributable to the agent or to the person (David, 7 December 2026)

David's requirement: **even when an agent acts with a person's permissions, what the person did and what
the agent did must always be distinguishable, through the access model itself.**

- An agent **never holds the person's own capabilities.** Every capability in a task grant is a new
  capability derived from the person's (kernel core §5, `Mint`) and carries its own **badge**
  identifying the agent, the person it acts for and the task. Rights can only be reduced in the
  derivation.
- Every service receives the badge with every call (kernel core §6.2), so it knows, on every request,
  whether the person or an agent acting for them made it, and which agent and task.
- The audit record (audit RFC §2) stores **actor and principal separately** for every action: "Mate
  (vendor, model) for David, task T" is never recorded as "David".
- Approvals given on the trusted path are recorded as the person's own act, linked to the agent request
  they released, so the chain from request to approval to action is complete.
- Because the badge comes from the derivation, not from anything the agent sends, an agent cannot pass
  its actions off as the person's.

## 5. Prompt injection, closed by the system

Prompt injection works because a model cannot reliably tell the person's instructions from text it
happens to read. Schooner does not ask the model to tell them apart; it keeps track itself.

1. **Instructions come only from the principal.** The person who gave the task, over the authenticated
   session, is the only source of instructions. Everything else an agent receives (web pages, emails,
   files, tool results, other agents' output) arrives **labelled as data**, with its provenance and
   classification (D1, D3, files RFC §3). The runtime presents it to the model as data in a separate,
   marked channel.
2. **Taint follows data into actions.** Mate tracks which values an action's arguments were derived from.
   A consequential action (sending, paying, deleting, publishing, granting) whose arguments or decision
   depend on untrusted data cannot run on the agent's say-so: it goes to the person on the trusted path,
   or is refused, according to the grant's policy.
3. **No quiet exfiltration.** The dangerous combination is an agent that can read private data, read
   untrusted content and send messages out. Schooner breaks it with information-flow rules it already
   enforces (C-INFO, classification): once an agent's task has read untrusted content, data above the
   destination's classification cannot flow out of it to an external destination without the person's
   approval on the trusted path. Untrusted text can ask for the private data; it cannot make it leave.
4. **The model's output is untrusted too.** An agent's own output is treated as `Tainted` input to every
   service it calls, so a confused or manipulated model gets no more than its grant allows.

This does not make models immune to being misled. It makes being misled **harmless beyond the grant**,
and it makes the consequential cases visible to a person.

## 6. Staged, reversible effects

- **Files:** an agent's writes go to a copy-on-write branch of the folders it was granted (files RFC §6).
  The person sees the differences and commits or discards them. Nothing is overwritten until then.
- **Database and settings:** changes are transactions held open until commit (Bosun's Locker).
- **External actions** (sending mail, submitting forms, payments) cannot be undone, so they are the
  consequential actions of §5 and §7: queued, shown, and released only by approval or by an explicit
  policy in the grant.
- **Dry runs:** any task can be run in "plan only" mode, producing the full list of intended actions
  without performing any.

## 7. Approvals the agent cannot misdescribe

When an action needs approval, the **system** writes the description from the typed action itself (what,
to whom, how much, which data, and where that data came from), not from the agent's own summary, and
shows it on the trusted path. An agent cannot word a request to make it look harmless. Repeated requests
are rate-limited (session RFC §4). Approvals can be scoped ("allow payments under $50 to this payee for
this task").

## 8. Seeing and stopping

- **The secure attention key** shows every running agent, its task, its grant, its spending so far and
  its last actions, with **pause, stop and revoke** that take effect at once.
- **The agent record:** every action, its arguments, the inputs it depended on and their provenance, and
  the approval that released it, is written to the audit log (audit RFC) and shown to the person in plain
  language. A task can be replayed step by step.
- **Indicators:** while an agent is active, Shroud shows it, as for camera and microphone (SE-D2).

## 9. Memory and models

- **Agent memory** is a store the person owns: classified, inspectable, editable and erasable. An agent
  reads only the memory its grant includes.
- **Local models** run as an inference service using the GPU through the driver model, with model weights
  stored as classified, measured files and loaded only if allow-listed. Local inference keeps private data
  on the device.
- **Remote models** are reached through the system HTTP and TLS client on 443 (DS10, NW-D1), counted in
  the grant's budget, with the classification ceiling deciding what data may be sent to them.
- **Speed.** Agents may work much faster than people in total and across many sites; the per-destination
  human-scale envelope still applies (AC-D12).

## 10. Agents that change software

An agent asked to change code, including Schooner's own or an agent's own (as Jarvis is meant to improve
itself within the rules), works through the same pipeline as people: a branch, a pull request, review,
the reproducible build and two-party approval for the trusted computing base (BS-D3, BS-D4). An agent
can never modify its own manifest, its grant or any running system image.

## 11. What this closes

| Risk | How |
|---|---|
| Prompt injection leading to harmful actions | §5 instructions only from the principal; taint into actions; approval on the trusted path |
| Prompt-injection data exfiltration | §5 information-flow rule |
| Over-privileged agents and leaked API keys | §4 task grants; no credentials handed to agents |
| Irreversible mistakes | §6 staging and dry runs |
| Misleading approval requests | §7 system-written descriptions |
| Agents used for floods or abuse | DS10, DS11 per-destination limits |
| Runaway cost or resource use | §4 budgets |

## 12. Decisions (David, 7 December 2026)

David approved AG-D1 to AG-D5 on 7 December 2026 ("so far so good"), named the component (AG-D6) and added AG-D7.

| ID | Decision |
|---|---|
| AG-D1 | **Typed action catalogue** for every service and opted-in application, with bridges for existing agent protocols such as MCP. |
| AG-D2 | **Task grants** as an agent's only authority: capabilities, budgets, lifetime, classification ceiling and approval policy, revoked at task end. |
| AG-D3 | **The prompt-injection rules of §5:** instructions only from the principal, taint tracked into actions, no outward flow of private data after reading untrusted content without approval. |
| AG-D4 | **Staged, reversible effects,** with irreversible external actions always queued for approval or explicit policy. |
| AG-D5 | **System-written approval descriptions** on the trusted path. |
| AG-D6 | The component is named **Mate**. |
| AG-D7 | **Actions are attributable through the access model** (§4.1): agents act only through capabilities derived with their own badge, never the person's own; every service and the audit record distinguish the agent from the person it acts for. |

## 13. Work packages

1. **AG-1** Catalogue generation from Capstan interface types, and the MCP bridge.
2. **AG-2** Task-grant construction on the trusted path, and revocation at task end.
3. **AG-3** Taint tracking through the agent runtime into action arguments, and the information-flow rule,
   with a proof that untrusted-derived consequential actions cannot run without approval.
4. **AG-4** Copy-on-write staging for agent writes, with review and commit in Shroud.
5. **AG-5** Tests: a corpus of prompt-injection attacks (in web pages, mail, documents and tool results)
   run against agents of several vendors, measuring that none causes an unapproved consequential action
   or an unapproved outward flow.

## 14. Status

Decisions approved; the rest is a draft. Nothing here is implemented or proved.
