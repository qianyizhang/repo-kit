from __future__ import annotations

import gzip
import json
import subprocess
import sys
import tempfile
import unittest
import zlib
from email.message import Message
from pathlib import Path
from unittest.mock import patch

from tests.skill_scripts import load_script

SCRIPT = Path(__file__).resolve().parents[1] / "skills/wechat-article/scripts/fetch_wechat_article.py"
MODULE = load_script("skills/wechat-article/scripts/fetch_wechat_article.py")

SAMPLE_HTML = """<!doctype html>
<html>
<head>
  <meta property="og:title" content="生命是什么\uff1f&amp; 重读薛定谔" />
  <meta property="og:description" content="关于生命与时间的思考" />
  <meta property="og:url" content="https://mp.weixin.qq.com/s/example123" />
  <meta property="og:image" content="https://mmbiz.qpic.cn/cover.jpg" />
  <meta name="author" content="王晓东" />
</head>
<body>
  <a id="js_name">  知识分子  </a>
  <div id="js_content" style="visibility: hidden; opacity: 0;">
    <section>
      <p>\u200d\u200b</p>
      <p>第一段包含<span>行内</span><strong>文本</strong>与<br/>换行。</p>
      <p>未闭合段落依然不能吞掉后续脚本。
      <script>var secret = "should not appear";</script>
      <style>.hidden { display: none; }</style>
      <img data-src="https://mmbiz.qpic.cn/fig1.png" src="data:image/svg+xml;base64,abc" alt="图1" />
      <img src="https://mmbiz.qpic.cn/fig2.png" />
      <table><tr><th>列A</th><th>列B</th></tr><tr><td>值1</td><td>值2</td></tr></table>
    </section>
  </div>
  <script>
    var ct = "1797725700";
    var nickname = htmlDecode("知识分子");
    var noise = "trailing script text";
  </script>
</body>
</html>
"""


class _FakeResponse:
    def __init__(self, payload: bytes, *, final_url: str, content_encoding: str = "identity") -> None:
        self._payload = payload
        self._final_url = final_url
        self.headers = Message()
        self.headers["Content-Type"] = "text/html; charset=utf-8"
        if content_encoding != "identity":
            self.headers["Content-Encoding"] = content_encoding

    def read(self) -> bytes:
        return self._payload

    def geturl(self) -> str:
        return self._final_url

    def __enter__(self) -> _FakeResponse:
        return self

    def __exit__(self, *args: object) -> None:
        return None


