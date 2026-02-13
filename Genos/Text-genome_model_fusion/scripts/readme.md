# 1. 进入项目目录
cd /Users/work/000code/genosOnline/Genos

# 2. 创建虚拟环境
python3 -m venv venv_dna_text

# 3. 激活虚拟环境
source venv_dna_text/bin/activate   # macOS/Linux

# 4. 安装依赖（Mac M 芯片）
# 若遇 pkg_resources 错误，先执行: pip install setuptools wheel
# 若 Python 3.13 报错多，建议用 Python 3.11 重建: python3.11 -m venv venv_dna_text
pip install setuptools wheel
pip install -r requirements-mac.txt

# 5. 进入 Text-genome_model_fusion 目录
cd Text-genome_model_fusion

# 指定 Genos 和 Qwen3 所在目录
export CACHE_DIR=/Users/work/000code/genosOnline/models
export DNA_MODEL=Genos-1.2B
export TEXT_MODEL=/Users/work/000code/genosOnline/models/Qwen3-4B

# 6. 训练
# 内存配置：16GB 勉强 | 24GB+ 默认 | 96GB/128GB 用 _96GB（max_length_text=4096 防 OOM）
# bash scripts/train_genos-1.2B_qwen3-4B.sh
# 大内存机（若 8192 序列 OOM，用此脚本 max_length_text=4096）：
bash scripts/train_genos-1.2B_qwen3-4B_96GB.sh

# 7. 推理（训练完成后）
bash scripts/infer_genos-1.2B_qwen3-4B.sh

# --------------------------------------------
cd /Users/work/000code/genosOnline/Genos
source venv_dna_text/bin/activate
cd Text-genome_model_fusion
# 然后执行训练或推理
