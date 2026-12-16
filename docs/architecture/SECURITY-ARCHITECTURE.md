# eFlow: Security architecture

- Status: Proposed
- Last verified against: master at 1a40d20
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

This file describes assets, trust boundaries, controls that exist and controls the organisation design requires. Open security findings are tracked through private security advisories (backlog item EI15); this document does not describe them. To report a suspected vulnerability, follow [`README.md`](../../README.md) ("Contributing"): use GitHub's private security advisory workflow, not a public issue.

## Assets

| Asset | Why it matters | Where it lives today |
| --- | --- | --- |
| Flow documents | They define what an embedded application does; in the target design they become generated device code, a Z0 artifact | [`eflow/flows/`](../../eflow/flows/), caller-supplied files and MCP arguments |
| Validation verdicts | Agents and CI decide whether to run or emit a flow based on `ok` | [`eflow/cli.py`](../../eflow/cli.py), [`eflow/mcp_tools.py`](../../eflow/mcp_tools.py) |
| Flow schema and node registry | Define what a valid flow is | [`schema/eflow-flow.schema.json`](../../schema/eflow-flow.schema.json), `REGISTRY` in [`eflow/interpreter.py`](../../eflow/interpreter.py) |
| MCP registry identity | Name and version under which agent hosts discover the server | [`server.json`](../../server.json) |
| Source and CI configuration | Integrity of everything above | [`eflow/`](../../eflow/), [`.github/workflows/`](../../.github/workflows/ci.yml) |
| Target assets (not present) | Generated device code (Z0), EC14 agent manifests and task budgets, durable task state | none yet (EI14, EI20) |

## Trust boundaries and zones

ADR-207 defines seven trust zones. eFlow is host-only today; by the glossary definition its current use (authoring, CI and simulation) falls in Z5. This mapping is this set's reading of the design, not a ratified assignment. The target zones are Z2 for durable workflow (if OD-9 selects eFlow), the Z3 boundary for `eos-mcpd` (with eSec), and Z0 for generated device code (organisation `architecture.md` §5.1 and §5.3).

```mermaid
flowchart LR
  subgraph Z5["Z5 engineering, CI and simulation (current use)"]
    CALLER["CLI caller"] -->|"path to one flow file"| CLI["eflow CLI"]
    MCPC["MCP client process"] -->|"stdio: flow document only"| SRV["eflow MCP server (validate only)"]
    CLI --> CORE["validator and simulator"]
    SRV --> CORE
    PRCODE["Pull-request code"] -->|"approval gate"| CI["ci.yml jobs (contents: read)"]
  end
  CORE -.->|"target: generated code, Z0 artifact"| Z0["Z0 device controller"]
  CORE -.->|"target, if OD-9 selects eFlow"| Z2["Z2 durable workflow"]
  SRV -.->|"target: eos-mcpd, with eSec"| Z3["Z3 boundary"]
```

| Boundary | What crosses it | Control today |
| --- | --- | --- |
| CLI caller to eFlow | A file path chosen by the caller; JSON bytes | The CLI reads only the named file and writes only to stdout and stderr ([`eflow/cli.py`](../../eflow/cli.py)) |
| MCP client to MCP server | Newline-delimited JSON-RPC messages over the server's own stdin and stdout | The tool accepts the flow document, never a host path, and validates only ([`eflow/mcp_tools.py`](../../eflow/mcp_tools.py) docstring and `TOOL_DEFINITION`) |
| Pull-request contributions to CI | Untrusted code in pull requests | CI/CD jobs wait for an approving review ([`.github/workflows/ci.yml`](../../.github/workflows/ci.yml), job `approval`) |
| Repository to organisation workflow policy | Workflow files | Workflow guard job and CODEOWNERS review of `/.github/workflows/` ([`.github/workflows/ci.yml`](../../.github/workflows/ci.yml), [`.github/CODEOWNERS`](../../.github/CODEOWNERS)) |

### Zone placement per subsystem

