"""D-151 一次性幂等去重：按因子集合分组 hypothesis registry，同组保留最早一条。

其余条目 status=archived、falsified_reason='d151_duplicate_of:<id>'；保留者 trials/failures/
successes 取组内最大。仅处理 status in (proposed, testing) 且 factors 非空者。

用法：python trading/scripts/d151_dedupe_hypotheses.py [--path REG.json] [--dry-run]
"""
import argparse
import json
import shutil
import sys
import time
from pathlib import Path

_AGENT = Path(__file__).resolve().parents[1] / "agent"
if str(_AGENT) not in sys.path:
    sys.path.insert(0, str(_AGENT))

ACTIVE = ("proposed", "testing")


def _fset(e):
    out = set()
    for f in e.get("factors") or []:
        s = str(f or "").strip().split("@", 1)[0]
        if s:
            out.add(Path(s).stem.lower())
    return frozenset(out)


def _i(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return 0


def dedupe(items):
    """Return (new_items, report). Pure function; idempotent."""
    groups = {}
    for idx, e in enumerate(items):
        if not isinstance(e, dict) or e.get("status") not in ACTIVE:
            continue
        fs = _fset(e)
        if fs:
            groups.setdefault(fs, []).append(idx)
    report = []
    for fs, idxs in groups.items():
        if len(idxs) < 2:
            continue
        idxs.sort(key=lambda i: (_i(items[i].get("created_cycle")), i))
        keep = items[idxs[0]]
        for k in ("trials", "failures", "successes"):
            keep[k] = max(_i(items[i].get(k)) for i in idxs)
        for i in idxs[1:]:
            items[i]["status"] = "archived"
            items[i]["falsified_reason"] = f"d151_duplicate_of:{keep.get('id')}"
        report.append({"keep": keep.get("id"), "factors": sorted(fs),
                       "archived": [items[i].get("id") for i in idxs[1:]]})
    return items, report


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--path", default=None, help="registry json path (default: D_EVOLUTION/hypothesis_registry.json)")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    if a.path:
        p = Path(a.path)
    else:
        import config
        p = Path(config.D_EVOLUTION) / "hypothesis_registry.json"
    if not p.exists():
        print(json.dumps({"ok": False, "error": f"not found: {p}"}, ensure_ascii=False))
        return 1
    raw = json.loads(p.read_text(encoding="utf-8") or "[]")
    wrapped = isinstance(raw, dict)
    items = (raw.get("hypotheses") or raw.get("items") or []) if wrapped else raw
    items, report = dedupe(list(items))
    n_arch = sum(len(r["archived"]) for r in report)
    out = {"ok": True, "dry_run": a.dry_run, "path": str(p), "groups": len(report),
           "archived": n_arch, "report": report}
    if not a.dry_run and n_arch:
        bak = p.with_name(p.name + f".bak_d151_{time.strftime('%Y%m%d_%H%M%S')}")
        shutil.copy2(p, bak)
        out["backup"] = str(bak)
        if wrapped:
            key = "hypotheses" if "hypotheses" in raw else "items"
            raw[key] = items
            data = raw
        else:
            data = items
        tmp = p.with_name(p.name + ".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(p)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
