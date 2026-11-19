"""D-064 写码边界守卫（单一真源）：区分「谁在写」。

## 为什么需要它（第一性）

禁区 `config.FORBIDDEN_FILES` 的真实语义是**自愈层（线上 LLM）的自治边界**，
不是项目级的"谁都不许碰"。2026-09-27 代理授权已明确这一点。但原实现无法表达
这个语义，于是产生两类真实缺陷：

1. **守卫无身份概念**：`self_improve` 的写前硬拒（`_safe_abs`）与写后 md5 回滚
   是为 LLM 写的；人工/代理（operator）修改禁区文件只能绕过整个系统直接写盘，
   **在生产系统自身的审计面里不留任何记录**（只落在 B 类文档，可能漂移）。
2. **误伤**：若 operator 在 self_improve 运行期间合法改了禁区文件，该轮的
   写后 md5 校验会把它当成"自愈破坏禁区"→ **回滚并归因错误**。

## 封法（三条不变式）

- **不变式 1（LLM 绝对无权）**：`assert_selfheal_write_allowed()` 对禁区
  **无条件拒绝**，不接受任何授权豁免。LLM 想改禁区只能走"提议"通道
  （`record_zone_proposal`），落 `evolution/zone_proposals.json` 供人裁定。
- **不变式 2（授权绑定文件状态）**：operator 放行必须携带
  `expect_md5 = 授权时刻该文件的 md5`。文件一旦再变，授权**立即失效**，
  须重新授权。这杜绝"授权一次、长期私改"。
- **不变式 3（每次裁决留痕）**：允许与拒绝都追加进
  `evolution/write_guard_audit.json`（有界环形），拒绝必须带原因。
  审计面本身可被日报引用（`stats`），使"改了什么、谁改的"在观测面可见。

## 授权凭证

`state/operator_authz.json`：

```json
{"entries": [
  {"scope": ["daily_report.py"], "by": "operator", "reason": "D-064 观测口径收口",
   "ticket": "D-064", "expect_md5": {"daily_report.py": "<授权时刻 md5>"},
   "authorized_at": "2026-09-27 12:00:00", "expires_at": "2026-09-28 12:00:00"}
]}
```

授权默认**短时效**（防长期私改窗口）。人工新增条目 = 一次显式授权动作。
"""
import hashlib
import json
import os
import time
from typing import Any, Dict, List, Optional

from config import D_EVOLUTION, D_STATE, FORBIDDEN_FILES
from state import read_json, write_json_atomic

AGENT_DIR = os.path.dirname(os.path.abspath(__file__))

AUTHZ_FILE = D_STATE / "operator_authz.json"
AUDIT_FILE = D_EVOLUTION / "write_guard_audit.json"
PROPOSAL_FILE = D_EVOLUTION / "zone_proposals.json"

#: 审计环形深度（防止审计面本身无限膨胀）
AUDIT_MAX = 200
#: 提议台账深度
PROPOSAL_MAX = 50
#: 授权默认时效（小时）。短时效是"不变式 2"的配套：过期即须重新授权。
AUTHZ_TTL_HOURS_DEFAULT = 24


class WriteDenied(Exception):
    """写码被拒。**调用方必须让该次 edit 整条失败，不得静默继续。**"""


# ---------------------------------------------------------------------------
# 基础工具
# ---------------------------------------------------------------------------
def _canon(path: str) -> str:
    """**唯一的路径比较口径**（D-064 修真实漏洞）。

    事故：初版用 `os.path.normpath` 归一化禁区集，却用 `relpath().replace(sep,"/")`
    产出待比路径。Windows 上前者得到 `nodes\\evolve.py`、后者得到 `nodes/evolve.py`
    ⇒ **20 禁区里 5 个 `nodes/*` 文件在主闸门完全未被拦截**（`is_forbidden` 走了另一
    条比较路径才侥幸拦住）。叠加大小写变体（`OCEXEC.PY`）共两处判定缺陷，
    均由 tests/test_write_guard.py 对抗性用例抓出。

    修法：所有比较一律走本函数 —— `normcase` + `normpath` 双归一化，
    分隔符与大小写差异同时消除。
    """
    return os.path.normcase(os.path.normpath(str(path)))


def _forbidden_set() -> set:
    return {_canon(f) for f in FORBIDDEN_FILES}


def _is_forbidden_rel(rel_norm: str) -> bool:
    return _canon(rel_norm) in _forbidden_set()



