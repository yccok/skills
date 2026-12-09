#!/usr/bin/env bash
# WorkBuddy Skills 一键安装脚本
# 用法：
#   ./install.sh                    # 安装全部 skill
#   ./install.sh vn-title-generator # 只装指定 skill
#   ./install.sh --list             # 列出可安装的 skill
#   ./install.sh --dry-run          # 预览将要执行的复制操作

set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILLS_SRC="$REPO_DIR/skills"

# 目标目录：优先环境变量，其次默认路径
if [[ -n "${WORKBUDDY_SKILLS_DIR:-}" ]]; then
  TARGET="$WORKBUDDY_SKILLS_DIR"
elif [[ "$OSTYPE" == darwin* ]]; then
  TARGET="$HOME/.workbuddy/skills"
elif [[ "$OSTYPE" == msys* || "$OSTYPE" == cygwin* || "$OSTYPE" == win32* ]]; then
  TARGET="${USERPROFILE:-$HOME}/.workbuddy/skills"
else
  TARGET="$HOME/.workbuddy/skills"
fi

DRY_RUN=0
LIST_ONLY=0
SELECTED=()

for arg in "$@"; do
  case "$arg" in
    --list) LIST_ONLY=1 ;;
    --dry-run) DRY_RUN=1 ;;
    -h|--help)
      sed -n '2,8p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
      exit 0 ;;
    -*) echo "未知选项: $arg" >&2; exit 1 ;;
    *) SELECTED+=("$arg") ;;
  esac
done

available() {
  local d
  for d in "$SKILLS_SRC"/*/; do
    [[ -d "$d" ]] || continue
    basename "$d"
  done | sort
}

count_files() {
  local dir="$1" n=0 f
  shopt -s globstar nullglob dotglob
  for f in "$dir"/**/*; do
    [[ -f "$f" ]] && n=$((n + 1))
  done
  shopt -u globstar nullglob dotglob
  echo "$n"
}

if [[ $LIST_ONLY -eq 1 ]]; then
  echo "可安装的 skill："
  available | sed 's/^/  - /'
  exit 0
fi

if [[ ! -d "$SKILLS_SRC" ]]; then
  echo "错误：找不到 skills 目录 $SKILLS_SRC" >&2
  exit 1
fi

if [[ ${#SELECTED[@]} -eq 0 ]]; then
  while IFS= read -r s; do SELECTED+=("$s"); done < <(available)
fi

# 校验指定的 skill 是否存在
for s in "${SELECTED[@]}"; do
  if [[ ! -f "$SKILLS_SRC/$s/SKILL.md" ]]; then
    echo "错误：skill 不存在或缺少 SKILL.md -> $s" >&2
    echo "可用的有：" >&2; available | sed 's/^/  - /' >&2
    exit 1
  fi
done

echo "WorkBuddy Skills 安装器"
echo "源目录：$SKILLS_SRC"
echo "目标目录：$TARGET"
[[ $DRY_RUN -eq 1 ]] && echo "模式：预览（不实际写入）"
echo "--------------------------------------------------"

mkdir -p "$TARGET"

installed=0
for s in "${SELECTED[@]}"; do
  dest="$TARGET/$s"
  if [[ -d "$dest" ]]; then
    echo "[覆盖] $s  已存在，将更新"
  else
    echo "[安装] $s"
  fi
  if [[ $DRY_RUN -eq 0 ]]; then
    rm -rf "$dest"
    cp -r "$SKILLS_SRC/$s" "$dest"
  fi
  # 安装后自检：SKILL.md 必须存在
  if [[ $DRY_RUN -eq 0 && ! -f "$dest/SKILL.md" ]]; then
    echo "  ✗ 安装失败：$dest/SKILL.md 不存在" >&2
    exit 1
  fi
  file_count=$(count_files "$SKILLS_SRC/$s")
  echo "  ✓ $file_count 个文件"
  installed=$((installed + 1))
done

echo "--------------------------------------------------"
if [[ $DRY_RUN -eq 1 ]]; then
  echo "预览完成，共 $installed 个 skill。去掉 --dry-run 执行实际安装。"
else
  echo "完成，共安装 $installed 个 skill。"
  echo "重启 WorkBuddy 或新开一个对话即可生效。"
fi
