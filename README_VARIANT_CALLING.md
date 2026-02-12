# 基于 hg19 从 FASTQ 获取变异位点（chrom / start_pos / ref / alt）

从双端 FASTQ（如 `*_1.fq.gz`、`*_2.fq.gz`）比对到 **hg19** 并做变异检测，得到每个位点的：染色体、起始位置、参考碱基、突变碱基。

示例输出格式：`chrom="chr6"`, `start_pos=51484075`, `ref="T"`, `alt="G"`。

---

## 1. 环境准备（Mac）

```bash
brew install bwa samtools bcftools
```

---

## 2. 下载 hg19 参考基因组并建 BWA 索引（仅需一次）

**推荐：用脚本自动选较快源（优先 Ensembl，国内往往更快）**

```bash
cd /Users/work/000code/genosOnline
chmod +x download_hg19.sh
./download_hg19.sh
# 然后建 BWA 索引（约 10–30 分钟）
bwa index hg19.fa
```

**手动下载时可换用以下地址（比 UCSC SOE 往往更快）：**

- **Ensembl GRCh37（单文件约 830M，推荐）**
  ```bash
  curl -L -o hg19.fa.gz "https://ftp.ensembl.org/pub/grch37/current/fasta/homo_sapiens/dna/Homo_sapiens.GRCh37.dna.primary_assembly.fa.gz"
  gunzip hg19.fa.gz
  ```
  GRCh37 与 hg19 等价，染色体名为 1,2,…,X,MT；变异检测脚本输出会统一为 chr1, chr2 等。

- **UCSC 备用（可换 CSE 服务器试）**
  ```bash
  curl -L -o hg19.fa.gz "https://hgdownload.cse.ucsc.edu/goldenPath/hg19/bigZips/latest/hg19.fa.gz"
  gunzip hg19.fa.gz
  ```

若已有 hg19/GRCh37 的 FASTA（如 `hg19.fa`），只需在对应路径执行：`bwa index hg19.fa`。

---

## 3. 运行变异检测

```bash
cd /Users/work/000code/genosOnline

python3 call_variants_hg19.py \
  --ref hg19.fa \
  --fq1 chen/E250161160_L01_WH_WGS2601000421-1-8235_1.fq.gz \
  --fq2 chen/E250161160_L01_WH_WGS2601000421-1-8235_2.fq.gz \
  --workdir chen/work \
  --out chen/mutations.csv \
  --threads 12
```

- `--ref`：hg19 的 FASTA 路径（已执行过 `bwa index`）。
- `--fq1` / `--fq2`：双端 FASTQ（可 .gz）。
- `--workdir`：中间文件（BAM、VCF）目录。
- `--out`：最终变异列表 CSV 路径。
- `--threads`：并行线程数。

运行结束后，`chen/mutations.csv` 中每行为一个变异，列分别为：`chrom`,`start_pos`,`ref`,`alt`，例如：

```text
chrom,start_pos,ref,alt
chr6,51484075,T,G
chr1,12345,A,C
...
```

染色体名会统一为带 `chr` 前缀（如 `chr6`），便于与 Genos 等 hg19 接口一致。

---

## 4. 若已有 VCF，只解析出 chrom/start_pos/ref/alt

```bash
python3 parse_vcf_mutations.py chen/work/variants.vcf -o chen/mutations.csv
```

不写 `-o` 则只打印解析结果，不写文件。

---

## 5. 在 Python 中按行使用（例如对接 predict）


```bash
python3.12 predict.py
```

```python
import csv
with open("chen/mutations.csv") as f:
    reader = csv.DictReader(f)
    for row in reader:
        chrom = row["chrom"]           # 如 "chr6"
        start_pos = int(row["start_pos"])
        ref = row["ref"]
        alt = row["alt"]
        # 例如调用 client.variant_predict("hg19", chrom, start_pos, ref, alt)
```

这样即可得到“在哪些染色体、什么位置、参考碱基与突变碱基”的列表，并与 hg19 参考版本一致。
