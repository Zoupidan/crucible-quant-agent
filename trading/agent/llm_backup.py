"""D-017 备用 LLM 通道：opencode 免费链路严重劣化时的最后兜底。

挂载方式：main.py `import llm_backup` 即完成对 llm.chat 的运行时包装——
llm.py / ocexec.py / ocserver.py 禁区三文件的代码与 md5 零改动，
自进化基线校验不受任何影响。

切换策略（第一性原理：备用通道只为"链路实质劣化"买单，不为瞬时抖动买单）：
1. 正常（closed）：全部流量走原 llm.chat 三通道，一行免费流量都不分流；
2. 主链整体抛错 → 当次调用立即试备用一次（"再试试"），成功则节点无感；
3. 连续 breaker_after 次主链全败 → 熔断 open：后续调用直接先走备用，
   省掉整条免费链的逐模型等待；冷却按连击指数退让（base×2^n，封顶 15 分钟）；
   期内每 probe_interval_s 放行一次真实调用探测主链，成功即回 closed 全免费；
4. 备用也失败 → 异常透传节点层（现有失败计数/断点恢复机制接管），连击继续累计；
5. light=True 低价值调用永不触发备用（失败照常抛出）；
6. 成本护栏：备用日 token 计数落盘 state/llm_circuit.json，超过 daily_token_cap
   停用并 board 告警一次（当前供应商挂牌免费，护栏防其政策变化）。

视觉能力：messages 原样转发（OpenAI 兼容 content 数组），ox-alpha 支持 vision。
状态落盘由进程自己写 state/llm_circuit.json（外部脚本不碰运行态——G1 纪律）。
"""
import json
import os
import time
import urllib.error
import urllib.request

from config import BACKUP_LLM, D_STATE

_CIRCUIT_PATH = os.path.join(D_STATE, "llm_circuit.json")
_orig_chat = None   # install() 时捕获的原 llm.chat


def _key():
    return os.environ.get(BACKUP_LLM["key_env"], "")


def _load_state():
    try:
        with open(_CIRCUIT_PATH, encoding="utf-8") as f:
            st = json.load(f)
    except Exception:  # noqa: BLE001
        st = {}
    today = time.strftime("%Y-%m-%d")
    if st.get("day") != today:
        st = {"day": today, "streak": 0, "open_until": 0,
              "last_probe": 0, "day_toks": 0, "capped_notified": False}
    return st


def _save_state(st):
    try:
        os.makedirs(D_STATE, exist_ok=True)
        tmp = _CIRCUIT_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(st, f, ensure_ascii=False)
        os.replace(tmp, _CIRCUIT_PATH)
    except Exception:  # noqa: BLE001 —— 状态写失败不影响主流程
        pass


