"""中文数字 → int（判据只读**渲染出来的自述**，需要一个解析器）。

为什么单独成文件（不是"顺手抽个函数"）
--------------------------------------
降级简报的自述是「以上 N 段分属…」，而**每加一段**，所有读这句自述的判据都要跟着改。
本项目已经因此复发两次（D-097 的 `assertIn("六段", fb)`；D-118 的 `assertIn("十一")`），
修法一直是**在 N 个测试文件里各加一个字**（`十三` 加进 3 份硬编码字典）——
那正是 D-071：「判据与它的输入不一致」的最大隐性来源。

⇒ 解析只留**一份实现**在这里；判据侧只数"实际渲染了几段"并与 `cn_to_int(自述)` 比对，
   新增段落时**不需要再动任何数字表**。

严格性：只认 一~九十九（含「十」「十一」「二十」）。不认识就返回 None，
由调用方断言失败——**不得**静默回退成某个默认值（那会让判据自己骗自己）。
"""
_ONES = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9,
         "两": 2}


def cn_to_int(text):
    """`'十三'` → 13；`'十'` → 10；`'二十五'` → 25；不认识 → None。"""
    s = (text or "").strip()
    if not s:
        return None
    if "十" in s:
        hi_s, _, lo_s = s.partition("十")
        if hi_s and hi_s not in _ONES:
            return None
        if lo_s and lo_s not in _ONES:
            return None
        hi = _ONES.get(hi_s, 1) if hi_s else 1
        lo = _ONES.get(lo_s, 0) if lo_s else 0
        return hi * 10 + lo
    if len(s) == 1:
        return _ONES.get(s)
    return None