def resolve(rel: str) -> Optional[str]:
    """把相对 agent/ 的路径解析为绝对路径；越界/非 .py 返回 None。

    归一化后再比对禁区集合，故 `nodes/../nodes/evolve.py`、绝对路径、
    `./x.py` 等各种写法都无法绕过。
    """
    raw = (rel or "").strip()
    if not raw:
        return None
    root = os.path.normpath(AGENT_DIR)
    # 「绝对路径」与「根相对路径」在 POSIX 与 Windows 上**无法用 isabs 区分**
    # （`/ocexec.py` 两边 isabs 都为 True，但它指的是 `agent/ocexec.py`，
    #  而 `/home/.../agent/ocexec.py` 指的才是文件系统绝对路径）。
    # D-064 两轮修正：先是无条件 lstrip ⇒ 绝对路径被拼成假嵌套路径（生产 Linux 实测
    # 抓到，拒绝理由失真）；改成 isabs 分流 ⇒ 根相对路径又漏。**最终按候选集求解**：
    # 两种解释都算出来，取**落在 agent/ 下**的那个；都不落在 ⇒ 拒。
    cands = []
    if os.path.isabs(raw) or raw.startswith("\\\\"):
        cands.append(os.path.normpath(raw))
    stripped = raw.lstrip("/\\")
    if stripped:
        cands.append(os.path.normpath(os.path.join(AGENT_DIR, stripped)))
    cand = ""
    for c in cands:
        if c and (c == root or c.startswith(root + os.sep)):
            cand = c
            break
    if not cand:
        return None

    root = os.path.normpath(AGENT_DIR)
    if not (cand == root or cand.startswith(root + os.sep)):
        return None
    # 扩展名判定必须**大小写无关**：初版用大小写敏感的 endswith(".py")，
    # 使 `OCEXEC.PY` 在解析期被判为"非 .py"→ is_forbidden 误报 False
    # （fail-closed 不构成绕过，但禁区判定口径不唯一，审计会记成"越界"而非"禁区"）。
    if not cand.lower().endswith(".py"):
        return None
    return cand



def rel_of(abs_path: str) -> str:
    """相对 agent/ 的路径，统一用 `/` 分隔（跨平台一致的展示与台账形式）。

    **仅供展示/落盘**，任何比较都必须走 `_canon()`，不得直接拿本函数结果比对——
    这正是初版 5 个 `nodes/*` 禁区漏拦的根因。
    """
    return os.path.relpath(os.path.normpath(abs_path), AGENT_DIR).replace(os.sep, "/")


def is_forbidden(rel: str) -> bool:
    """该路径是否命中 20 禁区（归一化 + 大小写归一后比对）。"""
    cand = resolve(rel)
    if cand is None:
        return False
    try:
        rel_norm = os.path.relpath(os.path.normpath(cand), AGENT_DIR)
    except ValueError:
        return False
    return _is_forbidden_rel(rel_norm)



def md5_of(rel: str) -> Optional[str]:
    cand = resolve(rel)
    if cand is None or not os.path.isfile(cand):
        return None
    try:
        with open(cand, "rb") as f:
            return hashlib.md5(f.read()).hexdigest()
    except OSError:
        return None


# ---------------------------------------------------------------------------
# 不变式 3：审计面（有界环形）
# ---------------------------------------------------------------------------
def _audit(decision: str, rel: str, actor: str, reason: str,
           extra: Optional[Dict[str, Any]] = None) -> None:
    try:
        d = read_json(AUDIT_FILE, {"entries": []})
        if not isinstance(d, dict):
            d = {"entries": []}
        ents = d.get("entries")
        if not isinstance(ents, list):
            ents = []
        row = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "decision": decision,
               "file": rel, "actor": actor, "reason": reason[:300]}
        if extra:
            row.update({k: v for k, v in extra.items() if k != "expect_md5"})
        ents.append(row)
        d["entries"] = ents[-AUDIT_MAX:]
        write_json_atomic(AUDIT_FILE, d)
    except Exception:  # noqa: BLE001 —— 审计失败绝不能阻断主流程
        pass


def audit_entries(limit: int = 20) -> List[Dict[str, Any]]:
    """最近的写码守卫裁决（供审计/日报引用）。"""
    d = read_json(AUDIT_FILE, {"entries": []})
    ents = d.get("entries") if isinstance(d, dict) else None
    if not isinstance(ents, list):
        return []
    return ents[-limit:][::-1]


