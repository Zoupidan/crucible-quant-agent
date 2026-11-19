"""模板熔断器（2026-08-27 监管指令，P1）。

背景：结构停滞死循环——内置白名单只有 rsi_reversion 时，它被终审拒绝 101 次
仍每轮生成；拒绝账本只按具体参数 key 冷却，模板族聚合只进摘要文本，没有行为改变。

本模块给执行链一个自治熔断权：
- 单内置模板（非插件）累计终审拒绝 >= 阈值（20）后自动移出可用白名单；
- 写入 evolution/template_rejection.json 留痕；
- 写 lessons 并调用董事会呼叫（D-013）；
- 解冻只能由人删 banned 条目或新批复（系统可熔断，不可自解冻）。⚠️ D-095：原文此处写「D-018/D-019 语义」是**错引**——实测 D-018 = 标的宇宙卫生（死符号不得回流）、D-019/D-020 = 失效家族冻结，**两条都不含解冻语义**；本行的"不可自解冻"是**本模块自身的约定**，无上位裁定背书。

设计说明：这是重复失败计数，不是分数/比例门槛，不违反 D-003。
"""
import json
import logging
import time

import config
from config import D_EVOLUTION

log = logging.getLogger(__name__)

# 2026-08-27 监管指令：同一内置模板被终审拒绝 20 次即触发熔断。若调小需新批复。
TEMPLATE_REJECT_THRESHOLD = 20

# 可配置董事会呼叫 tag；函数可被测试 patch
BOARD_TAG = "模板熔断"


def _rejection_file():
    if "REJECTION_FILE" in globals() and REJECTION_FILE is not None:
        return REJECTION_FILE
    d_evo = getattr(config, "D_EVOLUTION", D_EVOLUTION)
    return d_evo / "template_rejection.json"


REJECTION_FILE = _rejection_file()


# 损坏告警每进程只发一次（_read 在 is_banned 热路径上被高频调用）
_CORRUPT_ALERTED = False


def _corrupt(p, exc):
    """损坏态统一出口（P-01，2026-09-18）：fail-closed + 每进程一次告警。"""
    global _CORRUPT_ALERTED
    if not _CORRUPT_ALERTED:
        _CORRUPT_ALERTED = True
        try:
            import notify
            notify.alert_error(
                "template_rejection.json 损坏（%s）：%s —— fail-closed："
                "全部内置模板按已熔断处理，生成面不得放宽" % (p, exc))
        except Exception:
            log.error("template_rejection.json 损坏且告警通道不可用：%s", exc)
    return {"banned": None, "rejections": {}, "corrupt": True}


