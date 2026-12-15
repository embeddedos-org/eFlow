# eFlow: Architecture document set

- Status: Proposed
- Last verified against: master at 1a40d20
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

This directory holds the eFlow architecture set required by the organisation [architecture template](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/architecture-template.md). The [adoption map](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/adoption-map.md) assigns eFlow the **full set** variant. The adoption map names no section of the organisation `architecture.md` as a seed for this repository, so the set is written from the repository's own code and from the eFlow rows of the organisation design (ownership table, layer L8, trust zones, ADR-207 and open decision 9).

Every "Current state" section describes only what `master` contains at commit `1a40d20` and cites repository paths. Every "Target state (v10.2.1)" section describes what the organisation design asks and cites the ADR, contract, backlog item or open decision it comes from. Nothing in this set is ratified.

## Role in the ecosystem

| Field | Value | Source |
| --- | --- | --- |
| Role (adoption map) | Dataflow authoring today; durable tasks (target) | adoption map, eFlow row |
| Runtime layer | L8 Agentic workflows: "eFlow durable tasks (planned)" | organisation `architecture.md` §1.2 |
| Product family | EoS Intelligence | organisation `architecture.md` §1.1 |
| Trust zones named for eFlow | Z2 (durable workflow, if open decision OD-9 selects eFlow); Z3 boundary (`eos-mcpd`, shared with eSec); generated device code is a Z0 artifact | organisation `architecture.md` §5.1 and §5.3, ADR-207 ratification table |
| Current role in code | Host-only Python prototype, version 0.1.0: flow schema, two-layer validator, deterministic tick simulator, validate-before-run CLI and a stdio MCP server with one read-only tool | [`eflow/__init__.py`](../../eflow/__init__.py), [`README.md`](../../README.md) |

eFlow is not a physical actuator owner and not the ebuild compile scheduler (organisation `architecture.md`, ownership table, "Must not own" column).

## Audited maturity

**Alpha**, from the Phase 1 audit of 2026-12-15 as printed in the adoption map. This set does not raise or lower that rating. The repository itself labels the code "Prototype (v0.1.0), host-side only" in [`README.md`](../../README.md).

## Document index

| File | What it covers |
| --- | --- |
| [SYSTEM-OVERVIEW.md](SYSTEM-OVERVIEW.md) | Purpose, scope, context diagram, build targets |
| [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md) | Modules, public interfaces, node registry, extension points |
| [DATA-FLOW.md](DATA-FLOW.md) | Flow documents, verdicts, sink logs, persistence, provenance |
| [DEPENDENCY-GRAPH.md](DEPENDENCY-GRAPH.md) | Runtime, test and CI dependencies; organisation neighbours; licences |
| [EXECUTION-FLOW.md](EXECUTION-FLOW.md) | Entry points, sequences, CI flow, end-to-end flow stages |
| [ERROR-HANDLING.md](ERROR-HANDLING.md) | Error model, exit codes, JSON-RPC errors, pass and fail semantics |
| [SECURITY-ARCHITECTURE.md](SECURITY-ARCHITECTURE.md) | Assets, trust boundaries, controls present and required |

```mermaid
flowchart LR
  R["README.md (this file)"] --> SO["SYSTEM-OVERVIEW"]
  SO --> CD["COMPONENT-DESIGN"]
  CD --> DF["DATA-FLOW"]
  CD --> DG["DEPENDENCY-GRAPH"]
  CD --> EF["EXECUTION-FLOW"]
  EF --> EH["ERROR-HANDLING"]
  SO --> SA["SECURITY-ARCHITECTURE"]
```

## Organisation ADRs

