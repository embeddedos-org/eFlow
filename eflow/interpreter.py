# SPDX-License-Identifier: MIT
"""Host-side dataflow interpreter (prototype v1).

Implements the graph model from docs/dataflow-design.md:

- ``load(flow)`` validates node ids, node types, ports, edge types, and
  acyclicity, then returns ``(nodes, edges, order)``.
- ``tick(...)`` steps every node once, in topological order.
- ``run_flow(flow, ticks)`` drives a whole simulation and returns the sink log.

Deterministic: the same graph + the same tick count always produce the
same outputs, so EoSim can replay flows tick-for-tick.
"""

from __future__ import annotations

import heapq
import json
import math
import sys
import warnings
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Dict, List, Tuple

FLOW_VERSION = 1

# Port types (v1): float, int, bool, string, bytes, any.
_NUMERIC = {"int", "float"}


class FlowError(ValueError):
    """Raised when a flow document is invalid (bad ports, types, or a cycle)."""


@dataclass
class Port:
    name: str
    ptype: str
    direction: str  # "in" | "out"


@dataclass
class NodeSpec:
    """A node type's static shape: its ports and known params."""

    ntype: str
    inputs: Dict[str, str] = field(default_factory=dict)  # port -> ptype
    outputs: Dict[str, str] = field(default_factory=dict)
    known_params: frozenset = field(default_factory=frozenset)


# Seed registry from docs/dataflow-design.md.
REGISTRY: Dict[str, NodeSpec] = {
    "sensor.tmp117": NodeSpec(
        "sensor.tmp117", {}, {"out": "float"},
        frozenset({"addr", "rate_hz", "unit"})),
    "filter.moving_avg": NodeSpec(
        "filter.moving_avg", {"in": "float"}, {"out": "float"},
        frozenset({"window"})),
    "logic.threshold": NodeSpec(
        "logic.threshold", {"in": "float"}, {"out": "bool"},
        frozenset({"level", "hysteresis"})),
    "actuator.pwm_fan": NodeSpec(
        "actuator.pwm_fan", {"duty": "float"}, {},
        frozenset({"pin", "freq_hz"})),
    "actuator.gpio_led": NodeSpec(
        "actuator.gpio_led", {"on": "bool"}, {},
        frozenset({"pin"})),
    "debug.console": NodeSpec(
        "debug.console", {"in": "any"}, {},
        frozenset()),
}


def _types_compatible(src: str, dst: str) -> bool:
    if src == dst:
        return True
    if src in _NUMERIC and dst in _NUMERIC:
        return True  # int -> float and float -> int are numeric
    if src == "any" or dst == "any":
        warnings.warn(
            f"'any' port in edge ({src} -> {dst}); type safety is weakened",
            stacklevel=4,
        )
        return True
    return False


def _is_number(value: Any) -> bool:
    # bool is an int subclass in Python, but true/false is not a number here.
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(float(value))
    except OverflowError:  # an int too large for a float
        return False


# Upper bound for filter.moving_avg "window". deque(maxlen=...) raises
# OverflowError above the platform's ssize_t; 2**31 - 1 fits everywhere.
_MAX_WINDOW = 2**31 - 1


def _check_params(node_id: str, ntype: str, params: Dict[str, Any],
                   known_params: frozenset) -> None:
    """Reject unknown param names and unusable values at load time.

    Unknown params are silently ignored at runtime (the default kicks in),
    so a typo like ``windw`` gives the wrong behaviour with no warning.
    Bad values are caught here too: window 0 divides by zero on the first
    tick, and a negative or non-integer window or a non-numeric level
    raises a bare ValueError/TypeError, so ``eflow validate`` and
    ``eflow run`` crash instead of reporting the error.
    """
    unknown = set(params) - known_params
    if unknown:
        raise FlowError(
            f"node {node_id!r}: unknown param(s) {sorted(unknown)} "
            f"for type {ntype!r} (known: {sorted(known_params)})")
    if ntype == "filter.moving_avg" and "window" in params:
        window = params["window"]
        if not (isinstance(window, int) and not isinstance(window, bool)
                and 1 <= window <= _MAX_WINDOW):
            raise FlowError(
                f"node {node_id!r}: param 'window' must be an integer from 1 "
                f"to {_MAX_WINDOW}, got {window!r}")
    if ntype == "logic.threshold":
        for key in ("level", "hysteresis"):
            if key in params and not _is_number(params[key]):
                raise FlowError(
                    f"node {node_id!r}: param {key!r} must be a finite "
                    f"number, got {params[key]!r}")


