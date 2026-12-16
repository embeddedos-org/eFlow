# eFlow: Architecture document set

- Status: Proposed
- Last verified against: master at 1a40d20
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

This directory holds the eFlow architecture set required by the organisation [architecture template](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/architecture-template.md). The [adoption map](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/adoption-map.md) assigns eFlow the **full set** variant. The adoption map names no section of the organisation `architecture.md` as a seed for this repository, so the set is written from the repository's own code and from the eFlow rows of the organisation design: the ownership table, layer L8, trust zones, ADR-207, open decision OD-9, the component catalog, the capability register, the baseline flow matrix and the ecosystem diagrams.

Every "Current state" section describes only what `master` contains at commit `1a40d20` and cites repository paths. Every "Target state (v10.2.1)" section describes what the organisation design asks and cites the ADR, contract, backlog item or open decision it comes from. Nothing in this set is ratified.

## Role in the ecosystem

| Field | Value | Source |
| --- | --- | --- |
| Role (adoption map) | Dataflow authoring today; durable tasks (target) | adoption map, eFlow row |
| Runtime layer | L8 Agentic workflows: "eFlow durable tasks (planned)" | organisation `architecture.md` §1.2 |
| Product family | EoS Intelligence | organisation `architecture.md` §1.1 |
| Trust zones named for eFlow | Z2 (durable workflow, if open decision OD-9 selects eFlow); Z3 boundary (`eos-mcpd`, shared with eSec); generated device code is a Z0 artifact | organisation `architecture.md` §5.1 and §5.3, ADR-207 ratification table |
| Engineering plane | None assigned. Today's code is host authoring, CI and simulation, which by the glossary definition of Z5 is engineering-plane work; the design gives eFlow no EP0 to EP6 plane (gap EF-GAP-21 in [SECURITY-ARCHITECTURE.md](SECURITY-ARCHITECTURE.md#gaps)) | glossary Z5 and EP0 to EP6 rows |
| Current role in code | Host-only Python prototype, version 0.1.0: flow schema, two-layer validator, deterministic tick simulator, validate-before-run CLI and a stdio MCP server with one read-only tool | [`eflow/__init__.py`](../../eflow/__init__.py), [`README.md`](../../README.md) |

eFlow is not a physical actuator owner and not the ebuild compile scheduler (organisation `architecture.md`, ownership table, "Must not own" column).

## Audited maturity

**Alpha**, from the Phase 1 audit of 2026-12-15 as printed in the adoption map. This set does not raise or lower that rating. The repository itself labels the code "Prototype (v0.1.0), host-side only" in [`README.md`](../../README.md).

## Document index

| File | What it covers |
| --- | --- |
| [SYSTEM-OVERVIEW.md](SYSTEM-OVERVIEW.md) | Purpose, scope, context diagram, build targets |
| [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md) | One subsection per subsystem: path, interface, internal structure, dependencies, tests |
| [DATA-FLOW.md](DATA-FLOW.md) | Flow documents, verdicts, sink logs, persistence, provenance, flow-matrix rows |
| [DEPENDENCY-GRAPH.md](DEPENDENCY-GRAPH.md) | Runtime, test and CI dependencies with pins; organisation neighbours; licences |
| [EXECUTION-FLOW.md](EXECUTION-FLOW.md) | Entry points, sequences, CI jobs, place in diagrams 05, 07 and 08 and in the end-to-end stages |
| [ERROR-HANDLING.md](ERROR-HANDLING.md) | `FlowError` messages, exit codes, JSON-RPC codes, pass and fail semantics |
| [SECURITY-ARCHITECTURE.md](SECURITY-ARCHITECTURE.md) | Assets, zones, forbidden flows to deny, controls present and required |

```mermaid
flowchart LR
  R["README.md (this file)"] --> SO["SYSTEM-OVERVIEW"]
  SO --> CD["COMPONENT-DESIGN"]
  CD --> DF["DATA-FLOW"]
  CD --> DG["DEPENDENCY-GRAPH"]
  CD --> EF["EXECUTION-FLOW"]
  EF --> EH["ERROR-HANDLING"]
  SO --> SA["SECURITY-ARCHITECTURE"]
  R --> TR["Design-flow traceability (this file)"]
```

