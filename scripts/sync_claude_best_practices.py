#!/usr/bin/env python3
"""Sync Claude / Anthropic blog best practices into ai/INSTRUCTIONS.md using Gemini API."""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

DEFAULT_MODEL = "gemini-3.5-flash-lite"
INSTRUCTIONS_PATH = Path("ai/INSTRUCTIONS.md")
PR_TITLE_PATH = Path("/tmp/sync_claude_pr_title.txt")
PR_BODY_PATH = Path("/tmp/sync_claude_pr_body.md")


def build_prompt(current_instructions: str, article_url: str) -> str:
    """Build the Gemini prompt for comparing official blog best practices against INSTRUCTIONS.md."""
    if article_url:
        source_instruction = (
            f"Analyze the following specific article URL using Google Search grounding: {article_url}\n"
            "Focus strictly on actionable AI-assisted software engineering best practices from this article."
        )
    else:
        source_instruction = (
            "Search for recent official Claude and Anthropic engineering blog posts and best-practice guides from:\n"
            "- https://www.anthropic.com/engineering\n"
            "- https://claude.com/blog\n"
            "- https://code.claude.com/docs/en/best-practices\n"
            "Focus on recent, high-signal, actionable best practices for AI-assisted software development "
            "(context management, instruction file hygiene, planning, verification loops, prompt clarity)."
        )

    return f"""You are maintaining a shared global AI agent system prompt (`ai/INSTRUCTIONS.md`) in a personal dotfiles repository.
This file is symlinked across Claude Code, Antigravity, Codex, and Gemini CLI.

{source_instruction}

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

Respond ONLY with a valid JSON object inside a ```json fenced code block matching this exact schema:
```json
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
```
"""


def call_gemini(api_key: str, model: str, prompt: str) -> dict:
    """Call Gemini REST API with Google Search grounding enabled."""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    # Gemini APIはgoogle_searchツールとresponseMimeTypeの併用ができないため、プロンプトでJSON出力を指定する
    payload = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "tools": [{"google_search": {}}],
        "generationConfig": {"temperature": 0.2},
    }
    data = json.dumps(payload).encode("utf-8")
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
        raise RuntimeError(f"Gemini API HTTP {exc.code}: {body}") from exc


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


def extract_grounding_sources(response: dict) -> list[dict[str, str]]:
    """Extract verified web source citations from Gemini groundingMetadata."""
    sources: list[dict[str, str]] = []
    seen_urls: set[str] = set()
    for candidate in response.get("candidates", []):
        metadata = candidate.get("groundingMetadata", {})
        for chunk in metadata.get("groundingChunks", []):
            web = chunk.get("web", {})
            uri = web.get("uri", "").strip()
            title = web.get("title", "").strip() or uri
            if uri and uri not in seen_urls:
                seen_urls.add(uri)
                sources.append({"title": title, "url": uri})
    return sources


def build_pr_body(result: dict, grounding_sources: list[dict[str, str]]) -> str:
    """Build the Markdown PR description in Japanese."""
    sources = result.get("sources") or grounding_sources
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

    current_text = INSTRUCTIONS_PATH.read_text(encoding="utf-8")
    prompt = build_prompt(current_text, article_url)

    print(f"Calling Gemini model '{model}' with Google Search grounding...")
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
    grounding_sources = extract_grounding_sources(response)
    pr_body = build_pr_body(result, grounding_sources)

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