class _Node:
    """A live node instance: params + per-tick private state."""

    def __init__(self, node_id: str, spec: NodeSpec, params: Dict[str, Any]):
        _check_params(node_id, spec.ntype, params, spec.known_params)
        self.id = node_id
        self.spec = spec
        # Snapshot: load() validated this mapping, but the caller still owns
        # it. Keeping the caller's object would let a later mutation put an
        # unvalidated param into the node.
        self.params = dict(params)
        self._window: deque = deque(maxlen=params.get("window", 8))
        self._last_bool = False

    def step(self, inputs: Dict[str, Any], tick: int,
             log: Dict[str, List[Any]]) -> Dict[str, Any]:
        ntype = self.spec.ntype
        if ntype == "sensor.tmp117":
            # Host simulation of the TMP117: deterministic slow thermal wave.
            # On target this node is replaced by the I2C driver read.
            value = 25.0 + 5.0 * math.sin(tick * 0.5)
            return {"out": value}
        if ntype == "filter.moving_avg":
            self._window.append(float(inputs["in"]))
            return {"out": sum(self._window) / len(self._window)}
        if ntype == "logic.threshold":
            level = float(self.params.get("level", 25.0))
            hyst = float(self.params.get("hysteresis", 1.0))
            v = float(inputs["in"])
            if v > level + hyst / 2:
                self._last_bool = True
            elif v < level - hyst / 2:
                self._last_bool = False
            return {"out": self._last_bool}
        if ntype == "actuator.pwm_fan":
            log.setdefault("pwm_fan", []).append(
                (self.params.get("pin"), float(inputs["duty"])))
            return {}
        if ntype == "actuator.gpio_led":
            log.setdefault("gpio_led", []).append(
                (self.params.get("pin"), bool(inputs["on"])))
            return {}
        if ntype == "debug.console":
            log.setdefault("console", []).append(inputs["in"])
            return {}
        raise FlowError(f"no step() for node type {ntype!r}")  # pragma: no cover


def _parse_port(ref: str, node_id: str, nodes: Dict[str, _Node],
                direction: str) -> Tuple[str, str]:
    """Split '<node-id>:<port>' and validate the node and port exist."""
    if ":" not in ref:
        raise FlowError(f"edge on {node_id}: malformed port ref {ref!r}")
    nid, port = ref.split(":", 1)
    if nid not in nodes:
        raise FlowError(f"edge on {node_id}: unknown node {nid!r}")
    ports = (nodes[nid].spec.inputs if direction == "in"
             else nodes[nid].spec.outputs)
    if port not in ports:
        raise FlowError(
            f"edge on {node_id}: node {nid!r} has no {direction} port {port!r}")
    return nid, port


