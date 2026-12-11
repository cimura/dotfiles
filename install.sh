#!/usr/bin/env bash
set -euo pipefail

DOTFILES_DIR="$(cd "$(dirname "$0")" && pwd)"
BACKUP_ROOT="${HOME}/.dotfiles_backup"
BACKUP_DIR=""
DRY_RUN=false

if [[ "${1:-}" == "--dry-run" || "${1:-}" == "-n" ]]; then
  DRY_RUN=true
fi

# Format: "relative_source_in_repo:target_path_under_HOME"
LINKS=(
  "zsh/.zshrc:.zshrc"
  "zsh/.zprofile:.zprofile"
  "zsh/.zshenv:.zshenv"
  "zsh/.zlogin:.zlogin"
  "vim/.vimrc:.vimrc"
  "config/nvim:.config/nvim"
  # AI Agent shared instructions (Claude Code / Codex / Gemini CLI / Antigravity)
  "ai/INSTRUCTIONS.md:.claude/CLAUDE.md"
  "ai/INSTRUCTIONS.md:.codex/AGENTS.md"
  "ai/INSTRUCTIONS.md:.gemini/GEMINI.md"
  # AI Agent portable skills
  "ai/skills/sync-claude-best-practices:.agents/skills/sync-claude-best-practices"
  "ai/skills/sync-claude-best-practices:.claude/skills/sync-claude-best-practices"
  "ai/skills/sync-claude-best-practices:.gemini/skills/sync-claude-best-practices"
)

ensure_backup_dir() {
  if [[ -z "${BACKUP_DIR}" ]]; then
    BACKUP_DIR="${BACKUP_ROOT}/$(date +%Y%m%d_%H%M%S)"
    if [[ "${DRY_RUN}" == false ]]; then
      mkdir -p "${BACKUP_DIR}"
    fi
  fi
}

link_item() {
  local rel_src="$1"
  local rel_dst="$2"
  local src="${DOTFILES_DIR}/${rel_src}"
  local dst="${HOME}/${rel_dst}"

  if [[ ! -e "${src}" && ! -L "${src}" ]]; then
    echo "[warn] source not found, skipping: ${src}"
    return
  fi

  # Already linked to the exact target
  if [[ -L "${dst}" && "$(readlink "${dst}")" == "${src}" ]]; then
    echo "[skip] ${dst} -> ${src}"
    return
  fi

  # Backup existing file, directory, or symlink pointing elsewhere
  if [[ -e "${dst}" || -L "${dst}" ]]; then
    ensure_backup_dir
    local backup_path="${BACKUP_DIR}/${rel_dst}"
    echo "[backup] ${dst} -> ${backup_path}"
    if [[ "${DRY_RUN}" == false ]]; then
      mkdir -p "$(dirname "${backup_path}")"
      mv "${dst}" "${backup_path}"
    fi
  fi

  echo "[link] ${dst} -> ${src}"
  if [[ "${DRY_RUN}" == false ]]; then
    mkdir -p "$(dirname "${dst}")"
    ln -s "${src}" "${dst}"
  fi
}

echo "Dotfiles directory: ${DOTFILES_DIR}"
if [[ "${DRY_RUN}" == true ]]; then
  echo "(dry-run mode: no changes will be made)"
fi

for entry in "${LINKS[@]}"; do
  rel_src="${entry%%:*}"
  rel_dst="${entry#*:}"
  link_item "${rel_src}" "${rel_dst}"
done

if [[ -n "${BACKUP_DIR}" ]]; then
  echo "Backups saved to: ${BACKUP_DIR}"
fi
echo "Done."
