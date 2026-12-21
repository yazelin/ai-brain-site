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
        self.assertTrue(pull.valid(TEXT.replace("開機", "第一次開機")))
        self.assertFalse(pull.valid(TEXT + "第一屆"))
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

    def proposal(self, audio):
        return io.BytesIO(json.dumps({"text": TEXT, "hash": digest(TEXT), "audio": audio}).encode())

    @patch("urllib.request.urlopen")
    def test_pair_and_skip(self, fetch):
        name = f"site-intro-{digest(TEXT)}.mp3"
        fetch.side_effect = [self.proposal(name), io.BytesIO(b"ID3test"), self.proposal(name)]
        pull.main(self.root)
        self.assertTrue(fetch.call_args.args[0].endswith("/" + name))
        self.assertEqual(self.audio.read_bytes(), b"ID3test")
        self.assertEqual(load(self.root)["siteIntroAudioHash"], digest(TEXT))
        self.assertIn(TEXT, self.page.read_text())
        pull.main(self.root)
        self.assertEqual(fetch.call_count, 3)

    @patch("urllib.request.urlopen")
    def test_late_audio(self, fetch):
        fetch.side_effect = [self.proposal(None), self.proposal(f"site-intro-{digest(TEXT)}.mp3"),
                             io.BytesIO(b"\xff\xfbframe")]
        pull.main(self.root)
        self.assertEqual(self.audio.read_bytes(), b"old")
        self.assertNotEqual(load(self.root)["siteIntroAudioHash"], digest(TEXT))
        before = self.page.stat().st_ino
        pull.main(self.root)
        self.assertEqual(self.page.stat().st_ino, before)
        self.assertEqual(self.audio.read_bytes(), b"\xff\xfbframe")
        self.assertEqual(load(self.root)["siteIntroAudioHash"], digest(TEXT))

    @patch("urllib.request.urlopen")
    def test_bad_audio_preserves_pair(self, fetch):
        name = f"site-intro-{digest(TEXT)}.mp3"
        for bad in ["../" + name, "site-intro-000000000000.mp3", ""]:
            fetch.side_effect = [self.proposal(bad)]
            pull.main(self.root)
        for bad in [OSError(), io.BytesIO(b"ID3" + bytes(pull.MAX_AUDIO)), io.BytesIO(b"\xff\xdf")]:
            fetch.side_effect = [self.proposal(name), bad]
            pull.main(self.root)
        self.assertEqual(self.audio.read_bytes(), b"old")
        self.assertEqual(load(self.root)["siteIntro"], "舊稿")
        self.assertIn("舊稿", self.page.read_text())