def post_backup(messages, max_tokens, temperature):
    """直连备用供应商。成功返回文本；任何失败抛异常。"""
    cfg = BACKUP_LLM
    body = json.dumps({
        "model": cfg["model"],
        "messages": messages,
        "max_tokens": max(int(max_tokens), int(cfg["min_max_tokens"])),
        "temperature": temperature,
    }).encode("utf-8")
    req = urllib.request.Request(
        cfg["url"], data=body, method="POST",
        headers={"Authorization": "Bearer " + _key(),
                 "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=cfg["timeout_s"]) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    choice = (data.get("choices") or [{}])[0]
    content = (choice.get("message") or {}).get("content")
    usage = data.get("usage", {})
    _account(int(usage.get("prompt_tokens", 0)) + int(usage.get("completion_tokens", 0)))
    if not (content or "").strip():
        raise ValueError(f"backup empty content (finish={choice.get('finish_reason')})")
    return content.strip()


def _account(toks):
    """token 入全局账本 + 日计数（超软上限停用并告警一次）。"""
    if toks <= 0:
        return
    st = _load_state()
    st["day_toks"] = int(st.get("day_toks", 0)) + toks
    capped = st["day_toks"] > int(BACKUP_LLM["daily_token_cap"])
    _save_state(st)
    try:
        import token_usage
        token_usage.add(input_t=toks, output_t=0, model=BACKUP_LLM["model"] + "@backup")
    except Exception:  # noqa: BLE001
        pass
    if capped and not st.get("capped_notified"):
        st["capped_notified"] = True
        _save_state(st)
        try:
            import notify
            notify.board(f"D-017 备用LLM当日 token 已超软上限 {BACKUP_LLM['daily_token_cap']}，"
                         "自动兜底今日停用", tag="llm_backup_cap", high=True)
        except Exception:  # noqa: BLE001
            pass


def _try_backup(messages, max_tokens, temperature, reasoning="deep"):
    """备用一次尝试；返回文本或 None（失败原因进日志）。

    D-072：`reasoning` 被**显式接收但无法在备用链上兑现**（备用链是
    单一授权模型 + 无推理预算概念，见 D-017 红线）。此处**记日志**而不是
    静默丢弃 —— 静默丢掉等于把 D-065 的预算失控原样带进降级路径，
    违反铁律 14「降级必须可见」。
    """
    if reasoning and str(reasoning) != "deep":
        _log(f"BACKUP_REASONING_UNSUPPORTED 备用链无法兑现 reasoning={reasoning}，"
             f"按默认档执行（降级可见，不静默丢弃预算约束）")
    if not _key():
        return None
    st = _load_state()
    if int(st.get("day_toks", 0)) > int(BACKUP_LLM["daily_token_cap"]):
        return None
    try:
        return post_backup(messages, max_tokens, temperature)
    except Exception as e:  # noqa: BLE001
        try:
            import llm
            llm._log(f"BACKUP_FAIL {type(e).__name__}: {e}")
        except Exception:  # noqa: BLE001
            pass
        return None


def _chat_with_backup(messages, max_tokens=1000, temperature=0.3, light=False,
                      tier="worker", model=None, reasoning="deep"):
    """包装后的 llm.chat：签名与原函数完全一致。

    ⚠️ 这句 docstring 此前**两次**撒谎，且都造成了生产故障：
      · D-060（2026-09-24）：`llm.chat` 增 `model=`，本壳未同步 ⇒ TypeError ×3。
      · **D-072（2026-09-28）：`llm.chat` 增 `reasoning=`，本壳仍未同步
        ⇒ `logs/agent.log` 出现 550 次 `unexpected keyword argument 'reasoning'`
        （首 2026-09-27 12:45:02，末 2026-09-28 16:30:11，仍在每轮发生），
        涉及 `worker_pipeline Worker step [ComboArchitect] fallback failed` 与
        `CEO系统评估定时触发异常` —— 每次都白烧一次 LLM 调用。**
      根因不是漏改，是"签名一致"**只写在 docstring 里、无人核对**。
      ⇒ D-072 同时加机械锁 `tests/test_backup_wrapper_signature.py`：
        用 `inspect.signature` 断言本壳与 `llm.chat` **参数名集合逐一相等**，
        并断言所有 `_orig_chat` 调用点都转发 `reasoning=`。
        **让这句话变成断言，而不是承诺。**

    D-060 原始记录（保留）：`model=` kwarg 是 self_improve 独立模型入口；
    四处 `_orig_chat` 调用点全部转发；D-017 备用链维持**单一授权模型名**不随动——
    `model` 只作用于主链，符合 D-017 红线「备用链不随主链模型变动」。

    **降级必须可见（铁律 14）**：备用链 `post_backup` 无推理档位概念（单一授权模型），
    当调用方要了非默认 `reasoning` 而实际走备用时，`_try_backup` 会**记
    `BACKUP_REASONING_UNSUPPORTED`** —— 不得静默丢掉这个预算约束。
    """
    cfg = BACKUP_LLM
    if not cfg.get("enabled"):
        return _orig_chat(messages, max_tokens=max_tokens, temperature=temperature,
                          light=light, tier=tier, model=model, reasoning=reasoning)

    st = _load_state()
    now = time.time()
    open_circuit = now < float(st.get("open_until", 0) or 0)

    if light:
        # 低价值调用不烧付费兜底：熔断期也直接放弃（节点层自行降级）
        if open_circuit:
            raise LLMBackupDown("熔断期 light 调用跳过主链与备用")
        return _orig_chat(messages, max_tokens=max_tokens, temperature=temperature,
                          light=True, tier=tier, model=model, reasoning=reasoning)

    if open_circuit:
        due_probe = now - float(st.get("last_probe", 0) or 0) >= float(cfg["probe_interval_s"])
        if due_probe:
            st["last_probe"] = now
            _save_state(st)
            try:
                out = _orig_chat(messages, max_tokens=max_tokens,
                                 temperature=temperature, light=False, tier=tier,
                                 model=model, reasoning=reasoning)
                st = _load_state()
                st.update({"streak": 0, "open_until": 0})
                _save_state(st)
                _log("BACKUP_PROBE_OK 主链恢复，熔断关闭")
                return out
            except Exception:  # noqa: BLE001 —— 探测失败继续走备用
                pass
        out = _try_backup(messages, max_tokens, temperature, reasoning=reasoning)
        if out is not None:
            return out
        raise LLMBackupDown("主链熔断且备用不可用")

    try:
        return _orig_chat(messages, max_tokens=max_tokens, temperature=temperature,
                          light=light, tier=tier, model=model, reasoning=reasoning)
    except Exception as e:  # noqa: BLE001 —— 主链全败：当次立即"再试试"备用
        st = _load_state()
        st["streak"] = int(st.get("streak", 0)) + 1
        s = st["streak"]
        if s >= int(cfg["breaker_after"]):
            cooldown = min(float(cfg["cooldown_cap_s"]),
                           float(cfg["cooldown_base_s"]) * (2 ** (s - int(cfg["breaker_after"]))))
            st["open_until"] = time.time() + cooldown
            st["last_probe"] = time.time()
            _log(f"BACKUP_BREAKER_OPEN 连败{s}次，冷却{cooldown:.0f}s")
        _save_state(st)
        out = _try_backup(messages, max_tokens, temperature, reasoning=reasoning)
        if out is not None:
            return out
        raise e


class LLMBackupDown(RuntimeError):
    pass


def _log(msg):
    try:
        import llm
        llm._log(msg)
    except Exception:  # noqa: BLE001
        print("[llm_backup]", msg, flush=True)


def install():
    """对 llm.chat 打补丁（幂等）。main.py 导入本模块即生效。"""
    global _orig_chat
    import llm
    if _orig_chat is None:
        _orig_chat = llm.chat
        llm.chat = _chat_with_backup
        # 导入期 logging 尚未配置，journal 只收得到裸 print
        print("[llm_backup] D-017 备用LLM通道已挂载 model=" + BACKUP_LLM["model"], flush=True)


install()