class WeChatArticleTest(unittest.TestCase):
    def test_parse_extracts_metadata_clean_paragraphs_tables_images_and_stops_at_js_content(self) -> None:
        article = MODULE.parse_article_html(
            SAMPLE_HTML,
            url="https://mp.weixin.qq.com/s/example123",
            wire_bytes=512,
            content_encoding="gzip",
        )
        self.assertEqual(article.title, "生命是什么\uff1f& 重读薛定谔")
        self.assertEqual(article.account, "知识分子")
        self.assertEqual(article.author, "王晓东")
        self.assertEqual(article.published_ts, 1797725700)
        self.assertEqual(article.published_at, "2026-12-20T00:15:00Z")
        self.assertEqual(article.description, "关于生命与时间的思考")
        self.assertEqual(article.cover_image, "https://mmbiz.qpic.cn/cover.jpg")
        self.assertEqual(
            article.paragraphs,
            [
                "第一段包含行内文本与\n换行。",
                "未闭合段落依然不能吞掉后续脚本。",
                "列A | 列B",
                "值1 | 值2",
            ],
        )
        self.assertNotIn("should not appear", article.text)
        self.assertNotIn("trailing script text", article.text)
        self.assertEqual(
            [(img.url, img.alt) for img in article.images],
            [
                ("https://mmbiz.qpic.cn/fig1.png", "图1"),
                ("https://mmbiz.qpic.cn/fig2.png", ""),
            ],
        )
        self.assertEqual(article.stats.wire_bytes, 512)
        self.assertEqual(article.stats.content_encoding, "gzip")

    def test_validate_url_restricts_to_mp_weixin(self) -> None:
        self.assertEqual(
            MODULE.validate_url("https://mp.weixin.qq.com/s?__biz=MzA=&mid=1&idx=1&sn=abc"),
            "https://mp.weixin.qq.com/s?__biz=MzA=&mid=1&idx=1&sn=abc",
        )
        for bad in ("https://example.com/s/abc", "file:///etc/passwd", "ftp://mp.weixin.qq.com/s/abc"):
            with self.assertRaises(MODULE.WeChatArticleError) as ctx:
                MODULE.validate_url(bad)
            self.assertEqual(ctx.exception.code, "invalid_url")

    def test_fetch_html_requests_gzip_and_decodes_compressed_responses(self) -> None:
        captured: dict[str, object] = {}

        class _FakeOpener:
            def open(self, request, timeout=None):
                captured["accept_encoding"] = request.get_header("Accept-encoding")
                captured["timeout"] = timeout
                return _FakeResponse(
                    gzip.compress(SAMPLE_HTML.encode("utf-8")),
                    final_url=request.full_url,
                    content_encoding="gzip",
                )

        with patch.object(MODULE.urllib.request, "build_opener", return_value=_FakeOpener()):
            html_text, final_url, wire_bytes, encoding = MODULE.fetch_html(
                "https://mp.weixin.qq.com/s/example123", timeout=9.0
            )
        self.assertEqual(captured["accept_encoding"], "gzip, deflate")
        self.assertEqual(captured["timeout"], 9.0)
        self.assertEqual(final_url, "https://mp.weixin.qq.com/s/example123")
        self.assertEqual(encoding, "gzip")
        self.assertLess(wire_bytes, len(SAMPLE_HTML.encode("utf-8")))
        self.assertIn('id="js_content"', html_text)

        deflated = zlib.compress("你好".encode("utf-8"))
        self.assertEqual(MODULE.decode_body(deflated, "deflate", "utf-8"), "你好")

    def test_verification_challenge_and_deleted_notices_fail_cleanly(self) -> None:
        challenge_html = "<html><body><div class='weui-msg__title'>环境异常</div>完成验证后即可继续访问</body></html>"
        with self.assertRaises(MODULE.WeChatArticleError) as ctx:
            MODULE.parse_article_html(
                challenge_html,
                url="https://mp.weixin.qq.com/s/blocked",
                final_url="https://mp.weixin.qq.com/mp/wappoc_appmsgcaptcha",
            )
        self.assertEqual(ctx.exception.code, "verification_challenge")

        deleted_html = "<html><body><h2 class='weui-msg__title'>该内容已被发布者删除</h2></body></html>"
        with self.assertRaises(MODULE.WeChatArticleError) as ctx:
            MODULE.parse_article_html(deleted_html, url="https://mp.weixin.qq.com/s/deleted")
        self.assertEqual(ctx.exception.code, "unavailable")
        self.assertIn("该内容已被发布者删除", ctx.exception.message)

    def test_cli_offline_html_json_and_markdown_output(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            snapshot = root / "article.html"
            snapshot.write_text(SAMPLE_HTML, encoding="utf-8")
            output_file = root / "out.md"

            md_proc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--html",
                    str(snapshot),
                    "--include-images",
                    "--output",
                    str(output_file),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            self.assertEqual(md_proc.stdout, "")
            rendered = output_file.read_text(encoding="utf-8")
            self.assertIn("# 生命是什么\uff1f& 重读薛定谔", rendered)
            self.assertIn("- **Account:** 知识分子", rendered)
            self.assertIn("1. https://mmbiz.qpic.cn/fig1.png (图1)", rendered)

            json_proc = subprocess.run(
                [sys.executable, str(SCRIPT), "--html", str(snapshot), "--format", "json"],
                check=True,
                capture_output=True,
                text=True,
            )
            payload = json.loads(json_proc.stdout)
            self.assertEqual(payload["account"], "知识分子")
            self.assertEqual(len(payload["paragraphs"]), 4)
            self.assertEqual(len(payload["images"]), 2)

    def test_cli_rejects_non_wechat_url_without_stdout(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "https://example.com/article"],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(proc.stdout, "")
        self.assertIn("[invalid_url]", proc.stderr)


if __name__ == "__main__":
    unittest.main()
