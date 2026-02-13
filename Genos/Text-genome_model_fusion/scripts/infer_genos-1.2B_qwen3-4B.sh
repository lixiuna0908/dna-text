#!/bin/bash
# 案例2：基因模型+文本模型疾病预测 - 推理脚本
# Genos-1.2B + Qwen3-4B，适配 Apple M 系列芯片 (MPS)
# 在 KEGG 测试集上评估并输出预测结果 CSV

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$PROJECT_DIR"

# 训练得到的 checkpoint 路径（可设置 CKPT_PATH 或使用下方自动查找）
CKPT_PATH="${CKPT_PATH:-}"
if [ -z "$CKPT_PATH" ]; then
    # 自动查找最新 checkpoint：优先 best.ckpt，否则 last.ckpt
    LATEST_DIR=$(ls -td checkpoints/kegg_genos12b_qwen4b-kegg-Qwen3-4B-* 2>/dev/null | head -1)
    if [ -n "$LATEST_DIR" ]; then
        if [ -f "$LATEST_DIR/best.ckpt" ]; then
            CKPT_PATH="$LATEST_DIR/best.ckpt"
        elif [ -f "$LATEST_DIR/last.ckpt" ]; then
            CKPT_PATH="$LATEST_DIR/last.ckpt"
        fi
    fi
fi
if [ -z "$CKPT_PATH" ] || [ ! -f "$CKPT_PATH" ]; then
    echo "错误: 未找到 checkpoint，请设置 CKPT_PATH"
    echo "示例: export CKPT_PATH=checkpoints/kegg_genos12b_qwen4b-kegg-Qwen3-4B-20250101-120000/best.ckpt"
    exit 1
fi

# 模型路径（需与训练时一致）
CACHE_DIR="${CACHE_DIR:-$PROJECT_DIR/model_weights}"
DNA_MODEL="${DNA_MODEL:-BGI-HangzhouAI/Genos-1.2B}"
TEXT_MODEL="${TEXT_MODEL:-Qwen/Qwen3-4B}"

# 推理结果输出目录
OUTPUT_DIR="${OUTPUT_DIR:-$(dirname "$CKPT_PATH")}"

echo "========== Genos-1.2B + Qwen3-4B KEGG 推理 (Apple M 系列) =========="
echo "  Checkpoint: $CKPT_PATH"
echo "  输出目录:   $OUTPUT_DIR"
echo "================================================"

export PYTORCH_ENABLE_MPS_FALLBACK=1

python train_dna_qwen.py \
    --test_only True \
    --ckpt_path "$CKPT_PATH" \
    --output_dir "$OUTPUT_DIR" \
    --cache_dir "$CACHE_DIR" \
    --text_model_name "$TEXT_MODEL" \
    --dna_model_name "$DNA_MODEL" \
    --project_name kegg_genos12b_qwen4b \
    --accelerator auto \
    --strategy auto \
    --batch_size 1 \
    --dataset_type kegg \
    --max_length_dna 1024 \
    --max_length_text 8192 \
    --truncate_dna_per_side 1024 \
    --merge_val_test_set True \
    --dna_is_evo2 False \
    --kegg_data_dir_local data/kegg

echo "推理完成，结果 CSV 保存在: $OUTPUT_DIR"
