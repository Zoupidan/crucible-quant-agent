"""D-153: testing 假设续测（每轮再出 spec 并登记）、3 轮 prestage→falsified、名额≤2、testing 轮换。"""
import json
import sys
from pathlib import Path
from unittest import mock

AGENT = Path(__file__).resolve().parents[1] / "agent"
for _p in (str(AGENT), str(AGENT / "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import hypothesis_registry as hr  # noqa: E402
import nodes.strategy as strategy  # noqa: E402

BOTTLENECK = "瓶颈突破:OOS数学期望不足/DSR未过/盈亏比塌陷/锁定集已测过/置换p=0.095>0.02"


def _h(hid, factors, status="testing", upd=1, topic="t"):
    return {"id": hid, "topic": topic, "hypothesis": topic, "factors": factors,
            "status": status, "created_cycle": 1, "updated_cycle": upd,
            "trials": 0, "failures": 0}


def _seed(tmp_path, entries):
    reg = tmp_path / "hypothesis_registry.json"
    reg.write_text(json.dumps(entries, ensure_ascii=False), encoding="utf-8")
    return reg


def _ids(specs):
    return [hr.extract_directed_hyp_id(s) for s in specs]


def _pending(reg):
    p = reg.parent / "hyp_directed_pending.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def _sync(reg, cyc):
    with mock.patch.object(hr, "ingest_from_sources", return_value={"added": 0, "total": 0}):
        return hr.sync_cycle({"cycle": cyc}, [], [], [], path=reg)


def _live(tmp_path):
    return _seed(tmp_path, [
        _h("hyp_f0e3128269", ["session_open_drift", "funding_crowding"], upd=1),
        _h("hyp_4bbcb2e134", ["funding_crowding", "funding_momentum"], upd=1),
    ] + [_h(f"hyp_p{i}", [], status="proposed", topic=BOTTLENECK) for i in range(5)])


def test_testing_reissued_and_registered_each_cycle(tmp_path):
    reg = _live(tmp_path)
    for c in (10, 11):
        specs = strategy._directed_hypothesis_specs(cycle=c, registry_path=reg)
        assert set(_ids(specs)) == {"hyp_f0e3128269", "hyp_4bbcb2e134"}
        assert {x["hyp_id"] for x in _pending(reg) if x["cycle"] == c} == set(_ids(specs))
        _sync(reg, c)
    data = {e["id"]: e for e in hr.load_registry(path=reg)}
    assert data["hyp_f0e3128269"]["failures"] == 2
    for i in range(5):
        assert data[f"hyp_p{i}"]["status"] == "proposed"
        assert data[f"hyp_p{i}"]["factors"] == []


def test_three_prestage_cycles_falsify_then_stop(tmp_path):
    reg = _seed(tmp_path, [_h("hyp_a", ["funding_crowding", "funding_momentum"])])
    for c in (1, 2, 3):
        assert _ids(strategy._directed_hypothesis_specs(cycle=c, registry_path=reg)) == ["hyp_a"]
        _sync(reg, c)
    a = next(e for e in hr.load_registry(path=reg) if e["id"] == "hyp_a")
    assert a["status"] == "falsified" and a["failures"] == 3
    assert strategy._directed_hypothesis_specs(cycle=4, registry_path=reg) == []


def test_cap_is_two(tmp_path):
    reg = _seed(tmp_path, [
        _h("hyp_a", ["funding_crowding", "funding_momentum"]),
        _h("hyp_b", ["basis_mean_reversion", "funding_crowding"]),
        _h("hyp_c", ["pair_spread_zscore", "btc_lead_lag"]),
        _h("hyp_p", [], status="proposed", topic="Funding rate crowding"),
    ])
    specs = strategy._directed_hypothesis_specs(cycle=5, limit=10, registry_path=reg)
    assert len(specs) == 2


def test_testing_rotation_by_updated_cycle(tmp_path):
    reg = _seed(tmp_path, [
        _h("hyp_a", ["funding_crowding", "funding_momentum"], upd=1),
        _h("hyp_b", ["basis_mean_reversion", "funding_crowding"], upd=2),
        _h("hyp_c", ["pair_spread_zscore", "btc_lead_lag"], upd=3),
    ])
    seen = []
    for c in (10, 11, 12):
        ids = _ids(strategy._directed_hypothesis_specs(cycle=c, limit=1, registry_path=reg))
        assert len(ids) == 1
        seen.append(ids[0])
        _sync(reg, c)
    assert seen == ["hyp_a", "hyp_b", "hyp_c"]


def test_other_hyp_same_factor_set_still_blocked(tmp_path):
    reg = _seed(tmp_path, [
        _h("hyp_a", ["funding_crowding", "funding_momentum"]),
        _h("hyp_p", [], status="proposed", topic="Funding rate crowding"),
    ])
    assert _ids(strategy._directed_hypothesis_specs(cycle=1, registry_path=reg)) == ["hyp_a"]
