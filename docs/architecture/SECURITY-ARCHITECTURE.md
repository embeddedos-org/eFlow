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
| A component with open private P0 or P1 security findings cannot enter any profile until they are fixed or owner-accepted | ADR-207 decision 9; EI15 |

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
| EF-GAP-02: no EC14 agent manifest or task budget format to attach Z3 admission rules to | [`schema/eflow-flow.schema.json`](../../schema/eflow-flow.schema.json) is the only schema; contract index EC14 | EI14 ([eFlow#30](https://github.com/embeddedos-org/eFlow/issues/30)) |
