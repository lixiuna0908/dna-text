# 案例2：基因模型+文本模型疾病预测

根据 [Genos 官方 README](https://github.com/BGI-HangzhouAI/Genos#案例2基因模型文本模型疾病预测) 中的「案例2：基因模型+文本模型疾病预测」实现。

## 1. 功能概述

- **任务**：基于参考 DNA 序列与变异序列，结合通路网络问题描述，预测基因变异可能导致的疾病。
- **数据**：来自 Bioreason 论文的 KEGG 任务，1449 条、37 种疾病，训练:验证:测试 = 8:1:1。
- **架构**：DNA 模型（Genos）+ 文本模型（Qwen）+ DNA→文本投影层，冻结 DNA 模型，LoRA 微调文本模型。

## 2. 数据格式

KEGG 数据（`Genos/Text-genome_model_fusion/data/kegg/`）示例：

```json
{
  "question": "染色体信息和通路网络定义的问题描述",
  "answer": "疾病名称（如 cushing syndrome, parkinson's disease）",
  "reasoning": "详细推理步骤",
  "reference_sequence": "参考 DNA 序列（大写，去空格）",
  "variant_sequence": "变异 DNA 序列（大写，去空格）"
}
```

序列以变异为中心，各取 1024bp 上下文（`truncate_dna_per_side=1024`）。

## 3. 使用方式

### 3.1 环境准备

```bash
cd /Users/work/000code/genosOnline/Genos/Text-genome_model_fusion
pip install -r requirements.txt
```

依赖包括：PyTorch、transformers、accelerate、datasets、peft、pytorch-lightning、deepspeed 等。

### 3.2 模型下载

- **Genos**：Genos-1.2B 或 Genos-10B-v2，放到 `models/` 或 `genosOnline/models/`
- **Qwen**：Qwen3-1.7B 或 Qwen3-4B，可从 HuggingFace 自动下载

### 3.3 训练（Genos + Qwen）

```bash
cd Genos/Text-genome_model_fusion

# 使用脚本（需 GPU）
export GENOS_MODEL=/path/to/Genos-10B-v2
export QWEN_MODEL=Qwen/Qwen3-1.7B
bash scripts/train_genos_qwen.sh
```

或直接调用：

```bash
python train_dna_qwen.py \
  --cache_dir /Users/work/000code/genosOnline/models \
  --text_model_name Qwen/Qwen3-1.7B \
  --dna_model_name Genos-10B-v2 \
  --project_name genos_qwen_disease \
  --strategy deepspeed_stage_2 \
  --max_epochs 5 \
  --num_gpus 1 \
  --batch_size 1 \
  --dataset_type kegg \
  --max_length_dna 1024 \
  --max_length_text 8192 \
  --truncate_dna_per_side 1024 \
  --dna_is_evo2 False \
  --return_answer_in_batch True \
  --gradient_accumulation_steps 8
```

### 3.4 推理与部署

训练完成后，可用 FastAPI 部署（参考 `simple_app.py`）：

```bash
# 修改 simple_app.py 中的 ckpt_path、dna_model_name 等
python simple_app.py
# 或 start_simple.sh
```

请求示例：

```bash
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{
    "reference_sequence": "ATCGATCG...",
    "variant_sequence": "ATCGATCG...",
    "question": "该变异可能导致什么疾病？"
  }'
```

## 4. Genos 支持说明

本实现已在 `dna_llm.py` 和 `dna_only.py` 中增加 `--dna_model_name` 含 `genos` 时的 Genos 分支，支持：

- 本地路径：`/path/to/Genos-10B-v2` 或 `models/Genos-10B-v2`
- HuggingFace ID：`BGI-HangzhouAI/Genos-1.2B`

`dna_model_name` 含 `genos` 时，会自动从 `AutoModelForCausalLM` 加载模型并匹配 tokenizer。

## 5. 参考

- [Genos 官方仓库](https://github.com/BGI-HangzhouAI/Genos)
- [Genos 案例2](https://github.com/BGI-HangzhouAI/Genos#案例2基因模型文本模型疾病预测)
- [BioReason 论文](https://arxiv.org/abs/2505.23579)
