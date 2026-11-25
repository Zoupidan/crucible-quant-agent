# -*- coding: utf-8 -*-
"""D-150 一次性运维脚本：撤回 LADDER_5 批准（在 VPS 上人工执行；仓库内只提交不执行）。"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "agent"))

import board_request  # noqa: E402


def main() -> int:
    ok = board_request.revoke(
        "LADDER_5", by="operator",
        note="D-150: D-147 修正 DSR 口径后，L5 p99 旁路比正确门槛更宽，撤回")
    print("revoke(LADDER_5) =", ok)
    print("is_approved(LADDER_5) =", board_request.is_approved("LADDER_5"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
