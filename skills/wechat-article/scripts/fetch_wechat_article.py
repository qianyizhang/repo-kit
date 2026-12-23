#!/usr/bin/env python3
"""Fetch and extract clean text and metadata from public mp.weixin.qq.com articles."""

from __future__ import annotations

import argparse
import gzip
import html
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import zlib
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from html.parser import HTMLParser
from pathlib import Path

ALLOWED_HOSTS = {"mp.weixin.qq.com"}
ALLOWED_REDIRECT_SUFFIX = ".weixin.qq.com"
DEFAULT_TIMEOUT = 15.0
DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)

VOID_ELEMENTS = frozenset(
    {
        "area",
        "base",
        "br",
        "col",
        "embed",
        "hr",
        "img",
        "input",
        "link",
        "meta",
        "param",
        "source",
        "track",
        "wbr",
    }
)
BLOCK_ELEMENTS = frozenset(
    {
        "article",
        "aside",
        "blockquote",
        "dd",
        "div",
        "dl",
        "dt",
        "figcaption",
        "figure",
        "footer",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "header",
        "hr",
        "li",
        "main",
        "nav",
        "ol",
        "p",
        "pre",
        "section",
        "table",
        "tr",
        "ul",
    }
)
SKIP_ELEMENTS = frozenset({"noscript", "script", "style", "template"})
ZERO_WIDTH_RE = re.compile(r"[\u200b\u200c\u200d\ufeff]")
WHITESPACE_RE = re.compile(r"[ \t\r\f\v]+")

CHALLENGE_URL_MARKERS = ("wappoc_appmsgcaptcha", "verify")
CHALLENGE_HTML_MARKERS = (
    "wappoc_appmsgcaptcha",
    "环境异常",
    "完成验证后即可继续访问",
    "访问过于频繁",
)


