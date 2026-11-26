"""D-151: prestage-reject accounting for [HYP-DIRECTED] specs + ingest dedupe."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT / "agent", ROOT / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import hypothesis_registry as hr  # noqa: E402
import d151_dedupe_hypotheses as dd  # noqa: E402


def _seed(tmp_path, entries):
    reg = tmp_path / "hypothesis_registry.json"
    reg.write_text(json.dumps(entries, ensure_ascii=False), encoding="utf-8")
    return reg


def _hyp(hid, topic, factors, status="testing", cyc=1):
    return {"id": hid, "topic": topic, "hypothesis": topic, "factors": factors,
            "status": status, "created_cycle": cyc}


def _sync(reg, cyc, validated=(), rejected=()):
    # isolate ingest sources: point them at nonexistent files
    orig = hr.ingest_from_sources
    hr.ingest_from_sources = lambda cycle=0, path=None: {"added": 0, "total": 0}
    try:
        return hr.sync_cycle({"cycle": cyc}, [], list(validated), list(rejected), path=reg)
    finally:
        hr.ingest_from_sources = orig


def _get(reg, hid):
    return next(e for e in hr.load_registry(path=reg) if e["id"] == hid)


def test_extract_id():
    assert hr.extract_directed_hyp_id({"rationale": "[HYP-DIRECTED] hyp_ab12: x"}) == "hyp_ab12"
    assert hr.extract_directed_hyp_id({"spec": {"rationale": "[HYP-DIRECTED] hyp_9f: y"}}) == "hyp_9f"
    assert hr.extract_directed_hyp_id("no tag") == ""


def test_prestage_reject_adds_failure_once(tmp_path):
    reg = _seed(tmp_path, [_hyp("hyp_a", "A", ["funding_crowding", "funding_momentum"]),
                           _hyp("hyp_b", "B", ["funding_crowding", "funding_momentum"])])
    hr.register_directed_spec("hyp_a", cycle=5, path=reg)
    hr.register_directed_spec("hyp_a", cycle=5, path=reg)  # same spec/cycle → once
    out = _sync(reg, 5)
    assert out["prestage_recorded"] == 1
    a = _get(reg, "hyp_a")
    assert a["failures"] == 1 and a["trials"] == 1
    assert "prestage" in hr.load_registry(path=reg)[0].get("falsified_reason", "") or a["status"] == "testing"
    # id-only: same-factor sibling untouched
    assert _get(reg, "hyp_b")["failures"] == 0
    # pending cleared → re-sync does not recount
    assert _sync(reg, 5)["prestage_recorded"] == 0


def test_three_cycles_falsify(tmp_path):
    reg = _seed(tmp_path, [_hyp("hyp_a", "A", ["f1", "f2"])])
    for c in (1, 2, 3):
        hr.register_directed_spec("hyp_a", cycle=c, path=reg)
        _sync(reg, c)
    a = _get(reg, "hyp_a")
    assert a["failures"] == 3 and a["status"] == "falsified"
    assert a["falsified_reason"].startswith("prestage:")


def test_final_reject_not_double_counted(tmp_path):
    reg = _seed(tmp_path, [_hyp("hyp_a", "A", ["f1", "f2"])])
    hr.register_directed_spec("hyp_a", cycle=7, path=reg)
    out = _sync(reg, 7, rejected=[{"hyp_id": "hyp_a", "reason": "终审拒绝"}])
    assert out["prestage_recorded"] == 0
    assert _get(reg, "hyp_a")["failures"] == 1


def test_final_reject_by_factor_string_not_double_counted(tmp_path):
    reg = _seed(tmp_path, [_hyp("hyp_a", "A", ["f1", "f2"])])
    hr.register_directed_spec("hyp_a", cycle=8, path=reg)
    out = _sync(reg, 8, rejected=["f1+f2(OOS不足)"])
    assert out["prestage_recorded"] == 0
    assert _get(reg, "hyp_a")["failures"] == 1


def test_ingest_dedupe_by_factor_set(tmp_path):
    reg = _seed(tmp_path, [_hyp("hyp_a", "资金费率拥挤", ["funding_crowding", "funding_momentum"])])
    wh = tmp_path / "wh.json"
    wh.write_text(json.dumps([
        {"topic": "另一种说法的资金费率", "factors": ["funding_momentum", "funding_crowding"]},
        {"topic": "  资金费率拥挤 "},
        {"topic": "全新", "factors": ["x1", "x2"]},
    ], ensure_ascii=False), encoding="utf-8")
    res = hr.ingest_from_sources(cycle=2, research_briefs_path=tmp_path / "nb.json",
                                 worker_hypotheses_path=wh, audit_path=tmp_path / "na.json", path=reg)
    assert res["added"] == 1
    topics = [e["topic"] for e in hr.load_registry(path=reg)]
    assert "全新" in topics and len(topics) == 2


def test_dedupe_script_dry_run_and_apply(tmp_path):
    entries = [
        _hyp("hyp_1", "T1", ["funding_crowding", "funding_momentum"], cyc=3),
        dict(_hyp("hyp_0", "T0", ["funding_momentum", "funding_crowding"], cyc=1), trials=0),
        dict(_hyp("hyp_2", "T2", ["funding_crowding", "funding_momentum"], cyc=5), trials=2, failures=2),
        _hyp("hyp_x", "TX", ["other_a", "other_b"]),
    ]
    reg = _seed(tmp_path, entries)
    before = reg.read_text(encoding="utf-8")
    assert dd.main(["--path", str(reg), "--dry-run"]) == 0
    assert reg.read_text(encoding="utf-8") == before
    assert not list(tmp_path.glob("*.bak_d151_*"))

    assert dd.main(["--path", str(reg)]) == 0
    assert len(list(tmp_path.glob("*.bak_d151_*"))) == 1
    data = {e["id"]: e for e in json.loads(reg.read_text(encoding="utf-8"))}
    assert data["hyp_0"]["status"] == "testing"
    assert data["hyp_0"]["trials"] == 2 and data["hyp_0"]["failures"] == 2
    for h in ("hyp_1", "hyp_2"):
        assert data[h]["status"] == "archived"
        assert data[h]["falsified_reason"] == "d151_duplicate_of:hyp_0"
    assert data["hyp_x"]["status"] == "testing"
    # idempotent
    snap = reg.read_text(encoding="utf-8")
    assert dd.main(["--path", str(reg)]) == 0
    assert reg.read_text(encoding="utf-8") == snap