# ---------------------------------------------------------------------------
# 不变式 1：自愈层 —— 禁区绝对无权
# ---------------------------------------------------------------------------
def assert_selfheal_write_allowed(rel: str) -> str:
    """自愈层写码闸门。命中禁区 → **无条件拒绝**（无任何豁免路径）。

    非禁区路径也做越界/存在性检查。返回归一化相对路径。
    """
    cand = resolve(rel)
    if cand is None or not os.path.isfile(cand):
        _audit("deny", rel, "self_improve", "越界/非.py/不存在")
        raise WriteDenied("拒绝：路径越界、非 .py 或不存在: %s" % rel)
    r = rel_of(cand)
    if _is_forbidden_rel(r):
        _audit("deny", r, "self_improve",
               "命中禁区：自愈层对禁区无任何权限（授权仅适用于 operator）")
        raise WriteDenied("拒绝：%s 属禁区，自愈执行器无权修改" % r)
    return r



def record_zone_proposal(rel: str, why: str, cycle: Optional[int] = None) -> Dict[str, Any]:
    """自愈层"想改禁区但不能改"的记录通道（用户令：给它一条提议但不改的路）。

    落 `evolution/zone_proposals.json`，供 CEO/operator 裁定。
    这样守卫不会把自愈逼到"静默放弃"，禁区诉求也不会消失。
    """
    r = (rel or "").strip()
    row = {"file": r, "why": str(why)[:400],
           "cycle": cycle, "at": time.strftime("%Y-%m-%d %H:%M:%S"),
           "status": "pending"}
    try:
        d = read_json(PROPOSAL_FILE, {"proposals": []})
        if not isinstance(d, dict):
            d = {"proposals": []}
        ps = d.get("proposals")
        if not isinstance(ps, list):
            ps = []
        ps = [p for p in ps
              if not (isinstance(p, dict) and p.get("file") == r
                      and p.get("status") == "pending")]
        ps.append(row)
        d["proposals"] = ps[-PROPOSAL_MAX:]
        write_json_atomic(PROPOSAL_FILE, d)
        _audit("propose", r, "self_improve", "禁区提案（未落盘，待人工裁定）")
    except Exception:  # noqa: BLE001
        pass
    return row


def zone_proposals(status: str = "pending", limit: int = 20) -> List[Dict[str, Any]]:
    d = read_json(PROPOSAL_FILE, {"proposals": []})
    ps = d.get("proposals") if isinstance(d, dict) else None
    if not isinstance(ps, list):
        return []
    return [p for p in ps if isinstance(p, dict) and p.get("status") == status][-limit:][::-1]


# ---------------------------------------------------------------------------
# 不变式 2：operator 授权（绑定文件状态 + 短时效）
# ---------------------------------------------------------------------------
def _authz_entries() -> List[Dict[str, Any]]:
    d = read_json(AUTHZ_FILE, {"entries": []})
    ents = d.get("entries") if isinstance(d, dict) else None
    return [e for e in ents if isinstance(e, dict)] if isinstance(ents, list) else []


def grant(rel_paths: List[str], by: str, reason: str, ticket: str = "",
          ttl_hours: int = AUTHZ_TTL_HOURS_DEFAULT) -> Dict[str, Any]:
    """登记一次 operator 授权（人工动作，等价于"签字"）。

    记录授权时刻每个目标文件的 md5 —— 授权**只对这一状态有效**。
    """
    scope, expect = [], {}
    for p in rel_paths or []:
        cand = resolve(p)
        if cand is None:
            raise WriteDenied("授权目标路径非法: %s" % p)
        r = rel_of(cand)
        if not os.path.isfile(cand):
            raise WriteDenied("授权目标不存在: %s" % p)
        scope.append(r)
        expect[r] = md5_of(r)
    if not scope:
        raise WriteDenied("授权范围为空")
    now = time.time()
    entry = {
        "scope": sorted(set(scope)),
        "by": str(by or "operator")[:40],
        "reason": str(reason)[:300],
        "ticket": str(ticket)[:40],
        "expect_md5": expect,
        "authorized_at": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now)),
        "expires_at": time.strftime("%Y-%m-%d %H:%M:%S",
                                    time.localtime(now + ttl_hours * 3600)),
    }
    d = read_json(AUTHZ_FILE, {"entries": []})
    if not isinstance(d, dict):
        d = {"entries": []}
    ents = d.get("entries")
    if not isinstance(ents, list):
        ents = []
    ents.append(entry)
    d["entries"] = ents[-100:]
    write_json_atomic(AUTHZ_FILE, d)
    _audit("grant", ",".join(entry["scope"]), entry["by"],
           "登记授权：%s" % entry["reason"], {"ticket": entry["ticket"]})
    return entry


