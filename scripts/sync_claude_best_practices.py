#!/usr/bin/env python3
"""Sync Claude / Anthropic blog best practices into ai/INSTRUCTIONS.md using Gemini API."""

from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

DEFAULT_MODEL = "gemini-3.5-flash-lite"
INSTRUCTIONS_PATH = Path("ai/INSTRUCTIONS.md")
PR_TITLE_PATH = Path("/tmp/sync_claude_pr_title.txt")
PR_BODY_PATH = Path("/tmp/sync_claude_pr_body.md")

BEST_PRACTICES_URL = "https://code.claude.com/docs/en/best-practices"
ENGINEERING_INDEX_URL = "https://www.anthropic.com/engineering"
USER_AGENT = "Mozilla/5.0 (compatible; dotfiles-claude-sync/1.0)"
MAX_CHARS_PER_ARTICLE = 10000
MAX_ENGINEERING_ARTICLES = 2


class _HTMLTextExtractor(HTMLParser):
    """Extract readable plain text, page title, and links from HTML."""

    SKIP_TAGS = {"script", "style", "noscript", "svg", "nav", "footer", "header"}

    def __init__(self) -> None:
        super().__init__()
        self._skip_depth = 0
        self._in_title = False
        self.title_parts: list[str] = []
        self.text_parts: list[str] = []
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        lower = tag.lower()
        if lower in self.SKIP_TAGS:
            self._skip_depth += 1
            return
        if lower == "title":
            self._in_title = True
        if lower == "a":
            for key, val in attrs:
                if key.lower() == "href" and val:
                    self.links.append(val)

    def handle_endtag(self, tag: str) -> None:
        lower = tag.lower()
        if lower in self.SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1
            return
        if lower == "title":
            self._in_title = False
        if lower in {"p", "div", "li", "h1", "h2", "h3", "h4", "br", "tr"}:
            self.text_parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title_parts.append(data)
        if self._skip_depth == 0:
            self.text_parts.append(data)


def fetch_page(url: str) -> tuple[str, str, list[str]]:
    """Fetch a web page and return (title, cleaned_text, links)."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw_bytes = resp.read()
        charset = resp.headers.get_content_charset() or "utf-8"
        html = raw_bytes.decode(charset, errors="replace")

    parser = _HTMLTextExtractor()
    parser.feed(html)
    title = re.sub(r"\s+", " ", "".join(parser.title_parts)).strip() or url
    text = re.sub(r"[ \t]+", " ", "".join(parser.text_parts))
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return title, text, parser.links


def collect_articles(article_url: str) -> list[dict[str, str]]:
    """Fetch target Claude / Anthropic best-practice articles directly via HTTP."""
    articles: list[dict[str, str]] = []

    if article_url:
        title, text, _ = fetch_page(article_url)
        articles.append(
            {
                "title": title,
                "url": article_url,
                "content": text[:MAX_CHARS_PER_ARTICLE],
            }
        )
        return articles

    # 公式ベストプラクティスガイドを取得
    try:
        title, text, _ = fetch_page(BEST_PRACTICES_URL)
        articles.append(
            {
                "title": title,
                "url": BEST_PRACTICES_URL,
                "content": text[:MAX_CHARS_PER_ARTICLE],
            }
        )
        print(f"Fetched: {BEST_PRACTICES_URL} ({len(text)} chars)")
    except Exception as exc:
        print(f"Warning: failed to fetch {BEST_PRACTICES_URL}: {exc}", file=sys.stderr)

    # Anthropic Engineeringブログ一覧から最新記事URLを抽出して上位を取得
    try:
        _, _, links = fetch_page(ENGINEERING_INDEX_URL)
        seen: set[str] = set()
        post_urls: list[str] = []
        for href in links:
            abs_url = urllib.parse.urljoin(ENGINEERING_INDEX_URL, href).split("#")[0].split("?")[0]
            if (
                abs_url.startswith("https://www.anthropic.com/engineering/")
                and abs_url != f"{ENGINEERING_INDEX_URL}/"
                and abs_url not in seen
            ):
                seen.add(abs_url)
                post_urls.append(abs_url)

        for post_url in post_urls[:MAX_ENGINEERING_ARTICLES]:
            try:
                title, text, _ = fetch_page(post_url)
                articles.append(
                    {
                        "title": title,
                        "url": post_url,
                        "content": text[:MAX_CHARS_PER_ARTICLE],
                    }
                )
                print(f"Fetched: {post_url} ({len(text)} chars)")
            except Exception as exc:
                print(f"Warning: failed to fetch {post_url}: {exc}", file=sys.stderr)
    except Exception as exc:
        print(f"Warning: failed to fetch {ENGINEERING_INDEX_URL}: {exc}", file=sys.stderr)

    return articles


def build_prompt(current_instructions: str, articles: list[dict[str, str]]) -> str:
    """Build the Gemini prompt for comparing fetched articles against INSTRUCTIONS.md."""
    article_blocks = []
    for idx, art in enumerate(articles, start=1):
        article_blocks.append(
            f"<article index=\"{idx}\" title=\"{art['title']}\" url=\"{art['url']}\">\n"
            f"{art['content']}\n"
            f"</article>"
        )
    articles_xml = "\n\n".join(article_blocks)

    return f"""You are maintaining a shared global AI agent system prompt (`ai/INSTRUCTIONS.md`) in a personal dotfiles repository.
