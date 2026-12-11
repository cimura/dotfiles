---
name: sync-claude-best-practices
description: >-
  Fetch recent Claude and Anthropic blog posts or best-practice guides, compare
  their recommendations against the shared AI agent instructions in ~/dotfiles
  (ai/INSTRUCTIONS.md), propose tool-agnostic updates, and create a Pull Request
  in ~/dotfiles. Use when the user asks to sync Claude blog best practices into
  CLAUDE.md, AGENTS.md, GEMINI.md, or dotfiles.
---

# Sync Claude Best Practices to Dotfiles

You are an AI engineering assistant helping the user keep their shared global AI agent instructions (`~/dotfiles/ai/INSTRUCTIONS.md`) up to date with practical best practices from official Claude / Anthropic blogs and guides.

This workflow is **tool-agnostic**: execute it using whatever web search, web fetch, file editing, and shell tools are available in your current environment (Claude Code, Antigravity, Codex, Gemini CLI, etc.).

## Target Files

- **Dotfiles repository**: `~/dotfiles`
- **Single source of truth**: `~/dotfiles/ai/INSTRUCTIONS.md`
  - Symlinked via `~/dotfiles/install.sh` to:
    - `~/.claude/CLAUDE.md` (Claude Code)
    - `~/.codex/AGENTS.md` (Codex)
    - `~/.gemini/GEMINI.md` (Gemini CLI / Antigravity)

## Core Design Principles

When comparing and proposing edits to `ai/INSTRUCTIONS.md`, strictly follow these principles:

1. **Tool-agnostic first**: Express principles so they work cleanly across Claude Code, Antigravity, Codex, and Gemini CLI. Generalize Claude-specific features or tool names into universal engineering guidance (for example, write "use a shell command to inspect hidden directories" instead of naming a single tool's built-in function) unless a tool-specific note is explicitly requested.
2. **High signal, low bloat**: Global instructions are loaded into every session's context window. Only propose rules that are actionable, broadly useful, and likely to prevent real mistakes. Prefer tightening or simplifying redundant rules over endlessly appending new ones.
3. **Respect existing user preferences**: Never silently remove or override explicit user preferences (such as language rules, formatting rules, notification commands, or workflow conventions) without explaining why and getting explicit approval.
4. **Human-in-the-loop before PR**: Always present the comparison and proposed changes to the user and wait for approval before editing files, committing, or creating a Pull Request.

---

## Workflow

### Step 1: Discover and Select Target Articles

- If the user already provided one or more URLs, skip discovery and proceed directly to Step 2 with those URLs.
- Otherwise, use your web search or web fetch capability to check recent posts and guides from the official sources below:
  1. `https://www.anthropic.com/engineering` (Anthropic Engineering Blog)
  2. `https://claude.com/blog` (Claude Blog)
  3. `https://code.claude.com/docs/en/best-practices` (Official Best Practices Guide)
  4. `https://www.anthropic.com/news` (Anthropic News — only items with practical engineering or agent workflow takeaways)
- Present a numbered list of 5 to 8 recent, relevant articles in Japanese:
  - Title
  - Published / updated date (if available)
  - URL
  - 1-line summary of what best practices it covers
- Ask the user which article number(s) (or custom URL) they want to analyze and compare. Wait for their reply.

### Step 2: Read Selected Articles and Extract Best Practices

- Fetch and read the selected article(s) in full (or gather the key sections via web fetch/search if direct HTML fetching is restricted).
- Extract concrete, actionable practices relevant to AI-assisted software development:
  - Context and prompt hygiene
  - Planning, decomposition, and verification workflows
  - Instruction file (`CLAUDE.md` / `AGENTS.md` / `GEMINI.md`) design
  - Testing, feedback loops, and safety guardrails
- Discard marketing announcements, pricing/availability notes, and practices that only apply to a single unrelated product.

### Step 3: Compare Against Current `~/dotfiles/ai/INSTRUCTIONS.md`

- Read `~/dotfiles/ai/INSTRUCTIONS.md`.
- Optionally check `git -C ~/dotfiles log -n 5 -- ai/INSTRUCTIONS.md` to understand recent edits and avoid re-proposing already-addressed changes.
- Present a structured comparison in Japanese grouped into four sections:
  1. **反映推奨（追加・改善）**: High-leverage practices missing from or weaker in the current `INSTRUCTIONS.md`, rewritten in a tool-agnostic way.
  2. **既存ルールの整理・一般化（リファクタ提案）**: Existing lines that are outdated, overly verbose, or tied to a single tool and can be improved based on the article.
  3. **すでにカバー済み**: Practices from the article that are already satisfied by current rules.
  4. **見送り（対象外）**: Practices that are too project-specific or conflict with the user's explicit preferences, with a brief reason.
- Include a clear preview of the exact edits you plan to make to `~/dotfiles/ai/INSTRUCTIONS.md`.
- Ask the user which proposals to apply (e.g., all, specific numbers, or with adjustments). Wait for confirmation.

### Step 4: Edit on a Dedicated Git Branch

Once the user approves the changes:

1. Check repository status with `git -C ~/dotfiles status --short`.
   - If there are unrelated modified or untracked files, warn the user and **do not** stage, revert, or touch those files.
2. Check the current branch and default branch (`main`). Create a new branch from the up-to-date default branch:
   - Branch naming: `docs/sync-claude-blog-YYYYMMDD` (append a short slug if multiple runs happen on the same day).
   - If the working tree has unrelated dirty files and switching branches would conflict, stop and ask the user how to proceed.
3. Apply only the approved edits to `~/dotfiles/ai/INSTRUCTIONS.md`.
4. Review `git -C ~/dotfiles diff -- ai/INSTRUCTIONS.md` to verify the diff is clean, concise, and free of unintended changes.

### Step 5: Commit, Push, and Create a Pull Request

1. Stage only the updated file(s): `git -C ~/dotfiles add ai/INSTRUCTIONS.md`
2. Commit with a concise message (e.g., `docs(ai): sync best practices from Claude blog (YYYY-MM-DD)`).
3. Push the branch to `origin`: `git -C ~/dotfiles push -u origin <branch-name>`
4. Create a Pull Request using `gh pr create` in `~/dotfiles` with the following Japanese template:

```markdown
## 概要
Claude / Anthropic の公式ブログ記事から抽出したベストプラクティスを、共通システムプロンプト (`ai/INSTRUCTIONS.md`) へ反映します。

## 参照元
- [<記事タイトル>](<記事URL>)（<公開日>）

## 主な変更点
- <追加・変更・整理した項目と、ブログのどの原則に基づくかの理由>

## クロスAI互換性チェック
- [ ] Claude Code / Antigravity / Codex / Gemini CLI のいずれでも矛盾なく機能する汎用表現になっている
- [ ] 既存の個人ルール・好みを意図せず破壊していない
- [ ] グローバルプロンプトが過度に肥大化していない

## 適用方法
マージ後、ローカルの `~/dotfiles` で `git pull` を実行すれば、シンボリックリンク経由で各AIツール（`~/.claude/CLAUDE.md` / `~/.codex/AGENTS.md` / `~/.gemini/GEMINI.md`）に即時反映されます。
```

- If `gh` is not installed, not authenticated, or network access is restricted in the current environment, report the exact branch name, commit hash, and ready-to-run `git push` / `gh pr create` commands so the user can finish opening the PR in one step.
- Finally, report the PR URL (or next command) and a brief summary of what was changed.
