# Genos/Notebooks/zh/03.ClinVar_variant_predict_zh.ipynb
# 使用本地 Genos 服务：请求 http://localhost:8000/variant_predict
# 注意：当前本地 /variant_predict 为占位实现，未使用 10B-v2 等模型做真实致病性预测；
# 10B-v2 仅被 /extract、/predict 使用。若需真实预测，需在 genos_server 中实现或改用云端 API。

import csv
import os
import sys
import time
import requests

# 本地 Genos 服务地址（无 token）
BASE_URL = "http://localhost:8000"
VARIANT_PREDICT_PATH = "/variant_predict"

OUTPUT_CSV = "chen/predictions.csv"
MUTATIONS_CSV = "chen/mutations.csv"
MAX_RETRIES = 4
RETRY_DELAYS = (2, 5, 10, 30)
REQUEST_DELAY = 0.2

# 断点续跑：已写入的行数
n_skip = 0
if os.path.exists(OUTPUT_CSV):
    with open(OUTPUT_CSV, encoding="utf-8") as f:
        n_skip = max(0, sum(1 for _ in f) - 1)
    if n_skip > 0:
        print(f"续跑：跳过前 {n_skip} 行，从第 {n_skip + 1} 行继续")

print("统计总行数...", end=" ", flush=True)
with open(MUTATIONS_CSV) as f:
    total_rows = sum(1 for _ in csv.DictReader(f))
print(f"共 {total_rows} 行")

def call_variant_predict(assembly, chrom, pos, ref, alt):
    """请求本地 Genos 变异预测接口，与云端 API 兼容的请求/响应格式。"""
    url = BASE_URL.rstrip("/") + VARIANT_PREDICT_PATH
    payload = {
        "assembly": assembly,
        "chrom": chrom,
        "pos": pos,
        "ref": ref.upper(),
        "alt": alt.upper(),
    }
    r = requests.post(url, json=payload, timeout=60)
    r.raise_for_status()
    return r.json()

mode = "a" if n_skip > 0 else "w"
with open(MUTATIONS_CSV) as f_in, open(OUTPUT_CSV, mode, newline="", encoding="utf-8") as f_out:
    reader = csv.DictReader(f_in)
    writer = csv.writer(f_out)
    if n_skip == 0:
        writer.writerow(["chrom", "start_pos", "ref", "alt", "variant", "prediction", "score_Pathogenic", "score_Benign"])
    for i, row in enumerate(reader):
        if i < n_skip:
            continue
        current = i + 1
        pct = 100.0 * current / total_rows
        chrom = row["chrom"]
        start_pos = int(row["start_pos"])
        ref = row["ref"]
        alt = row["alt"]
        raw = None
        for attempt in range(MAX_RETRIES):
            try:
                time.sleep(REQUEST_DELAY)
                raw = call_variant_predict("hg19", chrom, start_pos, ref, alt)
                break
            except Exception as e:
                err_msg = str(e).lower()
                if "insufficient balance" in err_msg or "402" in err_msg:
                    print(f"\n余额不足 (402 Insufficient balance)，已停止。当前进度已保存，充值后重新运行即可续跑。")
                    sys.exit(1)
                if attempt < MAX_RETRIES - 1:
                    delay = RETRY_DELAYS[attempt]
                    print(f"  请求失败，{delay}s 后重试 ({attempt + 1}/{MAX_RETRIES}): {e}")
                    time.sleep(delay)
                else:
                    print(f"  放弃并写入空结果: {e}")
                    raw = None
        result = {}
        if raw and isinstance(raw, dict):
            result = raw.get("result") or raw or {}
        if result is None:
            result = {}
        variant = result.get("variant", "")
        prediction = result.get("prediction", "")
        score_p = result.get("score_Pathogenic", 0)
        score_b = result.get("score_Benign", 0)
        sp = f"{score_p:.4f}" if isinstance(score_p, (int, float)) else str(score_p)
        sb = f"{score_b:.4f}" if isinstance(score_b, (int, float)) else str(score_b)
        writer.writerow([chrom, start_pos, ref, alt, variant, prediction, sp, sb])
        f_out.flush()
        v = variant or f"{chrom}-{start_pos}-{ref}-{alt}"
        print(f"进度: {current}/{total_rows} ({pct:.2f}%) | {v} | {prediction} | P:{sp} B:{sb}")

print(f"结果已写入 {OUTPUT_CSV}")
