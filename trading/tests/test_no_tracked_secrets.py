"""机械锁：被跟踪文件里不得存在凭据明文（2026-09-13 凭据事故的强制护栏）。

事故：CONTRIBUTING.md 的"提交前跑密钥模式扫描"只是**文字纪律**，无脚本无执行点，
结果 8 组活凭据进入 git、生产 SSH 私钥可被 `git cat-file --batch-all-objects` 捞出。
本测试把该纪律变成跑测试就会执行的断言；一旦有人再提交凭据，套件立刻红。

范围：本仓库（trading/）**被跟踪**文件。agent.env 等敏感运行态文件本应被
.gitignore 排除；若它们出现在被跟踪集里，本测试会直接报出来（这正是要防的）。
"""
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

import secret_scan  # noqa: E402


class TestNoTrackedSecrets(unittest.TestCase):
    def test_scanner_has_teeth(self):
        """反向自检：扫描器必须能报出确定性的凭据形状（防"永远绿"的假锁）。"""
        import tempfile
        d = tempfile.mkdtemp()
        self.addCleanup(lambda: __import__("shutil").rmtree(d, ignore_errors=True))
        p = os.path.join(d, "leak.py")
        # 2026-09-13 教训：fixture 必须**运行时拼接**。历史重写（filter-repo --replace-text）
        # 会把文件里任何 sk- 形状的**字面量**当作凭据替换掉——本自检的字面量曾被替换成
        # 占位符，导致"护栏有牙"的反向自检自己变红（护栏被自己的脱敏规则打瞎）。
        fake_key = "sk-" + "a" * 32
        with open(p, "w", encoding="utf-8") as fh:
            fh.write('API_KEY = "{}"\n'.format(fake_key))
        hits = secret_scan.scan_file(p, "leak.py")
        self.assertTrue(hits, "扫描器对 sk- 形状的凭据零检出 ⇒ 护栏是假的")

    def test_no_secrets_in_tracked_files(self):
        rc = secret_scan.main([])
        self.assertEqual(0, rc, "被跟踪文件中存在疑似凭据明文（见 stdout 明细）")

    def test_vendor_agent_env_not_tracked(self):
        """凭据存储文件绝不能被 git 跟踪。"""
        out = subprocess.run(["git", "-C", ROOT, "ls-files"], capture_output=True, text=True)
        if out.returncode != 0:
            self.skipTest("git 不可用")
        bad = [f for f in out.stdout.split("\n")
               if f and (os.path.basename(f) == "agent.env"
                         or (os.path.basename(f).startswith("agent.env.")
                             # `agent.env.example` 是无真值的模板，刻意保留在跟踪集内
                             and not os.path.basename(f).endswith(".example")))]
        self.assertEqual([], bad, "agent.env* 凭据存储不得被跟踪（.example 模板除外）")


if __name__ == "__main__":
    unittest.main()
