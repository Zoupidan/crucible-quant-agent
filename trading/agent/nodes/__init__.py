"""节点注册表（状态图节点闭包：audit 必须注册，否则 evolve->audit 会崩溃）。"""
from learn import run as learn_run
from knowledge import run as knowledge_run
from strategy import run as strategy_run
from backtest import run as backtest_run
from analyze import run as analyze_run
from challenge import run as challenge_run
from optimize import run as optimize_run
from control import run as control_run
from evolve import run as evolve_run
from self_improve import run as self_improve_run
from audit import run as audit_run

NODES = {
    "learn": learn_run,
    "knowledge": knowledge_run,
    "strategy": strategy_run,
    "backtest": backtest_run,
    "analyze": analyze_run,
    "challenge": challenge_run,
    "optimize": optimize_run,
    "control": control_run,
    "evolve": evolve_run,
    "self_improve": self_improve_run,
    "audit": audit_run,
}
