# SPDX-License-Identifier: MIT
"""Tests for the eFlow host interpreter prototype (v1)."""
import json
import math
import os

import pytest

from eflow.interpreter import FlowError, load, run_flow, tick

FLOWS = os.path.join(os.path.dirname(__file__), "..", "eflow", "flows")


def _flow(name):
    with open(os.path.join(FLOWS, name), encoding="utf-8") as f:
        return json.load(f)


def _mini(nodes, edges):
    return {"flow": "t", "version": 1, "nodes": nodes, "edges": edges}


class TestLoad:
    def test_sample_flows_load(self):
        for name in ("temp_monitor.json", "fan_control.json"):
            nodes, edges, order = load(_flow(name))
            assert len(order) == len(nodes)

    def test_topo_order_respects_edges(self):
        flow = _mini(
            [{"id": "a", "type": "sensor.tmp117", "params": {}},
             {"id": "b", "type": "filter.moving_avg", "params": {}},
             {"id": "c", "type": "debug.console", "params": {}}],
            [{"from": "a:out", "to": "b:in"},
             {"from": "b:out", "to": "c:in"}],
        )
        _, _, order = load(flow)
        assert order == ["a", "b", "c"]

    def test_topo_order_places_smallest_ready_id_first(self):
        # Determinism contract for EoSim replay: among the nodes whose
        # inputs are all placed, the smallest id always goes next, whatever
        # order the document lists nodes and edges in.
        nodes = [{"id": nid, "type": "sensor.tmp117"}
                 for nid in ("s3", "s1", "s2")]
        nodes += [{"id": nid, "type": "debug.console"}
                  for nid in ("d9", "a0", "c5")]
        edges = [{"from": "s3:out", "to": "a0:in"},
                 {"from": "s2:out", "to": "c5:in"},
                 {"from": "s1:out", "to": "d9:in"}]
        _, _, order = load(_mini(nodes, edges))
        assert order == ["s1", "d9", "s2", "c5", "s3", "a0"]

    def test_cycle_rejected_with_path(self):
        flow = _mini(
            [{"id": "a", "type": "filter.moving_avg", "params": {}},
             {"id": "b", "type": "filter.moving_avg", "params": {}}],
            [{"from": "a:out", "to": "b:in"},
             {"from": "b:out", "to": "a:in"}],
        )
        with pytest.raises(FlowError, match="cycle"):
            load(flow)

    def test_cycle_error_names_the_path_not_downstream_nodes(self):
        # a -> b -> c -> a is the cycle; d only hangs off it. The error
        # must give the path in edge order and leave d out.
        flow = _mini(
            [{"id": "a", "type": "filter.moving_avg", "params": {}},
             {"id": "b", "type": "filter.moving_avg", "params": {}},
             {"id": "c", "type": "filter.moving_avg", "params": {}},
             {"id": "d", "type": "actuator.pwm_fan", "params": {}}],
            [{"from": "b:out", "to": "c:in"},
             {"from": "c:out", "to": "a:in"},
             {"from": "a:out", "to": "b:in"},
             {"from": "c:out", "to": "d:duty"}],
        )
        with pytest.raises(FlowError) as exc:
            load(flow)
        assert "flow has a cycle: a -> b -> c -> a " in str(exc.value)
        assert "d" not in str(exc.value).split("(")[0]

    def test_cycle_error_for_a_self_loop(self):
        flow = _mini(
            [{"id": "s", "type": "sensor.tmp117", "params": {}},
             {"id": "f", "type": "filter.moving_avg", "params": {}},
             {"id": "t", "type": "logic.threshold", "params": {}}],
            [{"from": "f:out", "to": "f:in"},
             {"from": "f:out", "to": "t:in"}],
        )
        with pytest.raises(FlowError, match=r"flow has a cycle: f -> f "):
            load(flow)

    def test_unknown_node_type(self):
        flow = _mini([{"id": "a", "type": "nope.x", "params": {}}], [])
        with pytest.raises(FlowError, match="unknown type"):
            load(flow)

    def test_duplicate_id(self):
        flow = _mini(
            [{"id": "a", "type": "sensor.tmp117", "params": {}},
             {"id": "a", "type": "sensor.tmp117", "params": {}}], [])
        with pytest.raises(FlowError, match="duplicate"):
            load(flow)

    def test_bad_port_direction(self):
        # sensor.tmp117 has no *input* port "out"
        flow = _mini(
            [{"id": "a", "type": "sensor.tmp117", "params": {}},
             {"id": "b", "type": "debug.console", "params": {}}],
            [{"from": "a:out", "to": "a:out"}],
        )
        with pytest.raises(FlowError, match="no in port"):
            load(flow)

    def test_unknown_node_in_edge(self):
        flow = _mini([{"id": "a", "type": "sensor.tmp117", "params": {}}],
                     [{"from": "zzz:out", "to": "a:out"}])
        with pytest.raises(FlowError, match="unknown node"):
            load(flow)

    def test_type_mismatch_rejected(self):
        # logic.threshold emits bool; gpio_led wants bool — ok; but feeding
        # the bool into moving_avg (float) must fail.
        flow = _mini(
            [{"id": "t", "type": "logic.threshold",
              "params": {"level": 1}},
             {"id": "f", "type": "filter.moving_avg", "params": {}}],
            [{"from": "t:out", "to": "f:in"}],
        )
        with pytest.raises(FlowError, match="type mismatch"):
            load(flow)

    def test_unconnected_input_rejected(self):
        flow = _mini(
            [{"id": "c", "type": "debug.console", "params": {}}], [])
        with pytest.raises(FlowError, match="no incoming edge"):
            load(flow)

    def test_input_driven_twice_rejected(self):
        # Two edges into one input port: tick() would keep only the last
        # edge's value, so load() must reject the flow.
        flow = _mini(
            [{"id": "s", "type": "sensor.tmp117", "params": {}},
             {"id": "t", "type": "logic.threshold", "params": {}},
             {"id": "c", "type": "debug.console", "params": {}}],
            [{"from": "s:out", "to": "t:in"},
             {"from": "s:out", "to": "c:in"},
             {"from": "t:out", "to": "c:in"}],
        )
        with pytest.raises(FlowError, match="more than one edge"):
            load(flow)

    def test_bad_version_rejected(self):
        with pytest.raises(FlowError, match="version"):
            load({"flow": "t", "version": 99, "nodes": [], "edges": []})

    def test_boolean_version_rejected(self):
        flow = _mini(
            [{"id": "a", "type": "sensor.tmp117", "params": {}}],
            [],
        )
        flow["version"] = True
        with pytest.raises(FlowError, match="version"):
            load(flow)

    def test_any_port_warns(self):
        flow = _mini(
            [{"id": "a", "type": "sensor.tmp117", "params": {}},
             {"id": "c", "type": "debug.console", "params": {}}],
            [{"from": "a:out", "to": "c:in"}],
        )
        with pytest.warns(UserWarning, match="'any' port"):
            load(flow)


