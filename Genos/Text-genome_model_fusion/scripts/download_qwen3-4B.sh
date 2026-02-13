#!/bin/bash
# 下载 Qwen3-4B 模型到本地
# 模型: https://huggingface.co/Qwen/Qwen3-4B

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
MODELS_DIR="${MODELS_DIR:-/Users/work/000code/genosOnline/models}"
OUTPUT_DIR="${OUTPUT_DIR:-$MODELS_DIR/Qwen3-4B}"

echo "========== 下载 Qwen3-4B 模型 =========="
echo "  目标目录: $OUTPUT_DIR"
echo "  模型: Qwen/Qwen3-4B"
echo "================================================"

mkdir -p "$OUTPUT_DIR"

# 若代理导致连接失败，可临时取消代理后重试
# unset http_proxy https_proxy HTTP_PROXY HTTPS_PROXY

# 使用 huggingface-cli 下载（推荐）
if command -v huggingface-cli &>/dev/null; then
    huggingface-cli download Qwen/Qwen3-4B --local-dir "$OUTPUT_DIR"
elif command -v hf &>/dev/null; then
    hf download Qwen/Qwen3-4B --local-dir "$OUTPUT_DIR"
else
    echo "使用 Python 下载..."
    python3 -c "
from huggingface_hub import snapshot_download
snapshot_download(repo_id='Qwen/Qwen3-4B', local_dir='$OUTPUT_DIR')
"
fi

echo ""
echo "✅ 下载完成: $OUTPUT_DIR"
echo ""
echo "训练时指定本地路径:"
echo "  export TEXT_MODEL=$OUTPUT_DIR"
echo "  bash scripts/train_genos-1.2B_qwen3-4B.sh"
