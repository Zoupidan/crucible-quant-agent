#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""一条命令跑五维独立评估：输出可读表 + 机器可读 JSON。

用法：

    # 生产（默认就从项目 data/ 只读取行情）
    cd /home/ubuntu/trading && python3 scripts/run_independent_eval.py path/to/artifact.json

    # 指定行情根 / 从 stdin 读产物 / JSON 落文件
    python3 scripts/run_independent_eval.py artifact.json --data-dir /home/ubuntu/trading/data
    cat artifact.json | python3 scripts/run_independent_eval.py -
    python3 scripts/run_independent_eval.py artifact.json --json-out /tmp/ie.json

退出码（写死，便于接线门禁/CI）：

| 码 | 含义 |
|---|---|
| 0 | PASS；或 UNKNOWN 且**未**加 `--strict` |
| 2 | FAIL（任何一维 FAIL ⇒ 总 FAIL，`--strict` 与否都一样） |
| 3 | UNKNOWN 且加了 `--strict`（**UNKNOWN 不是 PASS**，严格模式必须非 0） |
| 1 | 用法错误 / 读不到产物（**不是**"评估结论"，别混读成 FAIL） |

⚠️ 本脚本**只读**：不改任何被测对象、不写运行态。唯一的写操作是 `--json-out`
指定的那个文件（默认不写，JSON 只走 stdout）—— 那是人明确要求的输出，不是副作用。

⚠️ `--strict` 存在的理由：默认把 UNKNOWN 当 0 会让"没测到"在 CI 里静默通过，
这正是本项目反复付代价的失效模式。上线接线时应当用 `--strict`。
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
AGENT = os.path.join(os.path.dirname(HERE), "agent")
TRADING = os.path.dirname(HERE)
sys.path.insert(0, AGENT)

import independent_eval as IE  # noqa: E402

EXIT_PASS = 0
EXIT_USAGE = 1
EXIT_FAIL = 2
EXIT_UNKNOWN_STRICT = 3


def _load(path):
    if path == "-":
        return json.load(sys.stdin)
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="独立只读评估器：五维（前视/成本/数据/复现/分布）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("artifact", help="产物 JSON 路径，或 - 表示从 stdin 读")
    ap.add_argument("--data-dir", default=os.path.join(TRADING, "data"),
                    help="行情根目录（默认项目 data/；只读）")
    ap.add_argument("--strict", action="store_true",
                    help="UNKNOWN 也返回非 0（3）；不加则 UNKNOWN 返回 0")
    ap.add_argument("--json-out", default=None,
                    help="把 JSON 写到这里（默认只打到 stdout）")
    ap.add_argument("--quiet", action="store_true", help="只打 JSON，不打表")
    args = ap.parse_args(argv)

    try:
        artifact = _load(args.artifact)
    except (OSError, ValueError) as e:
        sys.stderr.write("读不到产物 %r: %s: %s\n"
                         % (args.artifact, type(e).__name__, e))
        return EXIT_USAGE

    data_dir = args.data_dir
    if data_dir and not os.path.isdir(data_dir):
        # 不是致命错误：产物可能自带行情。但必须**说出来**，不许静默降级。
        sys.stderr.write("⚠ --data-dir 不存在（%s）⇒ 只能用产物内嵌行情\n" % data_dir)
        data_dir = None

    res = IE.evaluate(artifact, data_dir=data_dir)
    text = json.dumps(res, ensure_ascii=False, sort_keys=True, indent=2)

    if not args.quiet:
        print(IE.format_table(res))
    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as f:
            f.write(text + "\n")
        if not args.quiet:
            print("\nJSON 已写入 %s" % args.json_out)
    else:
        if not args.quiet:
            print("\n" + "-" * 78 + "\nJSON：")
        print(text)

    if res["verdict"] == IE.FAIL:
        return EXIT_FAIL
    if res["verdict"] == IE.UNKNOWN and args.strict:
        return EXIT_UNKNOWN_STRICT
    return EXIT_PASS


if __name__ == "__main__":
    sys.exit(main())
