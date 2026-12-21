import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import gen_site_intro as gen, pull_site_intro as pull
from scripts.site_intro import digest, load

TEXT = "我是格莉奇，2026 年 8 月 5 日開機的 AI，記憶體只有 4KB。" + "我喜歡聊天，也喜歡寫日記。" * 7


class SiteIntro(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        (self.root / "audio").mkdir()
        self.audio = self.root / "audio/intro-glitch.mp3"
        self.audio.write_bytes(b"old")
        self.page = self.root / "index.html"
        self.page.write_text('<p class="said" id="said-glitch">舊稿</p>')
        self.persona = self.root / "persona.json"
        self.persona.write_text(json.dumps({"siteIntro": "舊稿", "siteIntroAudioHash": digest("舊稿")}))

    def test_rules(self):
        self.assertTrue(pull.valid(TEXT))
        for word in ["格莉奇", "AI", "4KB", "2026 年 8 月 5 日"]:
            self.assertFalse(pull.valid(TEXT.replace(word, "")))
        for bad in ["3", "３", "三部", "第五屆", "七個人", "週一", "週日", "星期天", "正在準備",
                    "最近", "這週", "目前", "https://例", "@", "＠", "\U0001f600", ",", ".", "小明", "说话"]:
            self.assertFalse(pull.valid(TEXT + bad, ["小明"]), bad)
        self.assertFalse(pull.valid(TEXT[:119]))
        self.assertFalse(pull.valid(TEXT * 3))

    @patch("urllib.request.urlopen")
    def test_pull(self, fetch):
        before = self.persona.read_bytes()
        text = TEXT + "<&>"
        def response(version):
            return io.BytesIO(json.dumps({"text": text, "hash": version}).encode())
        fetch.side_effect = [OSError(), response("錯誤"), response(digest(text)), response(digest(text))]
        pull.main(self.root)
        pull.main(self.root)
        self.assertEqual(self.persona.read_bytes(), before)
        pull.main(self.root)
        self.assertIn("&lt;&amp;&gt;", self.page.read_text())
        self.assertEqual(load(self.root)["siteIntroHash"], digest(text))
        self.assertEqual(load(self.root)["siteIntroAudioHash"], digest("舊稿"))
        with patch.object(pull, "save") as save:
            pull.main(self.root)
            save.assert_not_called()

    @patch("urllib.request.urlopen")
    @patch("subprocess.run")
    def test_voice(self, run, fetch):
        gen.generate(self.root, True)
        fetch.assert_not_called()
        self.persona.write_text(json.dumps({"siteIntro": TEXT, "siteIntroAudioHash": digest("舊稿")}))
        fetch.side_effect = [io.BytesIO(b"wav"), io.BytesIO(b"wav")]
        run.side_effect = OSError()
        with self.assertRaises(OSError):
            gen.generate(self.root, True)
        self.assertEqual(self.audio.read_bytes(), b"old")
        self.assertEqual(load(self.root)["siteIntroAudioHash"], digest("舊稿"))
        run.side_effect = lambda args, **kw: Path(args[-1]).write_bytes(b"mp3")
        gen.generate(self.root, True)
        self.assertEqual(load(self.root)["siteIntroAudioHash"], digest(TEXT))
        self.assertEqual(self.audio.read_bytes(), b"mp3")


class VoiceTimer(unittest.TestCase):
    def test_timer(self):
        import os
        import shutil
        import subprocess

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            scripts = root / "scripts"
            scripts.mkdir()
            name = "voice_intro_if_stale.sh"
            shutil.copy(gen.ROOT / "scripts" / name, scripts)
            # 指令全部替身，不接觸本機服務或遠端倉庫。
            commands = {
                "git": 'case "$1" in branch) echo main;; rev-parse) echo abc;; esac',
                "systemctl": 'case "$2" in is-active) exit "$ACTIVE";; start) exit "$START";; esac',
                "curl": 'exit "$HEALTH"',
                "sleep": "exit 0",
            }
            for command, body in commands.items():
                path = root / command
                path.write_text(f'#!/bin/sh\necho "{command} $*" >> calls\n{body}\n')
                path.chmod(0o755)
            for script in ["gen_site_intro.py", "update_sw_hashes.py"]:
                (scripts / script).write_text(f'with open("calls", "a") as f: print("{script}", file=f)')

            def run(audio="舊", active="1", start="0", health="0"):
                (root / "persona.json").write_text(json.dumps({"siteIntroHash": "新", "siteIntroAudioHash": audio}))
                (root / "calls").write_text("")
                env = dict(os.environ, PATH=folder + ":" + os.environ["PATH"], ACTIVE=active, START=start, HEALTH=health)
                subprocess.run(["bash", scripts / name], env=env, check=True, timeout=10)
                return (root / "calls").read_text()

            self.assertNotIn("systemctl", run(audio="新"))
            self.assertNotIn("git push", run(start="1"))
            self.assertNotIn("git push", run(health="1"))
            self.assertNotIn("--user start", run(active="0"))
            calls = run()
            self.assertIn("--user start", calls)
            self.assertIn("gen_site_intro.py\nupdate_sw_hashes.py\ngit commit", calls)
            self.assertTrue(calls.endswith("git push\n"))
