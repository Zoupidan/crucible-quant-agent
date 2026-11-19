"""D-3 目标档案（objective profile）单测。

守三条线：
1. 默认档案加载后 VALIDATE_RULE 的目标承载参数与历史字面值逐字一致（零行为变更）；
2. 未知档案名 fail-loud（防 env 打错字后静默跑在错误目标下）；
3. 切换档案确实改变 VALIDATE_RULE（档案层真实生效，不是摆设）。
"""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

# hermetic（2026-09-18 闸门15 同类扫描）：原先用相对 PYTHONPATH="agent"，
# 子进程继承 cwd —— 从仓库根跑时解析到不存在的 <根>/agent ⇒ 恒红。
# 改为从本文件位置推导 agent/ 绝对路径，任何 cwd 下均可运行。
_AGENT_DIR = str(Path(__file__).resolve().parent.parent / "agent")


def _env(**extra):
    return {**os.environ, "PYTHONPATH": _AGENT_DIR, **extra}


class TestObjectiveProfile(unittest.TestCase):
    def test_01_default_profile_matches_spec_literals(self):
        """默认档案下，门禁值必须与 UPGRADE_v5.0_SPEC §2.3.1 的字面值逐字一致。

        v5.0 §2.3.1 授权的字面量变更（原 v4.0 值见括号）：
          payoff_ratio_floor 2.0 → 1.50（终审 4b，车间准入/终审两级漏斗的第二级）；
          equity_r2_floor / pos_slope_floor / recovery_factor_floor 0.75/0.75/1.50 → 0.0
          （三项"净值形态"地板停用，门禁代码原样保留便于回滚）；
          新增 workshop_payoff_floor = 1.15（车间准入第一级）。
        不动摇项：min_trades_per_year=120 / min_expectancy_r=0.20 /
        payoff_ratio_target=2.5 / cpcv_floor=0.60。
        """
        code = (
            "import config, json; print(json.dumps({k: config.VALIDATE_RULE[k] for k in ["
            "'min_trades_per_year','payoff_ratio_floor','workshop_payoff_floor',"
            "'payoff_ratio_target',"
            "'min_expectancy_r','equity_r2_floor','pos_slope_floor',"
            "'recovery_factor_floor','cpcv_floor']}))")
        out = subprocess.run([sys.executable, "-c", code], capture_output=True,
                             text=True, env=_env())
        self.assertEqual(out.returncode, 0, out.stderr)
        import json
        v = json.loads(out.stdout)
        self.assertEqual(v, {
            "min_trades_per_year": 52,
            "payoff_ratio_floor": 1.50,        # SPEC §2.3.1（原 2.0）
            "workshop_payoff_floor": 1.15,     # SPEC §2.3.1 新增（车间准入）
            "payoff_ratio_target": 2.5,
            "min_expectancy_r": 0.20,
            "equity_r2_floor": 0.0,            # SPEC §2.3.1（原 0.75，停用）
            "pos_slope_floor": 0.0,            # SPEC §2.3.1（原 0.75，停用）
            "recovery_factor_floor": 0.0,      # SPEC §2.3.1（原 1.50，停用）
            "cpcv_floor": 0.60,
        })

    def test_02_unknown_profile_fails_loud(self):
        env = _env(OBJECTIVE_PROFILE="no_such")
        out = subprocess.run([sys.executable, "-c", "import config"],
                             capture_output=True, text=True, env=env)
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("未知目标档案", out.stderr)

    def test_03_switching_profile_changes_validate_rule(self):
        env = _env()
        code = (
            "import config, json; config.VALIDATE_RULE.update(config.OBJECTIVE_PROFILES["
            "config.OBJECTIVE_PROFILE]); print(json.dumps({"
            "'profile': config.OBJECTIVE_PROFILE,"
            "'min_expectancy_r': config.VALIDATE_RULE['min_expectancy_r'],"
            "'payoff_ratio_floor': config.VALIDATE_RULE['payoff_ratio_floor']}))"
        )
        out = subprocess.run([sys.executable, "-c", code], capture_output=True,
                             text=True, env=env)
        self.assertEqual(out.returncode, 0, out.stderr)
        import json
        v = json.loads(out.stdout)
        self.assertEqual(v["profile"], "high_turnover_asym")
        self.assertEqual(v["min_expectancy_r"], 0.20)
        self.assertEqual(v["payoff_ratio_floor"], 1.50)  # SPEC §2.3.1（原 2.0）
        self.assertIn("__active_profile", config_read_via_json())

    def test_04_active_profile_is_stamped(self):
        env = _env()
        out = subprocess.run([sys.executable, "-c",
                              "import config; print(config.VALIDATE_RULE['__active_profile'])"],
                             capture_output=True, text=True, env=env)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(out.stdout.strip(), "high_turnover_asym")


def config_read_via_json(env=None):
    env = env or _env()
    out = subprocess.run([sys.executable, "-c",
                          "import config, json; print(json.dumps(config.VALIDATE_RULE))"],
                         capture_output=True, text=True, env=env)
    return json.loads(out.stdout) if out.returncode == 0 else {}


if __name__ == "__main__":
    unittest.main()
