#!/usr/bin/env bash
# 本仓库「通过」的唯一定义：Stop 钩子（.claude/hooks/on-stop.sh）和 CI（.github/workflows/check.yml）都只跑这一个脚本。
# 任何一步失败就以非零退出；每一步都跑完再汇总，一次能看到全部问题。
#
#   bash scripts/check.sh              快的那批，几分钟内跑完
#   CHECK_SLOW=1 bash scripts/check.sh 加上慢测试（CI 的第二个作业用）
#
# 需要 python3、git、gitleaks。脚本自己不下载任何东西：本机用 brew install gitleaks，
# 云端环境的安装脚本和 CI 各自装好固定版本。不联网，也不要求旁边有其他仓库。
set -u
cd "$(dirname "$0")/.." || exit 1

log=$(mktemp)
trap 'rm -f "$log"' EXIT
fail=0

step() {
  local name=$1 start=$SECONDS
  shift
  if "$@" >"$log" 2>&1; then
    echo "ok    $name ($((SECONDS - start))s)"
  else
    echo "FAIL  $name ($((SECONDS - start))s)"
    tail -n 40 "$log" | sed 's/^/      /'
    fail=1
  fi
}

# 只留本机、不得进公开仓库的路径（.gitignore 与 CLAUDE.md「仓库性质」）。git add -f 能绕过 .gitignore，所以这里再查一遍。
never_published() {
  local hits
  hits=$(git -c core.quotePath=false ls-files | grep -E \
    '(^|/)\.env($|\.)|\.(pem|key|p12|pfx|keystore|jks|mobileprovision)$|^隐私政策\.md$|^后台功能明细\.zip$|^0[12]_.*\(1\)\.md$|^_vendor-sdk/|^docs/guides/apk-practice/|^site/static/apk-practice/|^site/content/devlog/apk-practice\.md$' |
    grep -vE '(^|/)\.env\.example$')
  [ -z "$hits" ] && return 0
  echo "这些文件只能留在本机，却被 Git 跟踪了："
  echo "$hits"
  return 1
}

# 云端会话和 CI 不经过 .githooks/pre-commit，密钥扫描在这里补上：这条分支相对主干的全部提交，加上还没提交的改动。
secrets() {
  command -v gitleaks >/dev/null 2>&1 || { echo "没有安装 gitleaks，密钥扫描没有运行"; return 1; }
  local base
  base=$(git merge-base HEAD origin/main 2>/dev/null) || { echo "找不到 origin/main，无法确定要扫描哪些提交（克隆时要带上主干的历史）"; return 1; }
  gitleaks git --log-opts="$base..HEAD" --redact --no-banner || return 1
  gitleaks git --pre-commit --redact --no-banner || return 1
  gitleaks git --pre-commit --staged --redact --no-banner
}

# 跑得慢的测试只在 CHECK_SLOW=1 时跑，免得 Stop 钩子每次都等上几分钟。
slow_tests="test-sync-oink-docs.py test-kanban-ledger.py test-publish-state.py"
# 只能在 macOS 上跑的测试：backup-runs.py 用的是 macOS 的 clonefile，是负责人本机的备份工具。
mac_only_tests="test-backup-runs.py"

unit_tests() {
  local t name rc=0
  for t in scripts/test-*.py; do
    name=${t##*/}
    case " $slow_tests " in *" $name "*) [ "${CHECK_SLOW:-0}" = 1 ] || continue ;; esac
    case " $mac_only_tests " in *" $name "*) [ "$(uname -s)" = Darwin ] || { echo "跳过 $name（只在 macOS 上跑）"; continue; } ;; esac
    python3 "$t" >"$log.unit" 2>&1 || { echo "== $t"; tail -n 30 "$log.unit"; rc=1; }
  done
  rm -f "$log.unit"
  return $rc
}

# scripts/acceptance/ 里是交给长时间会话的任务的完成标准，先由负责人审过。每份测试自己判断这条分支是不是在做
# 它那个任务，不是就跳过；云端环境里设 CHECK_GOAL=<任务名> 则强制要求做完。
acceptance_tests() {
  local t rc=0
  for t in scripts/acceptance/test-*.py; do
    [ -f "$t" ] || continue
    python3 "$t" >"$log.accept" 2>&1 || { echo "== $t"; tail -n 60 "$log.accept"; rc=1; }
  done
  rm -f "$log.accept"
  return $rc
}

step "只留本机的文件没有被跟踪" never_published
step "密钥扫描（gitleaks）" secrets
step "规划文件开头与附录的字数" python3 scripts/check-doc-size.py
step "品牌生成物与令牌一致" python3 scripts/sync-brand.py --check
step "看板能解析规划表格" python3 scripts/kanban.py --check --local --fetch 0
step "文档站页面的引用与状态" python3 scripts/check-devlog.py
step "ADR 索引与各篇头部一致" python3 scripts/adr-index.py --check
step "脚本的单元测试" unit_tests
step "在办任务的验收测试" acceptance_tests

if [ "$fail" -ne 0 ]; then
  echo "check.sh：有检查没通过"
  exit 1
fi
echo "check.sh：全部通过"
