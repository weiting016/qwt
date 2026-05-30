#!/usr/bin/env bash
# start.sh — 一键启动 Typing-Flow 前后端
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

BACKEND_PORT=9933
FRONTEND_PORT=38914
BACKEND_PID=""
FRONTEND_PID=""

# ── 颜色 ──────────────────────────────────────────────
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

info()  { echo -e "${GREEN}[INFO]${NC} $*"; }
warn()  { echo -e "${YELLOW}[WARN]${NC} $*"; }
error() { echo -e "${RED}[ERROR]${NC} $*"; }

# ── 清理函数 ──────────────────────────────────────────
cleanup() {
    echo ""
    info "正在停止服务..."
    [ -n "$FRONTEND_PID" ] && kill "$FRONTEND_PID" 2>/dev/null && info "前端已停止"
    [ -n "$BACKEND_PID" ]  && kill "$BACKEND_PID"  2>/dev/null && info "后端已停止"
    exit 0
}
trap cleanup SIGINT SIGTERM

# ── 检查依赖 ──────────────────────────────────────────
check_deps() {
    local missing=0
    for cmd in python3 node npm; do
        if ! command -v "$cmd" &>/dev/null; then
            error "未找到 $cmd，请先安装"
            missing=1
        fi
    done
    [ "$missing" -eq 1 ] && exit 1
}

# ── 释放端口 ──────────────────────────────────────────
kill_port() {
    local port=$1
    local pids
    pids=$(lsof -ti :"$port" 2>/dev/null || true)
    if [ -n "$pids" ]; then
        warn "端口 $port 被占用，正在释放..."
        for pid in $pids; do
            kill "$pid" 2>/dev/null && info "已停止进程 $pid (端口 $port)"
        done
        sleep 1
        # 如果还没释放就强杀
        pids=$(lsof -ti :"$port" 2>/dev/null || true)
        if [ -n "$pids" ]; then
            for pid in $pids; do
                kill -9 "$pid" 2>/dev/null && warn "已强制停止进程 $pid"
            done
            sleep 1
        fi
    fi
}

# ── 等待端口就绪 ──────────────────────────────────────
wait_for_port() {
    local port=$1 name=$2 max=30 i=0
    while [ "$i" -lt "$max" ]; do
        if lsof -ti :"$port" &>/dev/null; then
            info "$name 已就绪 (端口 $port)"
            return 0
        fi
        sleep 1
        i=$((i + 1))
    done
    error "$name 启动超时 (等待 ${max}s)"
    return 1
}

# ── 主流程 ────────────────────────────────────────────
echo "=========================================="
echo "  Typing-Flow 启动脚本"
echo "=========================================="
echo ""

# 1) 检查依赖
info "检查依赖..."
check_deps

# 2) 检查字典数据库
if [ ! -f "database/ecdict.db" ]; then
    warn "字典数据库不存在，请先运行: python3 scripts/_setup_ecdict.py"
fi

# 3) 安装前端依赖
if [ ! -d "frontend/node_modules" ]; then
    info "安装前端依赖..."
    (cd frontend && npm install)
fi

# 4) 释放端口
kill_port "$BACKEND_PORT"
kill_port "$FRONTEND_PORT"

# 5) 启动后端
info "启动后端 (端口 $BACKEND_PORT)..."
python3 backend/main.py &
BACKEND_PID=$!

# 6) 启动前端
info "启动前端 (端口 $FRONTEND_PORT)..."
(cd frontend && npm run dev) &
FRONTEND_PID=$!

# 7) 等待就绪
echo ""
wait_for_port "$BACKEND_PORT" "后端"
wait_for_port "$FRONTEND_PORT" "前端"

echo ""
echo "=========================================="
info "启动完成！"
echo "  前端:  http://localhost:$FRONTEND_PORT"
echo "  后端:  http://localhost:$BACKEND_PORT"
echo "  按 Ctrl+C 停止所有服务"
echo "=========================================="

wait
