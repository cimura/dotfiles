# dotfiles

個人用の Zsh / Vim / Neovim 設定ファイルを Git 管理するためのリポジトリです。

## 構成

```text
dotfiles/
├── install.sh         # シンボリックリンク作成スクリプト（既存ファイルは自動バックアップ）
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