### Subsystem coverage

Subsystems come from `git ls-files` at `1a40d20`; the `eflow/` package is split into its modules.

| Subsystem | Path | Where described | Status |
| --- | --- | --- | --- |
| Interpreter and semantic validator | `eflow/interpreter.py` | [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#interpreter-and-semantic-validator); [ERROR-HANDLING.md](ERROR-HANDLING.md#library); [DATA-FLOW.md](DATA-FLOW.md#flow-diagram) | Described |
| Structural validator and CLI | `eflow/cli.py`, `eflow/__main__.py` | [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#structural-validator-and-cli); [EXECUTION-FLOW.md](EXECUTION-FLOW.md#entry-points); [ERROR-HANDLING.md](ERROR-HANDLING.md#cli) | Described |
| MCP server | `eflow/mcp_server.py` | [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#mcp-server); [ERROR-HANDLING.md](ERROR-HANDLING.md#mcp-server) | Described |
| MCP tool | `eflow/mcp_tools.py` | [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#mcp-tool); [SECURITY-ARCHITECTURE.md](SECURITY-ARCHITECTURE.md#controls-present-today) | Described |
| Package metadata | `eflow/__init__.py` | [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#package-metadata); [DEPENDENCY-GRAPH.md](DEPENDENCY-GRAPH.md#version-strings) | Described |
| Example flows | `eflow/flows/` | [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#example-flows) | Described |
| Flow schema | `schema/` | [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#flow-schema); [DATA-FLOW.md](DATA-FLOW.md#data-objects-and-formats) | Described |
| MCP registry manifest | `server.json` | [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#mcp-registry-manifest) | Described |
| Agent skill | `skills/eflow-validate/` | [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#agent-skill) | Described |
| Test suite | `tests/` | [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#test-suite); [EXECUTION-FLOW.md](EXECUTION-FLOW.md#build-test-and-release-flow) | Described |
| CI and repository governance | `.github/` | [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#ci-and-repository-governance); [EXECUTION-FLOW.md](EXECUTION-FLOW.md#build-test-and-release-flow); [DEPENDENCY-GRAPH.md](DEPENDENCY-GRAPH.md#build-and-runtime-dependencies) | Described |
| Design notes and wiki sources | `docs/` | [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#design-notes-and-wiki-sources); [reconciliation below](#in-repository-design-documents-and-local-adrs) | Described; wiki superseded |
| Repository guides | `README.md`, `AGENTS.md`, `llms.txt`, `llms-full.txt`, `LICENSE` | [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#repository-guides); [DEPENDENCY-GRAPH.md](DEPENDENCY-GRAPH.md#licence-notes) | Described |

## Design-flow traceability

One row per design element that names eFlow, or that eFlow's code touches. Status is "implemented", "partial", "not implemented" or "not applicable". Flow-matrix flows are written "flow Fnn"; register entries keep their bare IDs.

| Design element | Kind | eFlow's role in the design | Status | Evidence or reason |
| --- | --- | --- | --- | --- |
| Durable workflow | Catalog cluster | Implementation home: eFlow | not implemented | No service, task store or checkpoint code in [`eflow/`](../../eflow/); `run_flow` is a host tick loop ([`eflow/interpreter.py`](../../eflow/interpreter.py)); owner is OD-9 |
| Agent/MCP | Catalog cluster | Co-home with eVera | partial | One read-only MCP tool server exists ([`eflow/mcp_server.py`](../../eflow/mcp_server.py), [`eflow/mcp_tools.py`](../../eflow/mcp_tools.py), `readOnlyHint`), which meets "read-only first"; no context or tool registry, budgets, isolation or proposal output |
| Context fabric | Catalog cluster | Co-home with eDB and eSec | not implemented | No context, retrieval or provenance code in [`eflow/`](../../eflow/) |
| Build/SDK/CI | Catalog cluster | Not a home; consumer of `.github` CI; planned codegen would feed ebuild | not applicable | [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) calls organisation reusable workflows |
| Dataflow authoring, validation, host simulation, device code generation | Catalog cluster | None: no cluster places eFlow's implemented subsystems | not applicable (no home) | Gap EF-GAP-18 ([COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#gaps)) |
| E03 Distributed tracing (eIPC/eFlow/eDB trace contract) | Register | Co-owner | not implemented | No correlation ID in any output of [`eflow/`](../../eflow/); gap EF-GAP-19 |
| E05 Alert manager | Register | Co-owner with a gateway alert adapter | not implemented | No alert code; gap EF-GAP-19 |
| E10 Incident management | Register | Co-owner with eSec and support | not implemented | No incident workflow; gap EF-GAP-19 |
| G11 Background scheduler ("eFlow tasks") | Register | Co-owner | not implemented | No deadlines, cancellation or concurrent workloads; one process runs one flow ([`eflow/interpreter.py`](../../eflow/interpreter.py) `run_flow`) |
| I14 Workflow orchestration | Register | Owner | not implemented | The v10 scope starts with a "basic deterministic event handler at G3"; the deterministic tick simulator is host-only and handles no events ([`eflow/interpreter.py`](../../eflow/interpreter.py)) |
| J10 Agent runtime ("eFlow task runtime") | Register | Co-owner with eAI and eVera | not implemented | No agent registry, scoped tools or cancellation in [`eflow/`](../../eflow/) |
| K08 Notification service | Register | Co-owner with eSyncBridge-Agents | not implemented | No notification code; gap EF-GAP-19 |
| K09 Workflow engine | Register | Owner | not implemented | No approvals or replay-safe external operations |
| S2-06 Observability Platform (eObserve) | Register | Co-owner through E03, E05, E10 | not implemented | As E03, E05, E10 |
| S2-17 eScheduler | Register | Co-owner through G11, I14 | not implemented | As G11, I14 |
| S2-25 eTrace | Register | Co-owner through E03 | not implemented | As E03 |
| S2-43 eNotify | Register | Co-owner through K08 | not implemented | As K08 |
| S2-44 eWorkflow | Register | Owner through K09, I14 | not implemented | As K09, I14 |
| AO01 Versioned agent registry and package lifecycle | Register | Co-owner with eAI | not implemented | No agent package format; EC14 has no schema |
| AO02 Durable execution, delegation and uncertain outcomes | Register | Owner | not implemented | No durable state ([DATA-FLOW.md](DATA-FLOW.md#persistence)) |
| AO04 Inherited task budgets | Register | Co-owner with eAI | not implemented | No budget object |
| AO06 Operator task and approval console | Register | Co-owner with the gateway | not implemented | No UI or approval surface; gap EF-GAP-19 |
| AO07 Versioned MCP and external agent adapters | Register | Co-owner with eSyncBridge-Agents | partial | Versioned stdio MCP server (`SERVER_VERSION`, `PROTOCOL_VERSION` in [`eflow/mcp_server.py`](../../eflow/mcp_server.py); [`server.json`](../../server.json)); no external agent adapters, no task or cancellation semantics |
| V1018 Cloud model provider routing and refusal or fallback | Register | Co-owner with eAI | not implemented | No model calls in [`eflow/`](../../eflow/); gap EF-GAP-19 |
| V1019 Shared context quality and provenance | Register | Co-owner with eDB | not implemented | No context store |
| V1034 Engineering agents and release authority | Register | Not eFlow (owner EoStudio, `.github`, ebuild); seed was a keyword match | not applicable | Register owner field |
| flow F07 Z2 workflowd to Z1 trustd (authorize) | Flow matrix | Producer, if OD-9 selects eFlow | not implemented | No workflow unit; [DATA-FLOW.md](DATA-FLOW.md#flow-matrix-rows) |
| flow F08 Z2 operator API or workflowd to Z2 deviced (request) | Flow matrix | Producer, if OD-9 selects eFlow | not implemented | As flow F07 |
| flow F12 Z2 state or context to Z3 agent | Flow matrix | Context fabric co-owner; consumer for agent code moved from eAI | not implemented | No agent or context code |
| flow F13 Z3 agent or MCP adapter to Z2 workflowd (proposal) | Flow matrix | Receiver as workflowd; producer as `eos-mcpd` co-owner | not implemented | The MCP tool returns a validation verdict, not a proposal ([`eflow/mcp_tools.py`](../../eflow/mcp_tools.py)) |
| flow F17 Z2 or Z1 authorized producer to Z1 auditd | Flow matrix | Producer as a Z2 workflow unit | not implemented | No audit records |
| flow F24 Z5 CI to Z5 independent signer | Flow matrix | Carrier as a component repository with CI | not implemented | No release lane ([EXECUTION-FLOW.md](EXECUTION-FLOW.md#build-test-and-release-flow)) |
| flow F26 Z3 enterprise connector to Z2 workflowd | Flow matrix | Receiver as workflowd | not implemented | No workflow unit |
| flow F28, flow F29, flow F30, flow F31, flow F33 | Flow matrix (forbidden) | Must deny | not implemented as runtime controls; host controls only | [SECURITY-ARCHITECTURE.md](SECURITY-ARCHITECTURE.md#forbidden-flows-to-deny) |
| flow F32, flow F34 | Flow matrix (forbidden) | Apply to fleet and MQTT paths; to generated Z0 code only if it subscribes to MQTT | not applicable today | No fleet or MQTT code in [`eflow/`](../../eflow/) |
| `diagrams/02-ownership-and-dependencies.mmd` node `AI` ("eAI, eLLM, eDB, eFlow, eVera") with edge to `BUILD` | Diagram | Member of the AI group feeding ebuild | partial | eFlow is in the node; the edge to ebuild has no implementation (no codegen, no ebuild coupling in code) |
| `diagrams/06-runtime.mmd` nodes `WF` ("Durable workflow Z2: eFlow or new owner, open decision 9") and `AGT` | Diagram | `WF` owner candidate; `AGT` MCP adapter co-owner | not implemented | No gateway unit |
| `diagrams/05-build-dag.mmd` | Diagram | No node; planned generated code would enter `FW` ("Firmware native build") | not applicable (not placed) | Gap EF-GAP-18 |
| `diagrams/07-update-feedback.mmd` node `TEST` | Diagram | Component repository CI | partial | Tests in allowlisted `ci.yml`; no evidence records ([EXECUTION-FLOW.md](EXECUTION-FLOW.md#update-and-feedback-loop-diagram-07)) |
| `diagrams/08-qualification-lanes.mmd` nodes `E0` (G0) and `E5` (G9) | Diagram | EI14 is a G9 item; G0 security and claims tracks apply | not implemented | [EXECUTION-FLOW.md](EXECUTION-FLOW.md#qualification-lanes-diagram-08) |
| `diagrams/00-end-to-end-flow.mmd` nodes `S4`, `S5`, `S7`, `S12` (tool scope) and `S10` | Diagram | Independent tool scope today; operate stage as target | partial | [EXECUTION-FLOW.md](EXECUTION-FLOW.md#place-in-the-end-to-end-flow) |
| `diagrams/01-ecosystem.mmd`, `03-adoption-journeys.mmd`, `04-hardware-authorization.mmd`, `09-storage-and-silicon.mmd` | Diagram | No eFlow node | not applicable | No hardware generation, storage or silicon code in this repository |
| `baseline/diagrams/01-system.mmd` nodes `W` ("Durable workflow Z2") and `A` ("Scoped agent Z3") | Diagram | `W` owner candidate | not implemented | No gateway unit |
| `baseline/diagrams/04-daemon-readiness.mmd` nodes `W` ("Optional eos-workflowd"), `C` ("Optional MCP adapter") | Diagram | Owner candidate and co-owner | not implemented | Gateway unit table lists both as "Not started" |
| `baseline/diagrams/07-engineering.mmd` node `V` ("Review and CI tests") | Diagram | Component repository | partial | Approval-gated `ci.yml`; no release node reached |
| `baseline/diagrams/08-gates.mmd` node `G9` | Diagram | EI14 gate | not implemented | No G9 evidence |
| `baseline/diagrams/02`, `03`, `05`, `06` | Diagram | No eFlow node; generated Z0 code would have to respect `06-control-authority` states | not applicable | No device code in this repository |
| Stages 1, 2, 4, 5, 7, 12 (minimum path for an independent tool or component) | End-to-end stages | Component repository | partial | Stage 4: no build step (pure Python); stage 5: `ci.yml` tests; stage 7: no release; stage 12: `pr-policy.yml` linked-issue policy |
| Stages 9 and 10 | End-to-end stages | `eos-workflowd` (per OD-9) and `eos-mcpd` units; "eFlow and eSec decide the allowed request" | not implemented | Stage 10 break item 20 |
| Stages 3, 6, 8, 11 | End-to-end stages | None | not applicable | No hardware, composition, factory or update code |
| EC14 Agent and context | Contract | Producer and authority | not implemented | `current_schema_ref` "none" in the contract index; no EC14 file in [`schema/`](../../schema/eflow-flow.schema.json) |
| EC17 Status and error | Contract | Producer once a runtime component | not implemented | Local verdict shape ([ERROR-HANDLING.md](ERROR-HANDLING.md#error-model-and-codes)) |
| EC07 Component release | Contract | Producer ("each producer repository") | not implemented | No release, manifest or SBOM |
| EC06 Test receipt | Contract | Domain owner for its own tests | not implemented | CI job logs only |
| EC10 Observation, request and result | Contract | Not listed; ADR-209 pipeline would need it | not implemented | No event-emitting node |
| Flow document; `eflow_validate` tool surface | Repository-local formats | Producer | implemented locally; no EC row | [`schema/eflow-flow.schema.json`](../../schema/eflow-flow.schema.json); [`eflow/mcp_tools.py`](../../eflow/mcp_tools.py); flow document tracked by EI29; tool surface is gap EF-GAP-21 |

## Organisation ADRs

| ADR | eFlow's role | Ratification status | Record in this repository |
| --- | --- | --- | --- |
| [ADR-207](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-207-runtime-domains-trust-zones-and-local-control-authority.md) Runtime domains, trust zones and local control authority | ref (reference record; owns local consequences) | ADR-207 is Proposed. eFlow has not merged its reference record yet | `decisions/RATIFY-ADR-207.md` does not exist at `1a40d20`; the adoption issue tracks it |
| [ADR-205](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-205-separate-draft-evidence-generation-signing-and-field-authority.md) Draft, evidence, generation, signing and field authority | Cited for design requirements only (not in eFlow's adoption row) | Proposed | none required |
| [ADR-208](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-208-typed-evidence-per-target-operation-and-artifact.md) Typed evidence per target, operation and artifact | Cited for evidence and pass/fail semantics (not in eFlow's adoption row) | Proposed | none required |
| [ADR-209](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-209-envirosense-first-reference-product.md) EnviroSense first reference product | Cited: ADR-209 says eFlow's example flow fits a sensor-to-event pipeline | Proposed | none required |

The local consequence that ADR-207 records for eFlow is: "Current role narrowed to host authoring; device code generation is a Z0 artifact." Baseline ADR-106 ("eFlow workflows") is kept and extended by ADR-207 per the organisation crosswalk.

## Contracts produced and consumed

| Contract | eFlow's role | Current state |
| --- | --- | --- |
| EC14 Agent and context | Producer and authority; the contract index lists producers eFlow, eVera, eDB and eSyncBridge-Agents and consumers eSec and gateway units | No EC14 artifact exists in this repository; `current_schema_ref` is "none" in the contract index. See [DATA-FLOW.md](DATA-FLOW.md#target-state-v1021) |
| EC07 Component release | Producer ("each producer repository") | No release, component manifest or SBOM ([DEPENDENCY-GRAPH.md](DEPENDENCY-GRAPH.md#target-state-v1021)) |
| EC06 Test receipt | Domain owner for its own test evidence | CI job logs only ([DATA-FLOW.md](DATA-FLOW.md#provenance-and-evidence-records)) |
| EC10 Observation, request and result | Not listed for eFlow; relevant to the ADR-209 sensor-to-event pipeline | No node emits EC10 records today |
| EC17 Status and error | Producer "all runtime components" | eFlow is not a runtime component today; its verdict shape is local ([ERROR-HANDLING.md](ERROR-HANDLING.md#error-model-and-codes)) |
| Flow document format (repository-local) | Producer | [`schema/eflow-flow.schema.json`](../../schema/eflow-flow.schema.json); no EC row covers it (EI29) |
| `eflow_validate` verdict (repository-local) | Producer | [`eflow/mcp_tools.py`](../../eflow/mcp_tools.py) `TOOL_DEFINITION`; no EC row covers it and EI29 does not list it (EF-GAP-21) |

## Backlog items owned

| Item | Title | eFlow's share | GitHub issue |
| --- | --- | --- | --- |
| EI14 | Optional agent/site/enterprise profile containment (P2, G9) | Owner, with eVera, eSyncBridge-Agents and eSec | [embeddedos-org/eFlow#30](https://github.com/embeddedos-org/eFlow/issues/30) |
| EI20 | eAI model admission and decomposition (P0, G3, G5) | Co-owner: receives the agent code that moves out of eAI | [embeddedos-org/eAI#199](https://github.com/embeddedos-org/eAI/issues/199) |
| EI27 | Component release-lane conformance (P1, G4) | Listed owner repository | [embeddedos-org/.github#60](https://github.com/embeddedos-org/.github/issues/60) |
| EI29 | Contract index coverage for unlisted interfaces (P1, G0) | Named interface: the eFlow flow document | [embeddedos-org/embeddedos-stack#71](https://github.com/embeddedos-org/embeddedos-stack/issues/71) |

## In-repository design documents and local ADRs

The repository has no `docs/adr/` or `decisions/` directory and no repository-local ADR at `1a40d20`. The design documents below are reconciled with this set.

| Document | What it says | Reconciliation |
| --- | --- | --- |
| [`docs/dataflow-design.md`](../dataflow-design.md) | Graph model, port types, seed registry, host interpreter sketch, target codegen contract, open questions | **Agrees.** The registry, port types, load rules and topological tick match [`eflow/interpreter.py`](../../eflow/interpreter.py). "Generate, don't interpret, on target" agrees with ADR-207's narrowing to host authoring and the Z0-artifact rule. Its codegen contract is target state (EF-GAP-03) |
| [`docs/review-note-2026-10-07.md`](../review-note-2026-10-07.md) | Review of PR #1; cites "§18.1" of a v2.0 master design: eFlow "must not grow its own scheduler/IPC (no second runtime)" and emits component manifests | **Superseded** as a status record (the prototype and tests now exist). Its §18.1 constraint **conflicts** with the v10.2.1 target under OD-9 option A (register I14, J10, G11, AO02; organisation `architecture.md` L8 "eFlow durable tasks (planned)"); it agrees with option B. Not a conflict with an org ADR text, because ADR-207 decision 3 leaves durable workflow to OD-9. Gap EF-GAP-20 |
| [`docs/wiki/`](../wiki/Home.md) (six pages) | Generated from `master` at `536045f3c983`; "no tests", "no build inputs" | **Superseded** by this set and by [`README.md`](../../README.md). Tracked as EF-GAP-15 |
| [`skills/eflow-validate/references/flow-format.md`](../../skills/eflow-validate/references/flow-format.md) | Agent-facing flow contract | **Agrees** with [`schema/eflow-flow.schema.json`](../../schema/eflow-flow.schema.json) and `load()` |
| [`AGENTS.md`](../../AGENTS.md), [`llms.txt`](../../llms.txt), [`llms-full.txt`](../../llms-full.txt) | Agent guidance and summaries | **Agrees** on layout and commands; `llms.txt` heading "draft, pre-implementation" and the "visual" wording are stale (EF-GAP-14, EF-GAP-15). `AGENTS.md` says "Do not ... introduce a second runtime"; whether that means a language runtime or a scheduler is not verified |
| [`README.md`](../../README.md) | Status, layout, quick start | **Agrees** with this set |

## Organisation design

- Package: <https://github.com/embeddedos-org/.github/tree/master/docs/ecosystem>
- End-to-end flow: <https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/end-to-end-flow.md>
- Architecture: <https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/architecture.md>
- Component catalog, capability register and flow matrix: <https://github.com/embeddedos-org/.github/tree/master/docs/ecosystem/baseline>
- Open decisions (OD-9 durable workflow owner): <https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/open-decisions.md>
- Glossary: <https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/glossary.md>
- Adoption issue: [embeddedos-org/eFlow#31](https://github.com/embeddedos-org/eFlow/issues/31)
- Backlog issues: [EI14, embeddedos-org/eFlow#30](https://github.com/embeddedos-org/eFlow/issues/30); [EI20, embeddedos-org/eAI#199](https://github.com/embeddedos-org/eAI/issues/199); [EI27, embeddedos-org/.github#60](https://github.com/embeddedos-org/.github/issues/60); [EI29, embeddedos-org/embeddedos-stack#71](https://github.com/embeddedos-org/embeddedos-stack/issues/71)

## How to keep the set current

1. When a pull request changes `eflow/`, `schema/`, `tests/` or `.github/workflows/`, check the "Current state" sections and the [subsystem coverage](#subsystem-coverage) rows that cite those paths and update them in the same pull request. A new top-level directory needs a new COMPONENT-DESIGN subsection and a coverage row.
2. After updating, change "Last verified against" in every file to the new `master` commit.
3. Re-run the path check: every path cited under "Current state" must exist at the recorded commit.
4. Lint with `npx -y markdownlint-cli2 "docs/architecture/*.md"` using the organisation `.markdownlint.json` (MD013 off), and parse every Mermaid block with mermaid 11.
5. When OD-9 is decided, when ADR-207 is ratified, or when the component catalog, capability register or flow matrix changes an eFlow row, update the "Target state (v10.2.1)" sections, the [traceability table](#design-flow-traceability) and the Gaps tables.
6. Open security findings are never written here; they go through private advisories (EI15).

## Gap tracking

The gaps in this set that no existing backlog item covered are tracked in [eFlow#32](https://github.com/embeddedos-org/eFlow/issues/32) (one checklist; P1 gaps have their own linked issues). Gaps found in the second pass (2026-12-16, design-flow traceability) are in the "Second pass" section of [eFlow#32](https://github.com/embeddedos-org/eFlow/issues/32); those whose fix belongs in the organisation design are tracked there by EI36 to EI40 in the [ecosystem backlog](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/backlog/ecosystem-backlog.yaml) or by open decisions OD-13 to OD-16 ([open decisions](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/open-decisions.md)). Organisation-level gaps found in the first pass became backlog items EI27 to EI35 in the [ecosystem backlog](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/backlog/ecosystem-backlog.yaml).

## Gaps

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| EF-GAP-07: no ADR-207 reference record and no repository-local ADR directory | No `decisions/` or `docs/adr/` at `1a40d20`; ADR-207 ratification table expects `decisions/RATIFY-ADR-207.md` | [eFlow#31](https://github.com/embeddedos-org/eFlow/issues/31) |
| EF-GAP-13: CODEOWNERS names an owner only for workflow files | [`.github/CODEOWNERS`](../../.github/CODEOWNERS) lists `/.github/workflows/` only | OD-7; EI12 ([embeddedos-stack#69](https://github.com/embeddedos-org/embeddedos-stack/issues/69)) |
| EF-GAP-18: no catalog cluster, register entry or build-DAG node for eFlow's implemented subsystems and planned code generator | [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#gaps) | tracked in [eFlow#32](https://github.com/embeddedos-org/eFlow/issues/32) |
| EF-GAP-19: register entries E03, E05, E10, K08, V1018 and AO06 give eFlow responsibilities that the architecture ownership row, adoption map and backlog do not carry | [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#gaps) | tracked in [eFlow#32](https://github.com/embeddedos-org/eFlow/issues/32) |
| EF-GAP-20: the review note's "no own scheduler" constraint conflicts with the register's eFlow task-runtime entries under OD-9 option A, and OD-9's evidence does not record it | [`docs/review-note-2026-10-07.md`](../review-note-2026-10-07.md) "What the PR changes"; register I14, J10, G11, AO02; OD-9 "Evidence" | tracked in [eFlow#32](https://github.com/embeddedos-org/eFlow/issues/32) |

Gap numbers (EF-GAP-nn) are local to this set; each gap is listed in the file it belongs to.