| ADR | eFlow's role | Ratification status | Record in this repository |
| --- | --- | --- | --- |
| [ADR-207](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-207-runtime-domains-trust-zones-and-local-control-authority.md) Runtime domains, trust zones and local control authority | ref (reference record; owns local consequences) | ADR-207 is Proposed. eFlow has not merged its reference record yet | `decisions/RATIFY-ADR-207.md` does not exist at `1a40d20`; the adoption issue tracks it |
| [ADR-205](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-205-separate-draft-evidence-generation-signing-and-field-authority.md) Draft, evidence, generation, signing and field authority | Cited for design requirements only (not in eFlow's adoption row) | Proposed | none required |
| [ADR-208](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-208-typed-evidence-per-target-operation-and-artifact.md) Typed evidence per target, operation and artifact | Cited for evidence and pass/fail semantics (not in eFlow's adoption row) | Proposed | none required |
| [ADR-209](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-209-envirosense-first-reference-product.md) EnviroSense first reference product | Cited: ADR-209 says eFlow's example flow fits a sensor-to-event pipeline | Proposed | none required |

The local consequence that ADR-207 records for eFlow is: "Current role narrowed to host authoring; device code generation is a Z0 artifact."

## Contracts produced and consumed

| Contract | eFlow's role | Current state |
| --- | --- | --- |
| EC14 Agent and context | Producer and authority (with eVera and eDB); consumers eSec and gateway units | No EC14 artifact exists in this repository; `current_schema_ref` is "none" in the contract index. See [DATA-FLOW.md](DATA-FLOW.md#target-state-v1021) |
| EC10 Observation, request and result | Not listed for eFlow; relevant to the ADR-209 sensor-to-event pipeline | No node emits EC10 records today |
| EC17 Status and error | Producer "all runtime components" | eFlow is not a runtime component today; its verdict shape is local ([ERROR-HANDLING.md](ERROR-HANDLING.md#error-model-and-codes)) |
| Flow document format (repository-local) | Producer | [`schema/eflow-flow.schema.json`](../../schema/eflow-flow.schema.json); no EC row covers it |

## Backlog items owned

| Item | Title | eFlow's share | GitHub issue |
| --- | --- | --- | --- |
| EI14 | Optional agent/site/enterprise profile containment (P2, G9) | Owner, with eVera, eSyncBridge-Agents and eSec | [embeddedos-org/eFlow#30](https://github.com/embeddedos-org/eFlow/issues/30) |
| EI20 | eAI model admission and decomposition (P0, G3, G5) | Co-owner: receives the agent code that moves out of eAI | [embeddedos-org/eAI#199](https://github.com/embeddedos-org/eAI/issues/199) |

## Repository-local ADRs

None. The repository has no `docs/adr/` or `decisions/` directory at `1a40d20`. Design intent is recorded in [`docs/dataflow-design.md`](../dataflow-design.md) (status "design document, prototype implemented") and one dated review note, [`docs/review-note-2026-10-07.md`](../review-note-2026-10-07.md).

## Organisation design

- Package: <https://github.com/embeddedos-org/.github/tree/master/docs/ecosystem>
- End-to-end flow: <https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/end-to-end-flow.md>
- Architecture: <https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/architecture.md>
- Open decisions (OD-9 durable workflow owner): <https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/open-decisions.md>
- Glossary: <https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/glossary.md>
- Adoption issue: [embeddedos-org/eFlow#31](https://github.com/embeddedos-org/eFlow/issues/31)
- Backlog issues: [EI14, embeddedos-org/eFlow#30](https://github.com/embeddedos-org/eFlow/issues/30); [EI20, embeddedos-org/eAI#199](https://github.com/embeddedos-org/eAI/issues/199)

## How to keep the set current

1. When a pull request changes `eflow/`, `schema/`, `tests/` or `.github/workflows/`, check the "Current state" sections that cite those paths and update them in the same pull request.
2. After updating, change "Last verified against" in every file to the new `master` commit.
3. Re-run the path check: every path cited under "Current state" must exist at the recorded commit.
4. Lint with `npx -y markdownlint-cli2 "docs/architecture/*.md"` using the organisation `.markdownlint.json` (MD013 off).
5. When OD-9 is decided, or when ADR-207 is ratified, update the "Target state (v10.2.1)" sections and the Gaps tables.
6. Open security findings are never written here; they go through private advisories (EI15).

## Gap tracking

The gaps in this set that no existing backlog item covered are tracked in [eFlow#32](https://github.com/embeddedos-org/eFlow/issues/32) (one checklist; P1 gaps have their own linked issues). Organisation-level gaps found in the same pass became backlog items EI27 to EI35 in the [ecosystem backlog](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/backlog/ecosystem-backlog.yaml).

## Gaps

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| EF-GAP-07: no ADR-207 reference record and no repository-local ADR directory | No `decisions/` or `docs/adr/` at `1a40d20`; ADR-207 ratification table expects `decisions/RATIFY-ADR-207.md` | [eFlow#31](https://github.com/embeddedos-org/eFlow/issues/31) |
| EF-GAP-13: CODEOWNERS names an owner only for workflow files | [`.github/CODEOWNERS`](../../.github/CODEOWNERS) lists `/.github/workflows/` only | OD-7; EI12 ([embeddedos-stack#69](https://github.com/embeddedos-org/embeddedos-stack/issues/69)) |

Gap numbers (EF-GAP-nn) are local to this set; each gap is listed in the file it belongs to.