def load(flow: Dict[str, Any]) -> Tuple[Dict[str, _Node], List[Tuple[str, str, str, str]], List[str]]:
    """Validate a flow document; return (nodes, edges, topo order).

    Edges are (src_id, src_port, dst_id, dst_port). Raises FlowError on
    duplicate ids, unknown types, bad ports, type mismatches, an input
    port with no edge or more than one, or cycles (the cycle path is
    included in the message).
    """
    version = flow.get("version")
    if isinstance(version, bool) or version != FLOW_VERSION:
        raise FlowError(
            f"unsupported flow version {version!r} "
            f"(interpreter supports {FLOW_VERSION})")

    nodes: Dict[str, _Node] = {}
    for n in flow.get("nodes", []):
        nid = n["id"]
        if nid in nodes:
            raise FlowError(f"duplicate node id {nid!r}")
        spec = REGISTRY.get(n.get("type"))
        if spec is None:
            raise FlowError(f"node {nid!r}: unknown type {n.get('type')!r}")
        nodes[nid] = _Node(nid, spec, n.get("params", {}))

    edges: List[Tuple[str, str, str, str]] = []
    driven: Dict[Tuple[str, str], str] = {}  # (dst, port) -> driving 'from'
    for e in flow.get("edges", []):
        src_id, src_port = _parse_port(e["from"], "edge", nodes, "out")
        dst_id, dst_port = _parse_port(e["to"], "edge", nodes, "in")
        if (dst_id, dst_port) in driven:
            # tick() keeps one value per input port, so a second edge would
            # silently replace the first one's value on every tick.
            raise FlowError(
                f"node {dst_id!r}: input port {dst_port!r} is driven by more "
                f"than one edge ({driven[(dst_id, dst_port)]!r} and "
                f"{e['from']!r})")
        driven[(dst_id, dst_port)] = e["from"]
        stype = nodes[src_id].spec.outputs[src_port]
        dtype = nodes[dst_id].spec.inputs[dst_port]
        if not _types_compatible(stype, dtype):
            raise FlowError(
                f"edge {e['from']!r} -> {e['to']!r}: "
                f"type mismatch ({stype} -> {dtype})")
        edges.append((src_id, src_port, dst_id, dst_port))

    order = _topo_sort(nodes, edges)

    # Every input port must be driven by exactly one edge — an unconnected
    # input is a flow authoring error, and failing at load beats a KeyError
    # mid-tick.
    for nid, node in nodes.items():
        for port in node.spec.inputs:
            if (nid, port) not in driven:
                raise FlowError(
                    f"node {nid!r}: input port {port!r} has no incoming edge")

    return nodes, edges, order


def _topo_sort(nodes: Dict[str, _Node],
               edges: List[Tuple[str, str, str, str]]) -> List[str]:
    deps: Dict[str, set] = {nid: set() for nid in nodes}
    rdeps: Dict[str, set] = {nid: set() for nid in nodes}
    for src, _sp, dst, _dp in edges:
        deps[dst].add(src)
        rdeps[src].add(dst)
    order: List[str] = []
    # Min-heap of ready ids: always place the smallest ready id next, so the
    # order is deterministic. A heap keeps that O(log V) per node; popping
    # the front of a re-sorted list made wide flows quadratic.
    ready = [nid for nid, d in deps.items() if not d]
    heapq.heapify(ready)
    while ready:
        nid = heapq.heappop(ready)
        order.append(nid)
        for nxt in rdeps[nid]:
            deps[nxt].discard(nid)
            if not deps[nxt]:
                heapq.heappush(ready, nxt)
    if len(order) != len(nodes):
        cycle = _find_cycle(deps)
        raise FlowError(
            f"flow has a cycle: {' -> '.join(cycle)} "
            f"(dataflow graphs must be DAGs)")
    return order


def _find_cycle(deps: Dict[str, set]) -> List[str]:
    """Return one cycle left over after a failed topological sort.

    ``deps`` maps each node the sort could not place to the predecessors it
    is still waiting on (placed nodes have empty sets). Those predecessors
    were not placed either, so walking from any unplaced node to one of its
    predecessors must revisit a node; the revisited stretch is a cycle.
    Nodes merely downstream of the cycle are not part of the result.
    Returned in edge direction, closed: ``[a, b, a]`` for a -> b -> a.
    """
    nid = min(n for n, d in deps.items() if d)
    walk: List[str] = []
    seen: Dict[str, int] = {}
    while nid not in seen:
        seen[nid] = len(walk)
        walk.append(nid)
        nid = min(deps[nid])
    cycle = walk[seen[nid]:]
    cycle.reverse()  # the walk follows edges backwards
    start = cycle.index(min(cycle))  # deterministic: start at the smallest id
    cycle = cycle[start:] + cycle[:start]
    return cycle + [cycle[0]]


