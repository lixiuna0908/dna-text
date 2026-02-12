# Genos 在 MacBook M 系列芯片上的本地部署

根据 [Genos 官方仓库](https://github.com/BGI-HangzhouAI/Genos) 的「模型下载」与「部署与使用」整理，在 **Apple Silicon (M1/M2/M3/M4)** 上本地跑 Genos 的步骤如下。官方未提供 M 系列专用镜像，需在 Mac 上用 **CPU**（或自行尝试 MPS）运行。

---

## 1. 模型下载（Hugging Face）

官方模型在 Hugging Face，**M 系列建议只部署 1.2B**（10B 显存/内存需求大，不适合本机）。

| 模型                   | 总参数 | Hugging Face 链接                                  |
| ---------------------- | ------ | -------------------------------------------------- |
| **Genos-1.2B**（推荐） | 1.2B   | https://huggingface.co/BGI-HangzhouAI/Genos-1.2B   |
| Genos-10B              | 10B    | https://huggingface.co/BGI-HangzhouAI/Genos-10B    |
| Genos-10B-v2           | 10B    | https://huggingface.co/BGI-HangzhouAI/Genos-10B-v2 |




- **单线程 + 镜像**（减少并发有时能避免 SSL 断连）：
  ```bash
  export HF_ENDPOINT=https://hf-mirror.com
  HF_HUB_DOWNLOAD_CONCURRENCY=1 huggingface-cli download BGI-HangzhouAI/Genos-10B-v2 --local-dir ./models/Genos-10B-v2 --resume-download
  ```


 **升级/重装证书与请求库**（排除本机 SSL 环境问题）：
  ```bash
  pip install --upgrade certifi urllib3 requests
  ```

  
## 2. 环境准备（M 系列 Mac）

- **Python**：建议 3.10 或 3.11。
- **PyTorch**：安装 **Mac 版**（支持 CPU，可选 MPS 加速）。

```bash
# 创建虚拟环境（可选）
cd /Users/work/000code/genosOnline
python3 -m venv venv_genos
source venv_genos/bin/activate

# 安装 PyTorch（Mac 官方推荐命令，见 https://pytorch.org）
pip install torch torchvision torchaudio

# 安装 Genos 依赖
pip install transformers accelerate
```

- 若需跑官方 **Adaptation 里的服务**（embedding / 碱基预测），需要克隆 Genos 仓库。**注意：官方根目录的 `requirements.txt` 面向 Linux/CUDA（含 `torch>=2.7.1` 和大量 `nvidia-*`），在 Mac 上不能直接 `pip install -r requirements.txt`**，请改用下面两种方式之一。

**方式一：用本仓库提供的 Mac 专用依赖（推荐）**

```bash
# 进入 Genos 仓库根目录（请按你实际克隆位置改路径）
cd /Users/work/000code/genosOnline/Genos

# 使用 Mac 专用依赖文件（不含 CUDA、不含 torch 2.7 严格版本）
pip install -r requirements-mac.txt
```

**方式二：只装 Adaptation 必需包（不装根目录 requirements.txt）**

```bash
cd /Users/work/000code/genosOnline/Genos

# 先装 Mac 可用的 PyTorch（当前常见为 2.2.x）
pip install torch torchvision torchaudio

# 再装模型与推理相关
pip install "transformers>=4.52.4" "accelerate>=1.7.0" safetensors tokenizers tqdm requests huggingface-hub
```

## 3. 使用方式概览


- **方式 B：本地跑 Adaptation 服务**  
  在 Genos 仓库的 `Adaptation` 目录下启动服务。模型路径通过 `--model_path_prefix` 指定（下载好的 Genos-1.2B / Genos-10B-v2 所在目录）。

  - **使用 Genos-10B-v2 + MPS 加速**：指定 `--models 10B-v2`，不传 `--force_cpu` 即用 MPS（若可用）：

  ```bash
  cd /path/to/Genos/Adaptation
  python genos_server.py --models 10B-v2 --model_path_prefix /Users/work/000code/genosOnline/models/
  ```

  - **仅用 1.2B**：`--models 1.2B`；**强制使用 CPU**：显式加 `--force_cpu`：

  ```bash
  cd /path/to/Genos/Adaptation
  python genos_server.py --models 10B-v2 --force_cpu --model_path_prefix /Users/work/000code/genosOnline/models/
  ```

  说明：`--model_path_prefix` 指向模型所在目录的**上一级**（如 `models/`），服务会加载 `{prefix}/Genos-10B-v2/`。服务默认端口 8000，提供 `/extract`、`/predict`、`/variant_predict` 等接口。

  - **让 `/variant_predict` 使用 10B-v2 做真实推理**：需提供参考基因组 FASTA（如 hg19），并安装 `pyfaidx`。此时接口会对 ref/alt 上下文做 embedding，用余弦相似度启发式得到致病性分数：
  ```bash
  pip install pyfaidx
  python genos_server.py --models 10B-v2 --model_path_prefix /Users/work/000code/genosOnline/models/ --ref_fasta /Users/work/000code/genosOnline/hg19.fa
  ```
  也可用环境变量：`export REF_FASTA=/Users/work/000code/genosOnline/hg19.fa`。若不提供 `--ref_fasta`，`/variant_predict` 仍返回占位结果（Benign，0.5/0.5）。


======================================================================
======================================================================


## 4. 使用 MPS 加速的方法（Metal Performance Shaders）

在 M 系列 Mac 上启用 **MPS** 可把部分计算放到 GPU，通常比纯 CPU 快。需要修改 Genos 仓库里的 `Adaptation/genos_server.py`（或你本地拷贝），按下面几处改即可。

### 4.1 环境与版本

- **PyTorch**：必须安装 **Mac 版**，且版本支持 MPS（一般 2.0+ 即可）。  
  ```bash
  pip install torch torchvision torchaudio
  ```
- 在 Python 里确认 MPS 可用：  
  ```python
  import torch
  print(torch.backends.mps.is_available(), torch.backends.mps.is_built())
  # 期望 (True, True)
  ```

### 4.2 修改一：设备选择（`get_device_and_dtype`）

在 **NPU 判断之后、CUDA 判断之前** 增加 MPS 分支，使优先级为：**NPU → MPS → CUDA → CPU**。

找到类似下面的逻辑：

```python
# 如果强制使用CPU
if force_cpu:
    device = "cpu"
    ...
    return device, torch_dtype

# 优先检查NPU
try:
    if torch.npu.is_available():
        ...
except ...

# 如果NPU不可用，尝试使用GPU
if torch.cuda.is_available():
    device = "cuda:0"
    ...
else:
    device = "cpu"
    ...
```

在 **“如果NPU不可用，尝试使用GPU”** 的 `if torch.cuda.is_available():` 之前插入：

```python
# M 系列 Mac：优先使用 MPS（Metal）
if torch.backends.mps.is_available() and torch.backends.mps.is_built():
    device = "mps"
    torch_dtype = torch.float16
    logger.info("使用 Apple MPS (Metal) 进行推理")
    return device, torch_dtype

# 如果NPU不可用，尝试使用GPU
if torch.cuda.is_available():
    ...
```

这样在 Mac 且 MPS 可用时会用 `mps`，否则再走 CUDA/CPU。

### 4.3 修改二：禁用 MPS 下的 Flash Attention

在 **load_model** 里，当前类似：

```python
if self.model_type == "flash" and (self.device.type == "cuda" or self.device.type == "npu"):
    ...
    kwargs.update(dict(attn_implementation="flash_attention_2"))
```

改为（增加对 `mps` 的排除，即 MPS 不启用 flash）：

```python
if self.model_type == "flash" and (self.device.type == "cuda" or self.device.type == "npu"):
    # MPS 不支持 Flash Attention，不加入 attn_implementation
    if self.device.type != "mps":
        ...
        kwargs.update(dict(attn_implementation="flash_attention_2"))
```

或更直接：条件里排除 `mps`：

```python
if self.model_type == "flash" and self.device.type in ("cuda", "npu"):
    ...
```

保证 **device 为 `mps` 时绝不使用 `flash_attention_2`**，用默认 attention 即可。

### 4.4 修改三：模型与张量放到 MPS、同步

- **单设备时把模型移到 MPS**  
  在 `load_model` 里，和 `cuda`/`npu` 并列增加对 `mps` 的处理，例如：

  ```python
  elif self.device.type == "mps":
      self.model = self.model.to(self.device)
      logger.info(f"模型已加载到 MPS")
  ```

- **前向时把 inputs 放到 MPS**  
  在 `extract_embedding` / `predict_next_bases` 里，对 `inputs` 做 `.to(self.device)` 时，若 `self.device.type == "mps"`，同样：

  ```python
  elif self.device.type == "mps":
      inputs = {k: v.to(self.device) for k, v in inputs.items()}
  ```

  保持与 cuda/npu 同一套写法即可（因为都是 `self.device`）。

- **同步：用 `torch.mps.synchronize()`**  
  凡是有 `torch.cuda.synchronize()` 或 `torch.npu.synchronize()` 的地方，为 MPS 增加：

  ```python
  elif self.device.type == "mps":
      torch.mps.synchronize()
  ```

  方便计时和保证 MPS 上的计算完成后再读结果。

### 4.5 可选：命令行强制指定 MPS

若希望**仅在本机用 MPS、不自动选 CUDA**，可在 `genos_server.py` 的 argparse 里增加 `--device mps`（或 `--use_mps`），在 `get_device_and_dtype` 中若传入该参数则直接设 `device = "mps"`、`torch_dtype = torch.float16`，不再走 CUDA 分支。

### 4.6 注意事项

- **Flash Attention**：MPS 不支持，必须用默认 attention（上面 4.3 已保证）。
- **dtype**：MPS 上建议用 **float16**，bfloat16 支持因版本而异，若报错可改为 `torch.float16`。
- **部分算子**：个别 op 可能在 MPS 上未实现会 fallback 到 CPU，属正常；若整段报错，可暂时 `--force_cpu` 对比。
- **同步**：调试或测速时建议保留 `torch.mps.synchronize()`，避免异步导致时间统计不准或结果未就绪。

按上述改完后，在 M 系列 Mac 上直接运行（不传 `--force_cpu`）即会优先使用 MPS 加速。