class TestNodes:
    def test_sensor_deterministic(self):
        log1 = run_flow(_flow("temp_monitor.json"), ticks=10)
        log2 = run_flow(_flow("temp_monitor.json"), ticks=10)
        assert log1 == log2

    def test_sensor_waveform(self):
        flow = _flow("temp_monitor.json")
        log = run_flow(flow, ticks=5)
        vals = log["console"]
        raw = [25.0 + 5.0 * math.sin(t * 0.5) for t in range(5)]
        # console sees the moving average (window=8, partial at the start)
        assert vals[0] == pytest.approx(raw[0])
        assert vals[1] == pytest.approx(sum(raw[:2]) / 2)
        assert vals[4] == pytest.approx(sum(raw[:5]) / 5)

    def test_moving_avg_smooths(self):
        # window=1 passes through; window=8 lags the wave
        f1 = _flow("temp_monitor.json")
        log = run_flow(f1, ticks=16)
        raw = [25.0 + 5.0 * math.sin(t * 0.5) for t in range(16)]
        assert log["console"][-1] == pytest.approx(sum(raw[-8:]) / 8)

    def test_threshold_hysteresis(self):
        flow = _flow("fan_control.json")
        log = run_flow(flow, ticks=40)
        states = [on for _pin, on in log["gpio_led"]]
        # wave peaks at 30 > 27.5 -> on; troughs at 20 < 26.5 -> off
        assert True in states and False in states
        # hysteresis: once on, stays on until below 26.5
        first_on = states.index(True)
        assert all(states[first_on:first_on + 3])

    def test_console_is_host_sink(self):
        log = run_flow(_flow("temp_monitor.json"), ticks=3)
        assert len(log["console"]) == 3


