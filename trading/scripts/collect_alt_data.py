#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D-144 增量替代数据采集器（funding / OI / taker_ls / top_pos_ls / top_acct_ls / basis）。

纯 Python 3.11+ 标准库实现，不引入第三方依赖。
按标的、按数据源独立 try/except 隔离：TradFi 等无 OKX 永续或无 Binance 30d OI 的标的
失败只记录 warning 与 errors，不中断其余标的与数据源。
"""
from __future__ import annotations

import argparse
import logging
from pathlib import Path
import sys
import time
from typing import Any, Dict, Iterable, List, Optional, Union

_TRADING_DIR = Path(__file__).resolve().parent.parent
_AGENT_DIR = _TRADING_DIR / "agent"
for _p in (_AGENT_DIR, _AGENT_DIR / "nodes"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import config  # noqa: E402
import data  # noqa: E402
import state  # noqa: E402

log = logging.getLogger("collect_alt_data")

FLOW_KINDS = ("oi", "taker_ls", "top_pos_ls", "top_acct_ls")
ALL_SOURCES = ("funding",) + FLOW_KINDS + ("basis",)
MAX_ERRORS = 30


def discover_symbols(data_dir: Optional[Path] = None) -> List[str]:
    """扫描 `data/crypto_perp/1h/*.csv` 并返回按文件名排序的标的列表。"""
    base = Path(data_dir) if data_dir is not None else Path(config.D_DATA)
    perp_dir = base / "crypto_perp" / "1h"
    if not perp_dir.exists():
        return []
    return sorted(p.stem for p in perp_dir.glob("*.csv") if p.is_file() and p.stem)


def _normalize_symbols(
    symbols: Optional[Union[str, Iterable[str]]],
    data_dir: Optional[Path] = None,
) -> List[str]:
    if symbols is None:
        return discover_symbols(data_dir=data_dir)
    if isinstance(symbols, str):
        return [s.strip() for s in symbols.split(",") if s.strip()]
    return [str(s).strip() for s in symbols if str(s).strip()]


def collect_all(
    symbols: Optional[Union[str, Iterable[str]]] = None,
    tf: str = "1h",
    skip_basis: bool = False,
) -> Dict[str, Any]:
    """增量拉取各标的替代数据并原子写入 `config.D_DATA / 'alt_data_status.json'`。"""
    data_dir = Path(config.D_DATA)
    sym_list = _normalize_symbols(symbols, data_dir=data_dir)
    counts: Dict[str, Dict[str, int]] = {
        src: {"ok": 0, "rows": 0} for src in ALL_SOURCES
    }
    errors: List[str] = []

    def _record_error(sym: str, source: str, exc: Exception) -> None:
        msg = f"{sym}/{source}: {type(exc).__name__}: {str(exc)[:120]}"
        log.warning("替代数据采集降级跳过 %s", msg)
        errors.append(msg)

    for sym in sym_list:
        try:
            rows = data.get_funding(sym, max_pages=5)
            counts["funding"]["ok"] += 1
            counts["funding"]["rows"] += len(rows) if isinstance(rows, (list, tuple)) else 0
        except Exception as exc:  # noqa: BLE001
            _record_error(sym, "funding", exc)

        for kind in FLOW_KINDS:
            try:
                rows = data.get_flow_series(sym, kind, tf=tf, max_pages=2)
                counts[kind]["ok"] += 1
                counts[kind]["rows"] += len(rows) if isinstance(rows, (list, tuple)) else 0
            except Exception as exc:  # noqa: BLE001
                _record_error(sym, kind, exc)

        if not skip_basis:
            try:
                res = data.get_cross_basis(sym, tf="4h", max_pages=2)
                rows = res[0] if isinstance(res, tuple) else res
                counts["basis"]["ok"] += 1
                counts["basis"]["rows"] += len(rows) if isinstance(rows, (list, tuple)) else 0
            except Exception as exc:  # noqa: BLE001
                _record_error(sym, "basis", exc)

    status: Dict[str, Any] = {
        "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "tf": tf,
        "skip_basis": bool(skip_basis),
        "symbols_total": len(sym_list),
        "counts": counts,
        "errors": errors[-MAX_ERRORS:],
    }
    status_path = data_dir / "alt_data_status.json"
    status_path.parent.mkdir(parents=True, exist_ok=True)
    state.write_json_atomic(status_path, status)
    return status


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Incremental alt-data collector (D-144)")
    ap.add_argument(
        "--symbols",
        default=None,
        help="Comma-separated symbol list (default: scan data/crypto_perp/1h/*.csv)",
    )
    ap.add_argument("--tf", default="1h", help="Flow timeframe (default: 1h)")
    ap.add_argument(
        "--skip-basis",
        action="store_true",
        help="Skip cross-exchange basis collection",
    )
    args = ap.parse_args(argv)

    if not logging.getLogger().handlers:
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        )

    status = collect_all(
        symbols=args.symbols,
        tf=args.tf,
        skip_basis=bool(args.skip_basis),
    )
    log.info(
        "替代数据增量采集完成: symbols=%d errors=%d counts=%s",
        status["symbols_total"],
        len(status["errors"]),
        status["counts"],
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