| Subsystem | Zone today (this set's reading) | Zone in the target design | Source |
| --- | --- | --- | --- |
| CLI, validator, simulator ([`eflow/cli.py`](../../eflow/cli.py), [`eflow/interpreter.py`](../../eflow/interpreter.py)) | Z5 (engineering, CI, simulation) | Z5 for authoring; Z2 for a durable workflow unit if OD-9 selects eFlow | glossary Z5; organisation `architecture.md` §5.1; OD-9 |
| MCP server and `eflow_validate` ([`eflow/mcp_server.py`](../../eflow/mcp_server.py), [`eflow/mcp_tools.py`](../../eflow/mcp_tools.py)) | Z5, as an engineering tool started by a local MCP client | Not placed: the design names only the runtime `eos-mcpd` at the Z3 boundary (EF-GAP-21) | organisation `architecture.md` gateway unit table; register AO07 |
| Generated device code (planned) | none | Z0 artifact, subject to the controller's own checks | organisation `architecture.md` §5.3; ADR-207 ratification table |
| Agent code moved from eAI (EI20) | none | Z3, with Z3 admission (EI14) | ADR-207 decision 4; organisation `architecture.md` §5.3 |
| CI ([`.github/workflows/`](../../.github/workflows/ci.yml)) | Z5 pull-request CI identity | Z5; no signing identity in pull-request CI | end-to-end flow authority table; ADR-205 decision 8 |

In `diagrams/06-runtime.mmd` eFlow appears as the candidate owner of node `WF` (Z2) and, through `eos-mcpd`, beside node `AGT` (Z3). In `baseline/diagrams/04-daemon-readiness.mmd` the optional `eos-workflowd` (`W`) starts after `eos-trustd` (`T`) and `eos-eventd` (`E`), and the optional MCP adapter (`C`) starts after `W`; none of these units exists. `diagrams/04-hardware-authorization.mmd` does not apply: eFlow generates no hardware artifact, and its planned C output is not a hardware authorization.

## Forbidden flows to deny

The baseline flow matrix lists flow F28 to flow F34 as forbidden ("DENY"). The end-to-end flow authority table assigns flow F28 and flow F33 (with flow F13 and flow F26) to "Workflow and agents". Each row below is a control the design requires of eFlow's target role; none is claimed as implemented, and none is a statement about the current code.

| Flow | Forbidden path | Negative acceptance in the flow matrix | How it applies to eFlow | Host control that exists today |
| --- | --- | --- | --- | --- |
| flow F28 | Z3 any to Z0 output or driver | Direct access negative test | Agent code moved into eFlow and `eos-mcpd` must have no path to a HAL or actuator; ADR-207 integration fixture in eFlow `ci.yml` (EI09, EI14, EC14) | Actuator nodes only append to an in-memory log (`_Node.step`, [`eflow/interpreter.py`](../../eflow/interpreter.py)); the MCP modules import only validation ([`eflow/mcp_tools.py`](../../eflow/mcp_tools.py)) |
| flow F29 | Z3 any to Z1 key export or audit delete | No raw keys or audit deletion | eFlow agents and the workflow unit hold no keys and never delete audit records (flow F17 is append-only) | eFlow holds no keys and writes no files ([DATA-FLOW.md](DATA-FLOW.md#persistence)) |
| flow F30 | Z2 ordinary or Z3 any to Z4 activation or slot write | No maintenance access without a separate role | An ordinary workflow cannot activate updates (flow F18 needs a separate maintenance approval) | No update or install code in [`eflow/`](../../eflow/) |
| flow F31 | Z5 coding agent or CI identity to Z5 production signing key | Self-sign or self-approve rejected | eFlow CI and any agent using the `eflow-validate` skill never reach a signing key | Workflow permissions `contents: read`; approval gate; no signing step ([`.github/workflows/ci.yml`](../../.github/workflows/ci.yml)) |
| flow F32 | Z6 cloud or fleet to Z0 actuator | Remote command bypass fails | Generated Z0 code accepts commands only through the controller ingress (flow F09) | Not applicable today |
| flow F33 | Z3 model worker to an arbitrary network or device node | Sandbox negative test | Applies to model calls routed through eFlow (register V1018) | No network code in [`eflow/`](../../eflow/) |
| flow F34 | MQTT any topic to Z0 raw actuation | Broker acknowledgement or retained command is not permission | Applies to generated Z0 code only if it consumes MQTT | Not applicable today |

```mermaid
flowchart LR
  subgraph Z3["Z3 agents and MCP (target, incl. eos-mcpd)"]
    AG["Agent code from eAI"]
    MCPD["eos-mcpd"]
  end
  subgraph Z2["Z2 (target if OD-9 A)"]
    WF["Durable workflow"]
  end
  AG -->|"flow F13 proposal only"| WF
  MCPD -->|"flow F13"| WF
  AG -.-x|"flow F28 DENY"| OUT["Z0 output or driver"]
  AG -.-x|"flow F29 DENY"| KEYS["Z1 keys, audit delete"]
  WF -.-x|"flow F30 DENY"| UPD["Z4 activation"]
  CI["Z5 eFlow CI, coding agents"] -.-x|"flow F31 DENY"| SIGN["Z5 signing key"]
```

## Identities, keys and signing

eFlow holds no keys, signs nothing and has no identity of its own at runtime. There is no release, so no release signature exists (no `release.yml`, no tags at `1a40d20`). In the target design:

- release signing runs only in allowlisted workflows, and signing identities are not available to pull-request CI (ADR-205 decision 8);
- drafts and previews are labelled unapproved; generated output is not an authorisation (ADR-205 decision 1);
- no autonomous agent invokes an irreversible operation such as programming, erasing or signing (ADR-205 decision 9);
- identity for any eFlow runtime unit comes from eSec; no repository-local identity authority is used in a profile (ADR-207 decision 8).

## Supply-chain controls

| Control | Status | Evidence |
| --- | --- | --- |
| No third-party runtime dependency (standard library only) | Present | [`README.md`](../../README.md); imports in [`eflow/`](../../eflow/) |
| Workflow allowlist enforced by a guard job | Present | [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) job `workflow-guard`; [`AGENTS.md`](../../AGENTS.md) |
| Least-privilege workflow token (`permissions: contents: read` at workflow level) | Present | [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml), [`.github/workflows/pr-policy.yml`](../../.github/workflows/pr-policy.yml) |
| Linked-issue policy grader pinned by commit SHA | Present | [`.github/workflows/pr-policy.yml`](../../.github/workflows/pr-policy.yml) |
| Checkout without persisted credentials in the path-filter job | Present | [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) job `changes` |
| Registry manifest version checked in CI | Present | [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) job `server-json` |
| Component release with checksums, SBOM, provenance and signature | Required by the design; no release exists | End-to-end flow, minimum path for an independent tool or component; ADR-205 decision 8 |

## Controls present today

| Control | Path |
| --- | --- |
| Validate before run: `run` executes only a flow that passes both validation layers | [`eflow/cli.py`](../../eflow/cli.py) `run_command`; [`tests/test_cli_run.py`](../../tests/test_cli_run.py) |
| MCP tool is read-only: annotation `readOnlyHint: true`, takes a document not a path, and the MCP modules import only the validation function | [`eflow/mcp_tools.py`](../../eflow/mcp_tools.py), [`eflow/mcp_server.py`](../../eflow/mcp_server.py); [`tests/test_mcp_tools.py`](../../tests/test_mcp_tools.py) |
| Fail-closed parsing: unreadable, non-UTF-8 or non-JSON input yields `ok: false`, exit 2 | [`eflow/cli.py`](../../eflow/cli.py); [`tests/test_cli_validate.py`](../../tests/test_cli_validate.py) |
| Strict document shape: no extra keys, typed fields, node-type pattern, port-reference pattern | [`eflow/cli.py`](../../eflow/cli.py) `validate_structure`; [`schema/eflow-flow.schema.json`](../../schema/eflow-flow.schema.json) (`additionalProperties: false`) |
| Semantic rules at load: known node types only, typed ports, one driver per input, parameter range checks, acyclic graph | [`eflow/interpreter.py`](../../eflow/interpreter.py) `load`, `_check_params` |
| Host simulation drives no hardware: actuator and console nodes only append to an in-memory log | [`eflow/interpreter.py`](../../eflow/interpreter.py) `_Node.step` |
| Curated palette: new node domains need a maintainer's sign-off | [`docs/dataflow-design.md`](../dataflow-design.md) |
| Approval-gated CI on pull requests | [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) |

## Controls the design requires

These are design requirements for eFlow's target role, stated generically. None is claimed as implemented.

| Requirement | Source |
| --- | --- |
| No direct route from a workflow, agent, MCP tool or model to a HAL or actuator; the device controller independently checks mode, sensor state, bounds, epoch and deadline | ADR-207 decision 2 |
| Workflow and eSec jointly decide whether a request is allowed; approval is tied to the actual arguments | ADR-207 decision 2; organisation `architecture.md` §5.2 "Agent tools" |
| Agents and MCP adapters in Z3 enter a profile only with a separate identity, a tool allowlist, no ambient credentials, token, spend, time and device budgets, and boundary tests | EI14; organisation `architecture.md` §5.3 "Z3 admission" |
| Child tasks cannot enlarge parent authority; durable tasks reconcile unknown outcomes instead of replaying | organisation `architecture.md` §5.4 "Agents"; EI14 |
| EC14 negative tests for prompt injection, tool authority escalation, blind replay and stale context | contract index, EC14 `negative_test` |
| Integration fixture showing an agent or MCP tool call cannot cause a device command without an eSec decision and a controller check | ADR-207 Verification table (eFlow and eos `ci.yml`); EI09, EI14 |
| Isolation claims need enforcement (MPU, MMU, IOMMU, ACL or equivalent) plus tests; names and process boundaries alone are not isolation evidence | ADR-207 decision 10 |
| Generated device code is a Z0 artifact and carries traceability to its source flow | organisation `architecture.md` §5.3; [`docs/dataflow-design.md`](../dataflow-design.md) "Codegen contract (target)"; ADR-205 decision 1 |
| A component enters a profile only after its open P0 and P1 security work is closed or owner-accepted | ADR-207 decision 9 |

## Current state

eFlow is a host-only tool: no network listener, no persistence, no keys, no third-party runtime dependency, and one MCP tool that only validates ([`eflow/`](../../eflow/), [`server.json`](../../server.json)). Repository protections are those of the organisation CI policy: approval-gated CI, read-only workflow tokens, a workflow allowlist guard and CODEOWNERS review of workflow files.

## Target state (v10.2.1)

If OD-9 selects eFlow, eFlow becomes part of the gateway decision path (Z2) between `eos-apid`, eSec policy and `eos-deviced`, and co-owns the `eos-mcpd` Z3 boundary with eSec. Every requirement in [Controls the design requires](#controls-the-design-requires) then applies to a running unit, with negative tests in `ci.yml`. Under OD-9 option B, eFlow stays in Z5 as an authoring and code-generation tool, and the requirements on generated Z0 artifacts and ADR-205 still apply.

## Gaps

Only gaps that are not security findings are listed.

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| EF-GAP-04: the design does not say how eFlow ships Z2 workflow and Z3 agent or MCP parts with separate identities | organisation `architecture.md` §5.1, §5.3 and gateway unit table; ADR-207 decision 4 | EI14 ([eFlow#30](https://github.com/embeddedos-org/eFlow/issues/30)) |
| EF-GAP-06: the ADR-207 integration fixture has no job in `ci.yml` yet | [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml); ADR-207 Verification table | EI14 ([eFlow#30](https://github.com/embeddedos-org/eFlow/issues/30)) |
| EF-GAP-21: the implemented engineering-plane MCP server and its `eflow_validate` tool surface have no zone or plane placement and no contract row; the design places MCP only as the runtime `eos-mcpd` (Z3), EI30 does not list eFlow in its zone list, and EI29 lists the eFlow flow document and the EoSim MCP surfaces but not this tool. The plane assignment alone is covered by EI30's criterion that the adoption map gives every repository a layer or plane; the zone and contract placement of this tool surface is not | [`eflow/mcp_server.py`](../../eflow/mcp_server.py), [`eflow/mcp_tools.py`](../../eflow/mcp_tools.py), [`server.json`](../../server.json); organisation `architecture.md` §5.3 and gateway unit table; backlog EI29 and EI30 acceptance criteria | tracked in [eFlow#32](https://github.com/embeddedos-org/eFlow/issues/32) |
| EF-GAP-02: no EC14 agent manifest or task budget format to attach Z3 admission rules to | [`schema/eflow-flow.schema.json`](../../schema/eflow-flow.schema.json) is the only schema; contract index EC14 | EI14 ([eFlow#30](https://github.com/embeddedos-org/eFlow/issues/30)) |