class TestParams:
    @staticmethod
    def _avg(window):
        return _mini(
            [{"id": "s", "type": "sensor.tmp117", "params": {}},
             {"id": "f", "type": "filter.moving_avg",
              "params": {"window": window}},
             {"id": "c", "type": "debug.console", "params": {}}],
            [{"from": "s:out", "to": "f:in"},
             {"from": "f:out", "to": "c:in"}],
        )

    @staticmethod
    def _threshold(params):
        return _mini(
            [{"id": "s", "type": "sensor.tmp117", "params": {}},
             {"id": "t", "type": "logic.threshold", "params": params},
             {"id": "c", "type": "debug.console", "params": {}}],
            [{"from": "s:out", "to": "t:in"},
             {"from": "t:out", "to": "c:in"}],
        )

    @pytest.mark.parametrize(
        "window", [0, -1, 2.5, "8", True, None, 2**31,
                   pytest.param(2**63, id="2**63"),
                   pytest.param(10**400, id="10**400")])
    def test_bad_window_rejected_at_load(self, window):
        with pytest.raises(FlowError, match="'window' must be an integer"):
            load(self._avg(window))

    def test_window_at_max_loads(self):
        nodes, _edges, _order = load(self._avg(2**31 - 1))
        assert nodes["f"]._window.maxlen == 2**31 - 1

    def test_window_one_runs(self):
        log = run_flow(self._avg(1), ticks=3)
        assert log["console"] == [
            pytest.approx(25.0 + 5.0 * math.sin(t * 0.5)) for t in range(3)]

    @pytest.mark.parametrize("params", [
        {"level": "hot"}, {"level": True}, {"level": None},
        {"level": float("nan")}, {"level": 10 ** 400}, {"hysteresis": "1"},
    ])
    def test_bad_threshold_params_rejected_at_load(self, params):
        with pytest.raises(FlowError, match="must be a finite number"):
            load(self._threshold(params))

    def test_integer_threshold_params_accepted(self):
        log = run_flow(self._threshold({"level": 25, "hysteresis": 2}),
                       ticks=3)
        assert len(log["console"]) == 3

    @pytest.mark.parametrize("ntype, params, match", [
        ("filter.moving_avg", {"windw": 3}, "unknown param.*'windw'"),
        ("filter.moving_avg", {"window": 4, "extra": 1}, "unknown param.*'extra'"),
        ("logic.threshold", {"lvl": 30}, "unknown param.*'lvl'"),
        ("actuator.pwm_fan", {"Pin": "A0"}, "unknown param.*'Pin'"),
        ("actuator.gpio_led", {"colour": "red"}, "unknown param.*'colour'"),
        ("debug.console", {"format": "hex"}, "unknown param.*'format'"),
        ("sensor.tmp117", {"bus": "i2c1"}, "unknown param.*'bus'"),
    ])
    def test_unknown_param_rejected_at_load(self, ntype, params, match):
        """A misspelled or unrecognised param must be rejected, not silently
        ignored (falling back to the default value)."""
        # Build a minimal valid flow with the target node and params.
        # Source nodes need no input edges; sink/filter nodes need a source.
        nodes = [{"id": "n", "type": ntype, "params": params}]
        edges = []
        from eflow.interpreter import REGISTRY
        spec = REGISTRY[ntype]
        if spec.inputs:
            nodes.insert(0, {"id": "src", "type": "sensor.tmp117", "params": {}})
            for port, ptype in spec.inputs.items():
                edges.append({"from": "src:out", "to": f"n:{port}"})
        with pytest.raises(FlowError, match=match):
            load(_mini(nodes, edges))

    @pytest.mark.parametrize("ntype, params", [
        # docs/dataflow-design.md:73 -- "actuator.pwm_fan ... params: pin, freq_hz"
        ("actuator.pwm_fan", {"pin": "PB3", "freq_hz": 25000}),
        # docs/dataflow-design.md:64 -- units live in params ("unit": "celsius")
        ("sensor.tmp117", {"addr": "0x48", "rate_hz": 1, "unit": "celsius"}),
    ])
    def test_documented_params_accepted(self, ntype, params):
        """Params the design document lists must load.

        The registry comment says it is seeded from docs/dataflow-design.md,
        so rejecting a param that document spells out is a regression against
        the published contract, not a stricter check.
        """
        from eflow.interpreter import REGISTRY
        nodes = [{"id": "n", "type": ntype, "params": params}]
        edges = []
        spec = REGISTRY[ntype]
        if spec.inputs:
            nodes.insert(0, {"id": "src", "type": "sensor.tmp117", "params": {}})
            for port, ptype in spec.inputs.items():
                edges.append({"from": "src:out", "to": f"n:{port}"})
        loaded, _, _ = load(_mini(nodes, edges))
        assert loaded["n"].params == params

    def test_node_params_are_snapshotted(self):
        """load() validates the caller's mapping; the node must not alias it.

        Otherwise a mutation after load() puts a param into the node that
        load() itself would reject.
        """
        params = {"level": 25}
        nodes = [{"id": "src", "type": "sensor.tmp117", "params": {}},
                 {"id": "n", "type": "logic.threshold", "params": params}]
        edges = [{"from": "src:out", "to": "n:in"}]
        loaded, _, _ = load(_mini(nodes, edges))
        node = loaded["n"]
        assert node.params is not params
        params["bogus_param"] = 1
        assert "bogus_param" not in node.params

    def test_known_params_accepted(self):
        """Params that the node type documents must be accepted."""
        flow = _mini(
            [{"id": "s", "type": "sensor.tmp117",
              "params": {"addr": "0x48", "rate_hz": 1}},
             {"id": "f", "type": "filter.moving_avg",
              "params": {"window": 4}},
             {"id": "t", "type": "logic.threshold",
              "params": {"level": 27, "hysteresis": 1}},
             {"id": "led", "type": "actuator.gpio_led",
              "params": {"pin": "PC13"}}],
            [{"from": "s:out", "to": "f:in"},
             {"from": "f:out", "to": "t:in"},
             {"from": "t:out", "to": "led:on"}],
        )
        nodes, edges, order = load(flow)
        assert len(order) == 4


class TestTick:
    def test_tick_returns_port_values(self):
        nodes, edges, order = load(_flow("temp_monitor.json"))
        vals = tick(nodes, edges, order, 0, {})
        assert vals[("temp", "out")] == pytest.approx(25.0)
