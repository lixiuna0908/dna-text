#!/bin/bash
# 案例2：基因模型+文本模型疾病预测 - 训练脚本
# Genos-1.2B + Qwen3-4B，适配 Apple M 系列芯片 (MPS)
# 参考: https://github.com/BGI-HangzhouAI/Genos#案例2基因模型文本模型疾病预测

set -e

# 项目根目录（脚本所在目录的上一级）
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$PROJECT_DIR"

# 模型路径配置（可按需修改）
# Genos-1.2B: 本地路径或 HuggingFace ID (BGI-HangzhouAI/Genos-1.2B)
CACHE_DIR="${CACHE_DIR:-$PROJECT_DIR/model_weights}"
DNA_MODEL="${DNA_MODEL:-BGI-HangzhouAI/Genos-1.2B}"
# Qwen3-4B: HuggingFace 自动下载
TEXT_MODEL="${TEXT_MODEL:-Qwen/Qwen3-4B}"

PROJECT_NAME="${PROJECT_NAME:-kegg_genos12b_qwen4b}"

echo "========== Genos-1.2B + Qwen3-4B KEGG 疾病预测 (Apple M 系列) =========="
echo "  项目目录: $PROJECT_DIR"
echo "  模型缓存: $CACHE_DIR"
echo "  DNA 模型: $DNA_MODEL"
echo "  文本模型: $TEXT_MODEL"
echo "================================================"

# Apple M 系列使用 MPS；无 CUDA 时自动走 MPS 或 CPU
export PYTORCH_ENABLE_MPS_FALLBACK=1

python train_dna_qwen.py \
    --cache_dir "$CACHE_DIR" \
    --text_model_name "$TEXT_MODEL" \
    --dna_model_name "$DNA_MODEL" \
    --project_name "$PROJECT_NAME" \
    --accelerator auto \
    --strategy auto \
    --max_epochs 5 \
    --num_gpus 1 \
    --batch_size 1 \
    --model_type dna-llm \
    --dataset_type kegg \
    --max_length_dna 1024 \
    --max_length_text 8192 \
    --truncate_dna_per_side 1024 \
    --merge_val_test_set True \
    --dna_is_evo2 False \
    --return_answer_in_batch True \
    --gradient_accumulation_steps 8 \
    --kegg_data_dir_local data/kegg

echo "训练完成，checkpoint 保存在: checkpoints/${PROJECT_NAME}-kegg-*/"
