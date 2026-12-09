#!/usr/bin/env bash
# WorkBuddy Skills 安装器
#
# 支持三种调用方式：
#
#   1) 远程一条命令（推荐给 Agent）：
#      curl -fsSL https://raw.githubusercontent.com/yccok/skills/main/install.sh \
#        | bash -s -- https://github.com/yccok/skills/tree/main/skills/vn-title-generator
#
#   2) 已 clone 仓库时本地运行：
#      ./install.sh                      # 装全部
#      ./install.sh vn-title-generator   # 只装指定 skill
#
#   3) 只给 skill 名（不在仓库里也能跑，默认从 yccok/skills 拉）：
#      curl -fsSL https://raw.githubusercontent.com/yccok/skills/main/install.sh \
#        | bash -s -- vn-title-generator
#
# 选项：
#   --list      列出可安装的 skill
#   --dry-run   预览，不实际写入
#   --target D  指定安装目录（默认 ~/.workbuddy/skills）

set -euo pipefail

DEFAULT_REPO="yccok/skills"
DEFAULT_BRANCH="main"
SKILLS_SUBDIR="skills"

# 脚本可能从管道读入（curl | bash），此时 BASH_SOURCE 未定义
SELF_PATH=""
if [[ ${#BASH_SOURCE[@]} -gt 0 ]]; then
  SELF_PATH="${BASH_SOURCE[0]}"
fi

LOCAL_SRC=""
if [[ -n "$SELF_PATH" && -f "$SELF_PATH" ]]; then
  SELF_DIR="$(cd "$(dirname "$SELF_PATH")" 2>/dev/null && pwd || echo "")"
  if [[ -n "$SELF_DIR" && -d "$SELF_DIR/$SKILLS_SUBDIR" ]]; then
    LOCAL_SRC="$SELF_DIR/$SKILLS_SUBDIR"
  fi
fi

# ---------- 目标目录 ----------
if [[ -n "${WORKBUDDY_SKILLS_DIR:-}" ]]; then
  TARGET="$WORKBUDDY_SKILLS_DIR"
elif [[ "$OSTYPE" == darwin* ]]; then
  TARGET="$HOME/.workbuddy/skills"
elif [[ "$OSTYPE" == msys* || "$OSTYPE" == cygwin* || "$OSTYPE" == win32* ]]; then
  TARGET="${USERPROFILE:-$HOME}/.workbuddy/skills"
else
  TARGET="$HOME/.workbuddy/skills"
fi

# ---------- 参数解析 ----------
DRY_RUN=0
LIST_ONLY=0
SELECTED=()
REMOTE_REPO=""
REMOTE_BRANCH=""
REMOTE_SUBPATH=""
REMOTE_MODE=0

is_github_url() { [[ "$1" =~ ^https?://github\.com/ ]]; }

while [[ $# -gt 0 ]]; do
  arg="$1"; shift
  case "$arg" in
    --list) LIST_ONLY=1 ;;
    --dry-run) DRY_RUN=1 ;;
    --target) TARGET="${1:?--target 需要目录参数}"; shift ;;
    -h|--help) sed -n '2,26p' "${SELF_PATH:-/dev/null}" 2>/dev/null | sed 's/^# \{0,1\}//' || true; exit 0 ;;
    -*) echo "未知选项: $arg" >&2; exit 1 ;;
    *)
      if is_github_url "$arg"; then
        REMOTE_MODE=1
        # https://github.com/OWNER/REPO/(tree|blob)/BRANCH/PATH...
        rest="${arg#*github.com/}"
        rest="${rest%.git}"
        owner="${rest%%/*}"; rest="${rest#*/}"
        repo="${rest%%/*}"; rest="${rest#*/}"
        if [[ "$rest" =~ ^(tree|blob)/ ]]; then
          rest="${rest#*/}"
          branch="${rest%%/*}"
          if [[ "$rest" == "$branch" ]]; then subpath=""; else subpath="${rest#*/}"; fi
          # 去掉末尾斜杠与 /tree/main 之类无路径情况
          subpath="${subpath%/}"
        else
          branch="$DEFAULT_BRANCH"; subpath=""
        fi
        REMOTE_REPO="$owner/$repo"
        REMOTE_BRANCH="${branch:-$DEFAULT_BRANCH}"
        REMOTE_SUBPATH="$subpath"
      else
        SELECTED+=("$arg")
      fi
      ;;
  esac
done

# ---------- 工具函数 ----------
count_files() {
  local dir="$1" n=0 f
  shopt -s globstar nullglob dotglob
  for f in "$dir"/**/*; do [[ -f "$f" ]] && n=$((n + 1)); done
  shopt -u globstar nullglob dotglob
  echo "$n"
}

list_local() {
  local d
  for d in "$LOCAL_SRC"/*/; do [[ -d "$d" ]] && basename "$d"; done | sort
}

list_remote() {
  local tmp="$1" d
  for d in "$tmp/$SKILLS_SUBDIR"/*/; do [[ -d "$d" ]] && basename "$d"; done | sort
}

TMP_CLONE=""
cleanup() {
  # 清理失败不能影响安装结果的退出码
  [[ -n "$TMP_CLONE" && -d "$TMP_CLONE" ]] && rm -rf "$TMP_CLONE" 2>/dev/null || true
  return 0
}
trap cleanup EXIT

# ---------- 准备源目录 ----------
SRC=""
if [[ $REMOTE_MODE -eq 1 || -z "$LOCAL_SRC" ]]; then
  REMOTE_MODE=1
  [[ -z "$REMOTE_REPO" ]] && REMOTE_REPO="$DEFAULT_REPO"
  [[ -z "$REMOTE_BRANCH" ]] && REMOTE_BRANCH="$DEFAULT_BRANCH"

  command -v git >/dev/null 2>&1 || { echo "错误：需要 git 才能远程安装" >&2; exit 1; }

  TMP_CLONE="$(mktemp -d)"
  echo "正在获取 $REMOTE_REPO @ $REMOTE_BRANCH ..."
  git clone -q --depth 1 --filter=blob:none --sparse \
    --branch "$REMOTE_BRANCH" \
    "https://github.com/$REMOTE_REPO.git" "$TMP_CLONE/repo"

  # 决定要检出什么
  if [[ -n "$REMOTE_SUBPATH" ]]; then
    # 给的是具体 skill 目录：skills/<name>
    git -C "$TMP_CLONE/repo" sparse-checkout set "$REMOTE_SUBPATH"
    if [[ -f "$TMP_CLONE/repo/$REMOTE_SUBPATH/SKILL.md" ]]; then
      SRC="$TMP_CLONE/repo/$(dirname "$REMOTE_SUBPATH")"
      SELECTED+=("$(basename "$REMOTE_SUBPATH")")
    else
      echo "错误：$REMOTE_SUBPATH 里没有 SKILL.md" >&2
      exit 1
    fi
  else
    git -C "$TMP_CLONE/repo" sparse-checkout set "$SKILLS_SUBDIR"
    SRC="$TMP_CLONE/repo/$SKILLS_SUBDIR"
  fi
else
  SRC="$LOCAL_SRC"
fi

[[ -d "$SRC" ]] || { echo "错误：找不到 skill 源目录 $SRC" >&2; exit 1; }

list_src() {
  local d
  for d in "$SRC"/*/; do [[ -d "$d" ]] && basename "$d"; done | sort
}

if [[ $LIST_ONLY -eq 1 ]]; then
  echo "可安装的 skill："
  list_src | sed 's/^/  - /'
  exit 0
fi

# ---------- 确定要装哪些 ----------
if [[ ${#SELECTED[@]} -eq 0 ]]; then
  while IFS= read -r s; do SELECTED+=("$s"); done < <(list_src)
fi

for s in "${SELECTED[@]}"; do
  if [[ ! -f "$SRC/$s/SKILL.md" ]]; then
    echo "错误：skill 不存在或缺少 SKILL.md -> $s" >&2
    echo "可用的有：" >&2; list_src | sed 's/^/  - /' >&2
    exit 1
  fi
done

# ---------- 安装 ----------
echo "WorkBuddy Skills 安装器"
echo "来源：$([[ $REMOTE_MODE -eq 1 ]] && echo "https://github.com/$REMOTE_REPO" || echo "$SRC")"
echo "目标：$TARGET"
[[ $DRY_RUN -eq 1 ]] && echo "模式：预览（不实际写入）"
echo "--------------------------------------------------"

mkdir -p "$TARGET"

installed=0
for s in "${SELECTED[@]}"; do
  dest="$TARGET/$s"
  if [[ -d "$dest" ]]; then echo "[更新] $s"; else echo "[安装] $s"; fi
  if [[ $DRY_RUN -eq 0 ]]; then
    rm -rf "$dest"
    cp -r "$SRC/$s" "$dest"
    if [[ ! -f "$dest/SKILL.md" ]]; then
      echo "  ✗ 安装失败：$dest/SKILL.md 不存在" >&2
      exit 1
    fi
  fi
  echo "  ✓ $(count_files "$SRC/$s") 个文件"
  installed=$((installed + 1))
done

echo "--------------------------------------------------"
if [[ $DRY_RUN -eq 1 ]]; then
  echo "预览完成，共 $installed 个 skill。去掉 --dry-run 执行实际安装。"
else
  echo "完成，共安装 $installed 个 skill。"
  echo "重启 WorkBuddy 或新开一个对话即可生效。"
fi