def assert_operator_write_allowed(rel: str) -> str:
    """operator 写码闸门。非禁区直接放行；禁区需**有效授权**且文件状态未变。

    无授权/过期/md5 不符 ⇒ 拒绝。授权判定的细节全部落审计面。
    """
    cand = resolve(rel)
    if cand is None or not os.path.isfile(cand):
        _audit("deny", rel, "operator", "越界/非.py/不存在")
        raise WriteDenied("拒绝：路径越界、非 .py 或不存在: %s" % rel)
    r = rel_of(cand)
    if not _is_forbidden_rel(r):
        return r

    now_s = time.strftime("%Y-%m-%d %H:%M:%S")
    for e in _authz_entries():
        if not any(_is_forbidden_rel(x) and _canon(x) == _canon(r)
                   for x in (e.get("scope") or [])):
            continue

        exp = e.get("expires_at") or ""
        if exp and exp <= now_s:
            _audit("deny", r, e.get("by", "operator"),
                   "授权已过期(%s)：%s" % (exp, e.get("reason", "")[:80]))
            continue
        want = (e.get("expect_md5") or {}).get(r)
        cur = md5_of(r)
        if want and cur and want != cur:
            _audit("deny", r, e.get("by", "operator"),
                   "授权绑定状态已失效（文件在授权后被改动过），须重新授权")
            continue
        _audit("allow", r, e.get("by", "operator"),
               "operator 授权放行：%s" % e.get("reason", "")[:80],
               {"ticket": e.get("ticket", "")})
        return r
    _audit("deny", r, "operator", "禁区文件无有效授权（须显式授权并绑定当前 md5）")
    raise WriteDenied("拒绝：%s 属禁区且无有效 operator 授权" % r)


def authorized_now(rel: str) -> bool:
    try:
        assert_operator_write_allowed(rel)
        return True
    except WriteDenied:
        return False


def _entry_md5_ok(e) -> bool:
    """该授权条目绑定的 md5 是否仍然匹配（与写入路径同一口径）。

    判定规则**必须**与 `assert_operator_write_allowed` 里的比较逐字一致：
    任一 scope 文件的 `expect_md5` 与当前不符 ⇒ 该条目失效。
    `want` 或 `cur` 缺失时按「不阻断」处理（与写入路径同：`if want and cur and want != cur`）。
    """
    for r in (e.get("scope") or []):
        want = (e.get("expect_md5") or {}).get(r)
        cur = md5_of(r)
        if want and cur and want != cur:
            return False
    return True


def status() -> Dict[str, Any]:
    """守卫自述（供 `main --status` / 审计引用）。

    ⚠️ 两个不同的「有效」必须分开报（2026-11-02 修，D-128）：
      · `authz_active`   —— 仅「未过期」。**不代表能写进去。**
      · `authz_effective` —— 未过期 **且** 绑定 md5 仍匹配，**这才是写入路径会放行的**。
      · `authz_md5_stale` —— 未过期但文件在授权后被改过（授权已实质失效，须重新授权）。

    原实现只有 `authz_active`，把「授权还在」读成「授权可用」——
    实测：改完 config.py 后它仍报 1，而写入路径会当场拒。
    """
    d = read_json(AUTHZ_FILE, {"entries": []})
    ents = d.get("entries") if isinstance(d, dict) else None
    ents = [e for e in ents if isinstance(e, dict)] if isinstance(ents, list) else []
    now_s = time.strftime("%Y-%m-%d %H:%M:%S")

    def _unexpired(e):
        return (e.get("expires_at") or "9") > now_s

    active = [e for e in ents if _unexpired(e)]
    effective = [e for e in active if _entry_md5_ok(e)]
    stale = [e for e in active if not _entry_md5_ok(e)]

    return {
        "forbidden_count": len(_forbidden_set()),
        "authz_entries": len(ents),
        "authz_active": len(active),
        "authz_effective": len(effective),
        "authz_md5_stale": len(stale),
        "pending_zone_proposals": len(zone_proposals("pending")),
        "audit_entries": len(audit_entries(AUDIT_MAX)),
    }


if __name__ == "__main__":
    print(json.dumps(status(), ensure_ascii=False, indent=2))
    for row in audit_entries(10):
        print("  %s %-6s %-26s %s" % (row.get("ts"), row.get("decision"),
                                      row.get("file"), str(row.get("reason"))[:70]))
