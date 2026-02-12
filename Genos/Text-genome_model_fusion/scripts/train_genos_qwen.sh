#!/bin/bash
# 案例2：基因模型+文本模型疾病预测 - 使用 Genos + Qwen
# 参考: https://github.com/BGI-HangzhouAI/Genos#案例2基因模型文本模型疾病预测
#
# 数据: KEGG 数据集 (data/kegg/)，1449 条，37 种疾病
# 输入: question + reference_sequence + variant_sequence（各 1024bp）
# 输出: 推理过程 + 疾病分类预测
#
# 使用前请确保:
# 1. 已下载 Genos 模型 (Genos-1.2B 或 Genos-10B-v2) 到 models/ 或 model_weights/
# 2. 已下载 Qwen3 模型 (Qwen3-1.7B 或 Qwen3-4B)
# 3. 安装依赖: pip install -r requirements.txt

set -e
cd "$(dirname "$0")/.."
PROJECT_NAME=genos_qwen_disease_predict

# 模型路径（按需修改）
GENOS_MODEL="${GENOS_MODEL:-/Users/work/000code/genosOnline/models/Genos-10B-v2}"
QWEN_MODEL="${QWEN_MODEL:-Qwen/Qwen3-1.7B}"
CACHE_DIR="${CACHE_DIR:-/Users/work/000code/genosOnline/models}"

# 若 Genos 为相对路径，使用 cache_dir 拼接
if [[ "$GENOS_MODEL" != /* ]]; then
  GENOS_MODEL="${CACHE_DIR}/${GENOS_MODEL}"
fi

echo "Genos: $GENOS_MODEL"
echo "Qwen: $QWEN_MODEL"
echo "Cache: $CACHE_DIR"

export CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-0}
export MASTER_PORT=${MASTER_PORT:-30003}

python train_dna_qwen.py \
  --cache_dir "$CACHE_DIR" \
  --text_model_name "$QWEN_MODEL" \
  --dna_model_name "$GENOS_MODEL" \
  --project_name $PROJECT_NAME \
  --strategy deepspeed_stage_2 \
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
  --gradient_accumulation_steps 8

echo "训练完成。checkpoint 保存在 checkpoints/ 下"