# One entry per node, in topological order: the node id, the node, and its
# input wiring as (dst_port, (src_id, src_port)) pairs.
_Plan = List[Tuple[str, _Node, Tuple[Tuple[str, Tuple[str, str]], ...]]]


def _plan(nodes: Dict[str, _Node],
          edges: List[Tuple[str, str, str, str]],
          order: List[str]) -> _Plan:
    """Index the edges by destination once, so a tick does not have to."""
    by_dst: Dict[str, List[Tuple[str, Tuple[str, str]]]] = {}
    for src, sport, dst, dport in edges:
        by_dst.setdefault(dst, []).append((dport, (src, sport)))
    return [(nid, nodes[nid], tuple(by_dst.get(nid, ()))) for nid in order]


def _tick_planned(plan: _Plan, tick_no: int,
                  log: Dict[str, List[Any]]) -> Dict[Tuple[str, str], Any]:
    values: Dict[Tuple[str, str], Any] = {}
    for nid, node, wires in plan:
        inputs = {dport: values[src] for dport, src in wires}
        for port, v in node.step(inputs, tick_no, log).items():
            values[(nid, port)] = v
    return values


def tick(nodes: Dict[str, _Node],
         edges: List[Tuple[str, str, str, str]],
         order: List[str], tick_no: int,
         log: Dict[str, List[Any]]) -> Dict[Tuple[str, str], Any]:
    """Step every node once in topological order; return port values."""
    return _tick_planned(_plan(nodes, edges, order), tick_no, log)


def run_flow(flow: Dict[str, Any], ticks: int = 20) -> Dict[str, List[Any]]:
    """Load a flow and run it for ``ticks`` ticks; return the sink log."""
    if not isinstance(ticks, int) or isinstance(ticks, bool) or ticks < 1:
        raise FlowError(
            f"ticks must be a positive integer, got {ticks!r}")
    nodes, edges, order = load(flow)
    plan = _plan(nodes, edges, order)  # the graph is fixed for the whole run
    log: Dict[str, List[Any]] = {}
    for t in range(ticks):
        _tick_planned(plan, t, log)
    return log


def _loads(flow: Any) -> bool:
    """Whether load() gets through ``flow`` without tripping over its shape."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            load(flow)
    except (AttributeError, KeyError, TypeError):
        return False
    return True


def main(argv: List[str] | None = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="eFlow host interpreter (v1)")
    ap.add_argument("flow", help="flow JSON file")
    ap.add_argument("--ticks", type=int, default=20)
    args = ap.parse_args(argv)
    errors: List[str] = []
    try:
        with open(args.flow, encoding="utf-8") as f:
            flow = json.load(f)
    except OSError as exc:
        errors = [f"cannot read file: {exc.strerror or exc}"]
    except ValueError as exc:  # not JSON, or not UTF-8
        errors = [f"invalid JSON: {exc}"]
    else:
        try:
            log = run_flow(flow, args.ticks)
        except FlowError as exc:
            errors = [str(exc)]
        except (AttributeError, KeyError, TypeError):
            # load() expects the schema's shape; name what is wrong with it.
            # A flow that does load is not at fault, so its error is raised.
            if _loads(flow):
                raise
            # Imported here because cli imports this module.
            from .cli import validate_structure
            errors = validate_structure(flow)
            if not errors:
                raise
    if errors:
        for error in errors:
            print(f"eflow.interpreter: {args.flow}: {error}", file=sys.stderr)
        return 2

    for sink, entries in log.items():
        print(f"== {sink} ({len(entries)} samples) ==")
        for e in entries[-5:]:
            print("  ", e)
    return 0


if __name__ == "__main__":
    sys.exit(main())
