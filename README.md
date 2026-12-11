# dotfiles

個人用の Zsh / Vim / Neovim / AI エージェント設定ファイルを Git 管理するためのリポジトリです。

## 構成

```text
dotfiles/
├── .github/workflows/
│   └── sync-claude-best-practices.yml                   # 毎週月曜にブログを比較しDraft PRを作成するワークフロー
├── install.sh         # シンボリックリンク作成スクリプト（既存ファイルは自動バックアップ）
├── scripts/
│   └── sync_claude_best_practices.py                    # Gemini APIでブログとINSTRUCTIONS.mdを比較するスクリプト
├── ai/
│   ├── INSTRUCTIONS.md                                  # 全AIツール共通のグローバルシステムプロンプト
│   └── skills/
│       └── sync-claude-best-practices/
│           └── SKILL.md                                 # Claudeブログのベストプラクティス比較・PR作成スキル
├── zsh/
│   ├── .zshrc
│   ├── .zprofile
│   ├── .zshenv
│   └── .zlogin
├── vim/
│   └── .vimrc
└── config/
    └── nvim/          # Neovim設定（lazy/ と lazy.nvim/ は .gitignore 対象）
```

### AI エージェント設定のリンク先

`./install.sh` により、単一のソースファイルを複数ツールへシンボリックリンクします。

- `ai/INSTRUCTIONS.md` → `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`, `~/.gemini/GEMINI.md`
- `ai/skills/sync-claude-best-practices` → `~/.agents/skills/`, `~/.claude/skills/`, `~/.gemini/skills/`（Claude Code / Antigravity / Codex / Gemini CLI 共通）

使い方の例（どのAIツールからでも実行可能）:
- 「`sync-claude-best-practices` を使って Claude ブログの最新ベストプラクティスを確認して PR を作って」
- もしくは `ai/skills/sync-claude-best-practices/SKILL.md` をそのままシステムプロンプト／指示書として渡して実行

### GitHub Actionsによる定期自動チェック（毎週月曜09:00 JST + 手動実行）

`.github/workflows/sync-claude-best-practices.yml`が毎週月曜にClaude/Anthropicブログを確認し、`ai/INSTRUCTIONS.md`へ反映できる差分があれば**Draft PR**を自動作成します（未マージの同期PRが既にある場合は重複作成をスキップします）。

有効化するためのGitHubリポジトリ設定:
1. [Google AI Studio](https://aistudio.google.com/apikey)で`GEMINI_API_KEY`を発行する（無料枠で動作）
2. GitHubリポジトリの **Settings > Secrets and variables > Actions** で`GEMINI_API_KEY`を登録する
3. GitHubリポジトリの **Settings > Actions > General > Workflow permissions** で **Read and write permissions** と **Allow GitHub Actions to create and approve pull requests** を有効化する
4. **Actions > Sync Claude Best Practices > Run workflow** から手動テスト実行（特定URLの指定や`dry_run`にも対応）

## セットアップ（新しい環境への適用）

```bash
git clone <your-repo-url> ~/dotfiles
cd ~/dotfiles
./install.sh --dry-run   # 変更内容の事前確認
./install.sh             # シンボリックリンク作成
```

既存のファイルやディレクトリがある場合は、`~/.dotfiles_backup/<YYYYMMDD_HHMMSS>/` に自動で退避されます。

## 新しい設定ファイルを追加する手順

1. 対象ファイルを `~/dotfiles/` 配下へ移動する（例: `mv ~/.gitconfig ~/dotfiles/git/.gitconfig`）
2. `install.sh` の `LINKS` 配列に `"git/.gitconfig:.gitconfig"` を追記する
3. `./install.sh` を実行してシンボリックリンクを作成する
4. `git add` & `git commit` する

## リモートリポジトリへ push する場合

```bash
cd ~/dotfiles
git remote add origin <your-repo-url>
git push -u origin main
```
