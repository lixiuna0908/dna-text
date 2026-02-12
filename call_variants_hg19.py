#!/usr/bin/env python3
"""
基于 hg19 从双端 FASTQ 检测变异，输出染色体、位置、参考碱基、突变碱基。

依赖（Mac）: brew install bwa samtools bcftools
hg19 参考: 需先下载并建 BWA 索引，见下方说明。

用法:
  # 1. 下载 hg19 并建索引（仅需一次）
  #    wget https://hgdownload.soe.ucsc.edu/goldenPath/hg19/bigZips/latest/hg19.fa.gz
  #    gunzip hg19.fa.gz
  #    bwa index hg19.fa

  # 2. 运行变异检测
  python3 call_variants_hg19.py \\
    --ref /path/to/hg19.fa \\
    --fq1 chen/E250161160_L01_WH_WGS2601000421-1-8235_1.fq.gz \\
    --fq2 chen/E250161160_L01_WH_WGS2601000421-1-8235_2.fq.gz \\
    --out mutations.csv \\
    --threads 4
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path


def run(cmd: list, check: bool = True, **kwargs) -> subprocess.CompletedProcess:
    """执行命令，check=True 时失败则抛异常."""
    print("  run:", " ".join(cmd))
    return subprocess.run(cmd, check=check, **kwargs)


def normalize_chrom(chrom: str) -> str:
    """保证染色体名为 chr 前缀，如 6 -> chr6."""
    c = str(chrom).strip()
    if c and not c.lower().startswith("chr"):
        return "chr" + c
    return c


def parse_vcf_to_mutations(vcf_path: str) -> list[dict]:
    """
    解析 VCF，返回 [{chrom, start_pos, ref, alt}, ...]。
    多等位会拆成多行（每个 ALT 一行）。
    """
    mutations = []
    with open(vcf_path) as f:
        for line in f:
            if line.startswith("#"):
                continue
            parts = line.strip().split("\t")
            if len(parts) < 5:
                continue
            chrom = normalize_chrom(parts[0])
            pos = int(parts[1])
            ref = parts[3].strip()
            alt_str = parts[4].strip()
            if alt_str in (".", ""):
                continue
            for alt in alt_str.split(","):
                alt = alt.strip()
                if not alt:
                    continue
                mutations.append({
                    "chrom": chrom,
                    "start_pos": pos,
                    "ref": ref,
                    "alt": alt,
                })
    return mutations


def main():
    parser = argparse.ArgumentParser(
        description="从双端 FASTQ 基于 hg19 检测变异，输出 chrom/start_pos/ref/alt。"
    )
    parser.add_argument("--ref", required=True, help="hg19 参考基因组 FASTA 路径（已 bwa index）")
    parser.add_argument("--fq1", required=True, help="Read 1 FASTQ(.gz)")
    parser.add_argument("--fq2", required=True, help="Read 2 FASTQ(.gz)")
    parser.add_argument("--out", default="mutations.csv", help="输出文件（CSV）")
    parser.add_argument("--workdir", default=".", help="中间文件与 VCF 输出目录")
    parser.add_argument("--threads", type=int, default=4, help="并行线程数")
    args = parser.parse_args()

    ref = os.path.abspath(args.ref)
    fq1 = os.path.abspath(args.fq1)
    fq2 = os.path.abspath(args.fq2)
    workdir = os.path.abspath(args.workdir)
    out_path = os.path.abspath(args.out)
    threads = args.threads

    for p, name in [(ref, "ref"), (fq1, "fq1"), (fq2, "fq2")]:
        if not os.path.isfile(p):
            print(f"错误: 文件不存在 ({name}): {p}", file=sys.stderr)
            sys.exit(1)

    os.makedirs(workdir, exist_ok=True)
    bam = os.path.join(workdir, "aligned.bam")
    vcf = os.path.join(workdir, "variants.vcf")

    # 1. BWA mem 比对
    print("1. BWA mem 比对...")
    with open(os.path.join(workdir, "aligned.sam"), "w") as sam_f:
        run(
            ["bwa", "mem", "-t", str(threads), ref, fq1, fq2],
            stdout=sam_f,
        )
    run(["samtools", "sort", "-@", str(threads), "-o", bam, os.path.join(workdir, "aligned.sam")])
    os.remove(os.path.join(workdir, "aligned.sam"))

    # 2. 建 BAM 索引
    print("2. samtools index...")
    run(["samtools", "index", bam])

    # 3. bcftools 变异检测：mpileup -> 临时 BCF -> call -> VCF（用文件代替管道，避免管道导致 call 报错）
    print("3. bcftools mpileup + call...")
    mpileup_bcf = os.path.join(workdir, "mpileup.bcf")
    run(
        [
            "bcftools", "mpileup",
            "-f", ref,
            "-Ou",
            "--threads", str(threads),
            "-o", mpileup_bcf,
            bam,
        ]
    )
    run(
        [
            "bcftools", "call",
            "-mv",
            "-Ov",
            "-o", vcf,
            mpileup_bcf,
        ]
    )
    try:
        os.remove(mpileup_bcf)
    except OSError:
        pass

    # 4. 解析 VCF 并写 CSV
    print("4. 解析 VCF 并写入", out_path)
    mutations = parse_vcf_to_mutations(vcf)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("chrom,start_pos,ref,alt\n")
        for m in mutations:
            f.write(f"{m['chrom']},{m['start_pos']},{m['ref']},{m['alt']}\n")

    print(f"完成。共 {len(mutations)} 个变异，已写入 {out_path}")
    print("示例（前 5 条）:")
    for m in mutations[:5]:
        print(f"  chrom={m['chrom']!r}, start_pos={m['start_pos']}, ref={m['ref']!r}, alt={m['alt']!r}")


if __name__ == "__main__":
    main()