class WeChatArticleError(RuntimeError):
    """Structured failure when fetching or parsing a WeChat article."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass(frozen=True)
class ArticleImage:
    url: str
    alt: str = ""


@dataclass(frozen=True)
class FetchStats:
    wire_bytes: int
    html_chars: int
    text_chars: int
    content_encoding: str


@dataclass(frozen=True)
class WeChatArticle:
    url: str
    final_url: str
    title: str
    account: str
    author: str
    published_at: str
    published_ts: int | None
    description: str
    cover_image: str
    paragraphs: list[str]
    images: list[ArticleImage]
    stats: FetchStats

    @property
    def text(self) -> str:
        return "\n\n".join(self.paragraphs)

    def to_dict(self) -> dict[str, object]:
        return {
            "url": self.url,
            "final_url": self.final_url,
            "title": self.title,
            "account": self.account,
            "author": self.author,
            "published_at": self.published_at,
            "published_ts": self.published_ts,
            "description": self.description,
            "cover_image": self.cover_image,
            "paragraphs": self.paragraphs,
            "text": self.text,
            "images": [asdict(image) for image in self.images],
            "stats": asdict(self.stats),
        }


def validate_url(url: str) -> str:
    parsed = urllib.parse.urlsplit(url.strip())
    host = (parsed.hostname or "").lower()
    if parsed.scheme not in {"http", "https"} or host not in ALLOWED_HOSTS:
        raise WeChatArticleError(
            "invalid_url",
            f"Only http(s) URLs on mp.weixin.qq.com are supported: {url}",
        )
    return parsed.geturl()


class _WeChatRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        resolved = urllib.parse.urljoin(req.full_url, newurl)
        parsed = urllib.parse.urlsplit(resolved)
        host = (parsed.hostname or "").lower()
        if parsed.scheme not in {"http", "https"} or not (
            host in ALLOWED_HOSTS or host.endswith(ALLOWED_REDIRECT_SUFFIX)
        ):
            raise WeChatArticleError("blocked_redirect", f"Refused redirect outside weixin.qq.com: {resolved}")
        return super().redirect_request(req, fp, code, msg, headers, resolved)


def decode_body(raw: bytes, content_encoding: str, charset: str) -> str:
    encoding = content_encoding.lower().strip()
    if "gzip" in encoding:
        payload = gzip.decompress(raw)
    elif "deflate" in encoding:
        try:
            payload = zlib.decompress(raw)
        except zlib.error:
            payload = zlib.decompress(raw, -zlib.MAX_WBITS)
    else:
        payload = raw
    return payload.decode(charset or "utf-8", errors="replace")


def fetch_html(url: str, *, timeout: float = DEFAULT_TIMEOUT) -> tuple[str, str, int, str]:
    target = validate_url(url)
    request = urllib.request.Request(
        target,
        headers={
            "User-Agent": DEFAULT_USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate",
        },
    )
    opener = urllib.request.build_opener(_WeChatRedirectHandler())
    try:
        with opener.open(request, timeout=timeout) as response:
            raw = response.read()
            final_url = response.geturl()
            content_encoding = response.headers.get("Content-Encoding", "identity")
            charset = response.headers.get_content_charset() or "utf-8"
    except WeChatArticleError:
        raise
    except urllib.error.HTTPError as exc:
        raise WeChatArticleError("http_error", f"HTTP {exc.code} fetching {target}") from exc
    except urllib.error.URLError as exc:
        raise WeChatArticleError("network_error", f"Network error fetching {target}: {exc.reason}") from exc
    except TimeoutError as exc:
        raise WeChatArticleError("timeout", f"Timed out after {timeout:.1f}s fetching {target}") from exc
    return decode_body(raw, content_encoding, charset), final_url, len(raw), content_encoding


def clean_inline_text(value: str) -> str:
    cleaned = ZERO_WIDTH_RE.sub("", value).replace("\xa0", " ")
    lines = [WHITESPACE_RE.sub(" ", line).strip() for line in cleaned.splitlines()]
    non_empty = [line for line in lines if line]
    return "\n".join(non_empty)


def unescape_js_string(value: str) -> str:
    def _replace_hex(match: re.Match[str]) -> str:
        return chr(int(match.group(1), 16))

    text = re.sub(r"\\x([0-9a-fA-F]{2})", _replace_hex, value)
    text = text.replace(r"\/", "/").replace(r"\"", '"').replace(r"\'", "'")
    return html.unescape(text).strip()


class _WeChatHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.meta: dict[str, str] = {}
        self.page_title_parts: list[str] = []
        self.account_parts: list[str] = []
        self.notice_parts: list[str] = []
        self.paragraphs: list[str] = []
        self.images: list[ArticleImage] = []
        self.found_content = False

        self._in_title = False
        self._account_tag: str | None = None
        self._account_depth = 0
        self._notice_tag: str | None = None
        self._notice_depth = 0
        self._content_tag: str | None = None
        self._content_depth = 0
        self._skip_tag: str | None = None
        self._skip_depth = 0
        self._cell_count = 0
        self._buffer: list[str] = []

    def _flush_buffer(self) -> None:
        if not self._buffer:
            return
        text = clean_inline_text("".join(self._buffer))
        self._buffer.clear()
        if text:
            self.paragraphs.append(text)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {key.lower(): (value or "") for key, value in attrs}
        tag = tag.lower()
        is_void = tag in VOID_ELEMENTS

        if tag == "meta":
            key = (attr_map.get("property") or attr_map.get("name") or "").lower()
            content = attr_map.get("content", "").strip()
            if key and content and key not in self.meta:
                self.meta[key] = content
            return

        if tag == "title" and not self._content_depth:
            self._in_title = True

        element_id = attr_map.get("id", "")
        classes = set(attr_map.get("class", "").split())

        if self._account_depth:
            if tag == self._account_tag and not is_void:
                self._account_depth += 1
        elif element_id == "js_name" and not is_void:
            self._account_tag = tag
            self._account_depth = 1

        if self._notice_depth:
            if tag == self._notice_tag and not is_void:
                self._notice_depth += 1
        elif (classes & {"weui-msg__title", "weui-msg__desc"}) and not is_void:
            self._notice_tag = tag
            self._notice_depth = 1

        if self._content_depth:
            if tag == self._content_tag and not is_void:
                self._content_depth += 1
            if self._skip_depth:
                if tag == self._skip_tag and not is_void:
                    self._skip_depth += 1
                return
            if tag in SKIP_ELEMENTS and not is_void:
                self._skip_tag = tag
                self._skip_depth = 1
                return
            if tag == "br":
                self._buffer.append("\n")
            elif tag == "img":
                image_url = (attr_map.get("data-src") or attr_map.get("src") or "").strip()
                if image_url and not image_url.startswith("data:"):
                    alt = clean_inline_text(attr_map.get("alt", ""))
                    self.images.append(ArticleImage(url=image_url, alt=alt))
            elif tag == "tr":
                self._flush_buffer()
                self._cell_count = 0
            elif tag in {"td", "th"}:
                if self._cell_count > 0:
                    self._buffer.append(" | ")
                self._cell_count += 1
            elif tag in BLOCK_ELEMENTS:
                self._flush_buffer()
        elif element_id == "js_content" and not is_void:
            self.found_content = True
            self._content_tag = tag
            self._content_depth = 1

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in VOID_ELEMENTS:
            return

        if tag == "title":
            self._in_title = False

        if self._account_depth and tag == self._account_tag:
            self._account_depth -= 1
            if self._account_depth == 0:
                self._account_tag = None

        if self._notice_depth and tag == self._notice_tag:
            self._notice_depth -= 1
            if self._notice_depth == 0:
                self._notice_tag = None
                self.notice_parts.append(" ")

        if self._content_depth:
            if self._skip_depth:
                if tag == self._skip_tag:
                    self._skip_depth -= 1
                    if self._skip_depth == 0:
                        self._skip_tag = None
            elif tag in BLOCK_ELEMENTS:
                self._flush_buffer()
            if tag == self._content_tag:
                self._content_depth -= 1
                if self._content_depth == 0:
                    self._content_tag = None
                    self._skip_depth = 0
                    self._skip_tag = None
                    self._flush_buffer()

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.page_title_parts.append(data)
        if self._account_depth:
            self.account_parts.append(data)
        if self._notice_depth:
            self.notice_parts.append(data)
        if self._content_depth and not self._skip_depth:
            self._buffer.append(data)


def _extract_publish_timestamp(html_text: str) -> tuple[int | None, str]:
    match = re.search(r'\bvar\s+ct\s*=\s*["\'](\d{9,12})["\']', html_text)
    if not match:
        match = re.search(r"create_time\s*:\s*['\"](\d{9,12})['\"]", html_text)
    if match:
        ts = int(match.group(1))
        iso = datetime.fromtimestamp(ts, tz=UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        return ts, iso
    human = re.search(r"create_time\s*:\s*['\"](\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}(?::\d{2})?)['\"]", html_text)
    if human:
        return None, human.group(1)
    return None, ""


def _extract_account_fallback(html_text: str) -> str:
    match = re.search(r'\bvar\s+nickname\s*=\s*htmlDecode\(\s*["\']([^"\']+)["\']\s*\)', html_text)
    if match:
        return clean_inline_text(unescape_js_string(match.group(1)))
    match = re.search(r'\bvar\s+nickname\s*=\s*["\']([^"\']+)["\']', html_text)
    if match:
        return clean_inline_text(unescape_js_string(match.group(1)))
    return ""


def _classify_missing_content(html_text: str, final_url: str, notice: str) -> WeChatArticleError:
    lower_url = final_url.lower()
    if any(marker in lower_url for marker in CHALLENGE_URL_MARKERS) or any(
        marker in html_text for marker in CHALLENGE_HTML_MARKERS
    ):
        return WeChatArticleError(
            "verification_challenge",
            "WeChat returned a verification/anti-bot challenge; open the URL in a browser instead.",
        )
    if notice:
        return WeChatArticleError("unavailable", f"WeChat article unavailable: {notice}")
    return WeChatArticleError(
        "missing_content",
        "No #js_content article body found in the returned HTML.",
    )


def parse_article_html(
    html_text: str,
    *,
    url: str = "",
    final_url: str = "",
    wire_bytes: int | None = None,
    content_encoding: str = "identity",
) -> WeChatArticle:
    parser = _WeChatHTMLParser()
    parser.feed(html_text)
    parser.close()

    notice = clean_inline_text("".join(parser.notice_parts))
    if not parser.found_content or (not parser.paragraphs and not parser.images):
        raise _classify_missing_content(html_text, final_url or url, notice)

    title = clean_inline_text(parser.meta.get("og:title") or "".join(parser.page_title_parts))
    account = clean_inline_text("".join(parser.account_parts)) or _extract_account_fallback(html_text)
    author = clean_inline_text(parser.meta.get("author", ""))
    description = clean_inline_text(parser.meta.get("og:description") or parser.meta.get("description", ""))
    cover_image = parser.meta.get("og:image", "").strip()
    canonical_url = parser.meta.get("og:url", "").strip() or url
    published_ts, published_at = _extract_publish_timestamp(html_text)

    body_text = "\n\n".join(parser.paragraphs)
    stats = FetchStats(
        wire_bytes=len(html_text.encode("utf-8")) if wire_bytes is None else wire_bytes,
        html_chars=len(html_text),
        text_chars=len(body_text),
        content_encoding=content_encoding,
    )
    return WeChatArticle(
        url=canonical_url,
        final_url=final_url or canonical_url,
        title=title,
        account=account,
        author=author,
        published_at=published_at,
        published_ts=published_ts,
        description=description,
        cover_image=cover_image,
        paragraphs=parser.paragraphs,
        images=parser.images,
        stats=stats,
    )


def format_markdown(article: WeChatArticle, *, include_images: bool = False) -> str:
    lines: list[str] = []
    if article.title:
        lines.append(f"# {article.title}")
        lines.append("")
    metadata = [
        ("Account", article.account),
        ("Author", article.author),
        ("Published", article.published_at),
        ("URL", article.url),
        ("Images", str(len(article.images))),
    ]
    for label, value in metadata:
        if value:
            lines.append(f"- **{label}:** {value}")
    if article.text:
        lines.append("")
        lines.append(article.text)
    if include_images and article.images:
        lines.extend(["", "## Images", ""])
        for index, image in enumerate(article.images, start=1):
            alt = f" ({image.alt})" if image.alt else ""
            lines.append(f"{index}. {image.url}{alt}")
    return "\n".join(lines).rstrip() + "\n"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", nargs="?", help="Public https://mp.weixin.qq.com/s/... article URL")
    parser.add_argument("--html", type=Path, help="Parse a local WeChat article HTML file instead of fetching")
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown", help="Output format")
    parser.add_argument("--output", type=Path, help="Write extracted output to a file instead of stdout")
    parser.add_argument("--include-images", action="store_true", help="Append image URLs in markdown output")
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT, help="HTTP timeout in seconds")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if bool(args.url) == bool(args.html):
        print("wechat-article [invalid_args]: pass either a URL or --html PATH", file=sys.stderr)
        return 1
    try:
        if args.html is not None:
            raw = args.html.read_bytes()
            html_text = raw.decode("utf-8", errors="replace")
            article = parse_article_html(
                html_text,
                url=args.html.as_posix(),
                final_url=args.html.as_posix(),
                wire_bytes=len(raw),
                content_encoding="file",
            )
        else:
            html_text, final_url, wire_bytes, content_encoding = fetch_html(args.url, timeout=args.timeout)
            article = parse_article_html(
                html_text,
                url=args.url,
                final_url=final_url,
                wire_bytes=wire_bytes,
                content_encoding=content_encoding,
            )
    except OSError as exc:
        print(f"wechat-article [io_error]: {exc}", file=sys.stderr)
        return 1
    except WeChatArticleError as exc:
        print(f"wechat-article [{exc.code}]: {exc.message}", file=sys.stderr)
        return 1

    rendered = (
        json.dumps(article.to_dict(), ensure_ascii=False, indent=2) + "\n"
        if args.format == "json"
        else format_markdown(article, include_images=args.include_images)
    )
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
