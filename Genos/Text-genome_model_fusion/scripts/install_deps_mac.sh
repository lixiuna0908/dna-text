#!/bin/bash
# Mac M 芯片依赖安装脚本
# 解决 pkg_resources、SSL 等常见问题

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
GENOS_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
REQUIREMENTS="${GENOS_DIR}/requirements-mac.txt"

cd "$GENOS_DIR"

echo "========== 安装 Genos Mac 依赖 =========="
echo "  项目目录: $GENOS_DIR"
echo "  Python: $(python3 --version)"
echo "================================================"

# 1. 先安装构建基础（解决 pkg_resources 错误）
echo ""
echo "[1/3] 安装 setuptools、wheel..."
pip install --upgrade pip setuptools wheel

# 2. 若代理导致 SSL 失败，可取消代理
# unset http_proxy https_proxy HTTP_PROXY HTTPS_PROXY

# 3. 安装主依赖
echo ""
echo "[2/3] 安装 requirements-mac.txt..."
pip install -r "$REQUIREMENTS" || {
    echo ""
    echo "⚠️ 安装失败。若为 pkg_resources 错误，可尝试:"
    echo "   PIP_NO_BUILD_ISOLATION=1 pip install -r requirements-mac.txt"
    echo ""
    echo "若仍失败，建议用 Python 3.11 重建虚拟环境:"
    echo "   deactivate && rm -rf venv_dna_text"
    echo "   python3.11 -m venv venv_dna_text && source venv_dna_text/bin/activate"
    exit 1
}
echo ""
echo "[3/3] ✅ 安装完成"

echo ""
echo "安装完成！激活环境后执行:"
echo "  cd Text-genome_model_fusion"
echo "  bash scripts/train_genos-1.2B_qwen3-4B.sh"