This file is symlinked across Claude Code, Antigravity, Codex, and Gemini CLI.

Below are official Claude / Anthropic best-practice articles fetched today:
{articles_xml}

Here is the CURRENT content of `ai/INSTRUCTIONS.md`:
<current_instructions>
{current_instructions}
</current_instructions>

Rules for proposing updates:
1. Tool-agnostic first: Rewrite Claude-specific advice into universal principles that work across Claude Code, Antigravity, Codex, and Gemini CLI.
2. High signal, low bloat: Only propose meaningful, actionable improvements not already covered. If nothing genuinely useful needs to be added or improved, set `has_updates` to false.
3. Preserve explicit user preferences: Do NOT remove or contradict the user's existing language rules, comment rules, notification command, or `.tmp/design.md` / `.tmp/task.md` workflow unless clearly outdated.
4. Keep the Markdown clean, concise, and well-structured. Do not use emojis.
5. Write `summary`, `changes`, and `skipped_notes` in natural Japanese without unnecessary spaces around English words.

Respond with a valid JSON object matching this exact schema:
{{
  "has_updates": true,
  "pr_title": "docs(ai): sync best practices from Claude blog",
  "summary": "Brief Japanese summary of what was synced and why.",
  "sources": [
    {{
      "title": "Article title",
      "url": "https://..."
    }}
  ],
  "changes": [
    "Japanese bullet explaining each added or refined rule and its rationale"
  ],
  "skipped_notes": [
    "Optional Japanese bullet for notable blog items intentionally skipped"
  ],
  "updated_instructions_md": "Full updated Markdown content of ai/INSTRUCTIONS.md (or empty string if has_updates is false)"
}}
"""


def call_gemini(api_key: str, model: str, prompt: str) -> dict:
    """Call Gemini REST API with retry on transient server errors."""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    # google_searchツールを使わずPython側で記事を取得するため、無料枠で動作しJSON出力も安定する
    payload = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.2,
            "responseMimeType": "application/json",
        },
    }
    data = json.dumps(payload).encode("utf-8")
    # 一時的な503（高負荷）や429で定期実行が落ちないよう指数バックオフでリトライする
    retry_delays = [5, 15, 30]
    for attempt in range(len(retry_delays) + 1):
        req = urllib.request.Request(
            url,
            data=data,
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": api_key,
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            if exc.code in {429, 500, 502, 503, 504} and attempt < len(retry_delays):
                wait_sec = retry_delays[attempt]
                print(
                    f"Gemini API returned HTTP {exc.code}; retrying in {wait_sec}s "
                    f"(attempt {attempt + 1}/{len(retry_delays)})...",
                    file=sys.stderr,
                )
                time.sleep(wait_sec)
                continue
            raise RuntimeError(f"Gemini API HTTP {exc.code}: {body}") from exc
    raise RuntimeError("Gemini API call failed after retries.")


def extract_json_from_text(text: str) -> dict:
    """Extract and parse a JSON object from raw model output."""
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    raw = fenced.group(1) if fenced else text.strip()
    if not raw.startswith("{"):
        start = raw.find("{")
        end = raw.rfind("}")
        if start != -1 and end != -1 and end > start:
            raw = raw[start : end + 1]
    return json.loads(raw)


def build_pr_body(result: dict, fetched_articles: list[dict[str, str]]) -> str:
    """Build the Markdown PR description in Japanese."""
    sources = result.get("sources") or [
        {"title": art["title"], "url": art["url"]} for art in fetched_articles
    ]
    source_lines = [
        f"- [{item.get('title', item.get('url', 'Source'))}]({item.get('url', '')})"
        for item in sources
        if item.get("url")
    ]
    if not source_lines:
        source_lines = ["- (参照元URLなし)"]

    change_lines = [f"- {c}" for c in result.get("changes", []) if c]
    if not change_lines:
        change_lines = ["- `ai/INSTRUCTIONS.md`の更新"]

    skipped_lines = [f"- {s}" for s in result.get("skipped_notes", []) if s]
    skipped_section = ""
    if skipped_lines:
        skipped_section = "\n## 見送った項目\n" + "\n".join(skipped_lines) + "\n"

    return (
        "## 概要\n"
        f"{result.get('summary', 'Claude / Anthropic公式ブログのベストプラクティスを反映します。')}\n\n"
        "## 参照元\n"
        + "\n".join(source_lines)
        + "\n\n## 主な変更点\n"
        + "\n".join(change_lines)
        + "\n"
        + skipped_section
        + "\n## クロスAI互換性チェック\n"
        "- [ ] Claude Code / Antigravity / Codex / Gemini CLIのいずれでも矛盾なく機能する汎用表現になっている\n"
        "- [ ] 既存の個人ルール・好みを意図せず破壊していない\n"
        "- [ ] グローバルプロンプトが過度に肥大化していない\n\n"
        "## 適用方法\n"
        "マージ後、ローカルの`~/dotfiles`で`git pull`を実行すると、シンボリックリンク経由で各AIツール（`~/.claude/CLAUDE.md` / `~/.codex/AGENTS.md` / `~/.gemini/GEMINI.md`）に即時反映されます。\n"
    )


def write_github_output(outputs: dict[str, str]) -> None:
    """Append key-value pairs to GITHUB_OUTPUT when running inside GitHub Actions."""
    output_file = os.environ.get("GITHUB_OUTPUT")
    if not output_file:
        return
    with open(output_file, "a", encoding="utf-8") as fh:
        for key, value in outputs.items():
            # 改行が含まれる場合でも安全に渡せるよう単一行に正規化する
            safe_value = value.replace("\n", " ").strip()
            fh.write(f"{key}={safe_value}\n")


def main() -> int:
    """Run the sync check and write updated instructions when changes are proposed."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        print("Error: GEMINI_API_KEY environment variable is required.", file=sys.stderr)
        return 1

    if not INSTRUCTIONS_PATH.exists():
        print(f"Error: {INSTRUCTIONS_PATH} not found.", file=sys.stderr)
        return 1

    model = os.environ.get("GEMINI_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
    article_url = os.environ.get("ARTICLE_URL", "").strip()
    dry_run = os.environ.get("DRY_RUN", "false").strip().lower() == "true"

    articles = collect_articles(article_url)
    if not articles:
        print("Error: failed to fetch any target articles.", file=sys.stderr)
        return 1

    current_text = INSTRUCTIONS_PATH.read_text(encoding="utf-8")
    prompt = build_prompt(current_text, articles)

    print(f"Calling Gemini model '{model}' with {len(articles)} fetched article(s)...")
    response = call_gemini(api_key=api_key, model=model, prompt=prompt)

    candidates = response.get("candidates", [])
    if not candidates:
        raise RuntimeError(f"No candidates returned from Gemini API: {response}")

    parts = candidates[0].get("content", {}).get("parts", [])
    model_text = "\n".join(p.get("text", "") for p in parts if "text" in p).strip()
    if not model_text:
        raise RuntimeError("Empty text response from Gemini API.")

    result = extract_json_from_text(model_text)
    has_updates = bool(result.get("has_updates"))
    updated_md = (result.get("updated_instructions_md") or "").strip()

    if not has_updates or not updated_md:
        print("No actionable updates proposed.")
        write_github_output({"has_updates": "false"})
        return 0

    normalized_updated = updated_md + "\n"
    if normalized_updated == current_text:
        print("Proposed content is identical to current ai/INSTRUCTIONS.md.")
        write_github_output({"has_updates": "false"})
        return 0

    pr_title = (result.get("pr_title") or "docs(ai): sync best practices from Claude blog").strip()
    pr_body = build_pr_body(result, articles)

    if dry_run:
        print("[dry-run] Proposed PR title:", pr_title)
        print("[dry-run] Proposed PR body:\n" + pr_body)
        write_github_output({"has_updates": "false"})
        return 0

    INSTRUCTIONS_PATH.write_text(normalized_updated, encoding="utf-8")
    PR_TITLE_PATH.write_text(pr_title, encoding="utf-8")
    PR_BODY_PATH.write_text(pr_body, encoding="utf-8")

    print(f"Updated {INSTRUCTIONS_PATH} successfully.")
    write_github_output({"has_updates": "true", "pr_title": pr_title})
    return 0


if __name__ == "__main__":
    sys.exit(main())