def _read():
    """2026-09-18 fail-open 修复（验收方回信 #19 授权）：

    旧实现 `except (OSError, ValueError): return {"banned": []}` 把
    「文件缺失」「文件损坏」混为一谈 ⇒ 熔断源文件损坏时闸门**静默放宽**
    （已熔断模板无声重回生成菜单），与 M1 同类病：沉默即放行。

    新语义（区分两种情形）：
    ① 文件不存在（首装合法）⇒ banned=∅，但**必须留痕**（INFO 日志）；
    ② 文件存在但读不出/JSON 损坏/**形状畸形** ⇒ **fail-closed**：banned 按
       "全部内置模板"处理（绝不放宽）+ notify.alert_error 可见告警（每进程一次）。

    P-01（2026-09-18，验收方 #26 补1）：新增**形状校验**——json.load 结果非 dict
    （null/[] 等），或 `banned` 键存在但非 list（如字符串 ⇒ set() 退化成字符集、
    真·静默放宽），一律按 corrupt 走 ②，绝不把畸形数据交给下游。
    """
    p = _rejection_file()
    try:
        with open(p, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        log.info("template_rejection.json 不存在（首装态，合法）：%s —— 熔断集为空", p)
        return {"banned": [], "rejections": {}}
    except (OSError, ValueError) as exc:
        return _corrupt(p, exc)
    if not isinstance(data, dict):
        return _corrupt(p, ValueError("顶层形状畸形: %s（应为 dict）" % type(data).__name__))
    if "banned" in data and not isinstance(data["banned"], list):
        return _corrupt(p, ValueError(
            "banned 键形状畸形: %s（应为 list）" % type(data["banned"]).__name__))
    return data


def _write(data):
    p = _rejection_file()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = str(p) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    import os
    os.replace(tmp, p)


def banned_templates():
    d = _read()
    if d.get("corrupt"):
        # fail-closed：源文件损坏 ⇒ 闸门绝不放宽（全部内置模板按已熔断处理）
        return set(config.TEMPLATES)
    return set(d.get("banned") or [])


def is_banned(template):
    return template in banned_templates()


def active_templates():
    """返回当前可用内置模板：TEMPLATES - banned。"""
    from config import TEMPLATES
    banned = banned_templates()
    return [t for t in TEMPLATES if t not in banned]


def rejections():
    return _read().get("rejections", {})


def record_rejection(state, spec, why, cycle=None):
    """终审拒绝计数：只统计内置单模板，插件信号不参与模板熔断。

    返回 (banned_now, template, count)；非内置返回 (False, None, 0)（:135），未达阈返回 (False, tpl, count) —— tpl 无条件回填、非 None（D-103 更正：原 docstring 与 :175 实现矛盾）。
    """
    tpl = (spec or {}).get("template")
    if not tpl:
        return False, None, 0
    from config import TEMPLATES
    if tpl not in TEMPLATES:
        return False, None, 0
    cyc = int(cycle if cycle is not None else (state or {}).get("cycle", 0))
    data = _read()
    rej = data.setdefault("rejections", {})
    cur = rej.setdefault(tpl, {"count": 0, "last_why": "", "last_cyc": None})
    cur["count"] = int(cur.get("count", 0)) + 1
    cur["last_why"] = str(why)[:300]
    cur["last_cyc"] = cyc
    banned = set(data.get("banned", []))
    banned_now = False
    if tpl not in banned and cur["count"] >= TEMPLATE_REJECT_THRESHOLD:
        banned.add(tpl)
        data["banned"] = sorted(banned)
        banned_now = True
        # lessons 留痕
        try:
            from state import read_json, write_json_atomic
            from config import D_EVOLUTION, KEEP_LESSONS
            lessons = read_json(D_EVOLUTION / "lessons.json", [])
            lessons.append({
                "text": (
                    f"c{cyc} 模板熔断: {tpl} 终审累计被拒 {cur['count']} 次"
                    f"（最后: {str(why)[:120]}）→ 已移出可用白名单；"
                    "解冻只能由董事会人工删 banned 条目或新批复。"
                )
            })
            write_json_atomic(D_EVOLUTION / "lessons.json", lessons[-KEEP_LESSONS:])
        except Exception:
            pass
        # 董事会呼叫（D-013）
        try:
            from notify import board
            board(
                f"模板熔断触发: {tpl} 累计被终审拒绝 {cur['count']} 次，"
                f"已自动移出可用白名单。最后理由: {str(why)[:200]}",
                tag=BOARD_TAG,
            )
        except Exception:
            pass
    _write(data)
    return banned_now, tpl, cur["count"]


def seed_historical(state):
    """把历史 structure_reject 里的单模板拒绝次数回填进熔断账本。

    用途：熔断机制上线前的历史拒绝不计入，导致 rsi_reversion 这种已拒 100+ 次的
    模板仍要重新数 20 次才熔断。回填后按同一阈值自动加入 banned。
    只处理内置单模板，不统计插件；不禁止在 combo 中使用（组合组件仍可保留价值）。
    """
    data = _read()
    st = (state or {}).get("structure_reject") or {}
    changed = False
    for fam, v in st.items():
        if not str(fam).startswith("single:"):
            continue
        tpl = str(fam).split(":", 1)[1]
        from config import TEMPLATES
        if tpl not in TEMPLATES:
            continue
        n = int(v.get("count", v)) if isinstance(v, dict) else int(v)
        cur = data["rejections"].get(tpl, {"count": 0, "last_why": "", "last_cyc": None})
        if isinstance(v, dict) and v.get("last_why") and not cur.get("last_why"):
            cur["last_why"] = str(v["last_why"])[:300]
        if isinstance(v, dict) and v.get("last_cyc"):
            cur["last_cyc"] = int(v["last_cyc"])
        if n > int(cur.get("count", 0)):
            cur["count"] = n
            data["rejections"][tpl] = cur
            changed = True
        banned = set(data.get("banned", []))
        if n >= TEMPLATE_REJECT_THRESHOLD and tpl not in banned:
            banned.add(tpl)
            data["banned"] = sorted(banned)
            changed = True
            try:
                from state import read_json, write_json_atomic
                from config import KEEP_LESSONS
                lessons = read_json(D_EVOLUTION / "lessons.json", [])
                lessons.append({
                    "text": (
                        f"模板熔断(历史回填): {tpl} 历史上累计被拒 {n} 次"
                        f"→ 已移出单模板白名单；仍可在 combo 中作为组件使用。"
                    )
                })
                write_json_atomic(D_EVOLUTION / "lessons.json", lessons[-KEEP_LESSONS:])
            except Exception:
                pass
    if changed:
        _write(data)
    return changed


def digest(state=None, top=8):
    """给 strategy prompt 用的硬反馈摘要。"""
    data = _read()
    banned = data.get("banned", [])
    rej = data.get("rejections", {})
    lines = []
    if banned:
        lines.append(f"已熔断模板: {', '.join(banned)}（解冻只能人工）")
    for tpl, r in sorted(rej.items(), key=lambda kv: -int(kv[1].get("count", 0)))[:top]:
        lines.append(
            f"{tpl}: 被拒{int(r.get('count', 0))}次"
            + (f" (最后一次: {str(r.get('last_why', ''))[:80]})" if r.get("last_why") else "")
        )
    return "\n".join(lines) if lines else "（暂无模板熔断记录）"
