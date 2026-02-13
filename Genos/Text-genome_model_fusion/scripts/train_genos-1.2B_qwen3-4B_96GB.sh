#!/bin/bash
# 案例2：基因模型+文本模型疾病预测 - 96GB/128GB 内存配置
# 适用：Mac Studio M1/M2 Ultra、Mac Pro 等机型
# 降低 max_length_text 以控制注意力内存（O(seq^2)），batch_size=1 避免 OOM

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$PROJECT_DIR"

CACHE_DIR="${CACHE_DIR:-$PROJECT_DIR/model_weights}"
DNA_MODEL="${DNA_MODEL:-BGI-HangzhouAI/Genos-1.2B}"
TEXT_MODEL="${TEXT_MODEL:-Qwen/Qwen3-4B}"
PROJECT_NAME="${PROJECT_NAME:-kegg_genos12b_qwen4b}"

# 显存不足时可尝试：export PYTORCH_MPS_HIGH_WATERMARK_RATIO=0.0（有系统崩溃风险）
echo "========== Genos-1.2B + Qwen3-4B KEGG (大内存配置) =========="
echo "  batch_size=1, max_length_text=1024(降显存), gradient_checkpointing"
echo "================================================"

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
    --gradient_accumulation_steps 8 \
    --num_workers 8 \
    --model_type dna-llm \
    --dataset_type kegg \
    --max_length_dna 1024 \
    --max_length_text 1024 \
    --gradient_checkpointing True \
    --truncate_dna_per_side 1024 \
    --merge_val_test_set True \
    --dna_is_evo2 False \
    --return_answer_in_batch True \
    --kegg_data_dir_local data/kegg

echo "训练完成，checkpoint 保存在: checkpoints/${PROJECT_NAME}-kegg-*/"
