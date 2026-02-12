#!/usr/bin/env python3
"""
从已排序并建好索引的 BAM 继续做变异检测（跳过 BWA、samtools sort/index）。
适用于：BAM 已存在，只需执行 bcftools mpileup + call，并输出 mutations.csv。

用法:
  python3 call_variants_from_bam.py \\
    --ref hg19.fa \\
    --workdir chen/work \\
    --out chen/mutations.csv \\
    --threads 12
"""

import argparse
import os
import subprocess
import sys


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
        description="从已有 BAM 做变异检测（bcftools mpileup + call），输出 chrom/start_pos/ref/alt。"
    )
    parser.add_argument("--ref", required=True, help="参考基因组 FASTA 路径（与比对所用一致）")
    parser.add_argument("--workdir", required=True, help="工作目录，内含 aligned.bam 和 aligned.bam.bai")
    parser.add_argument("--out", default="mutations.csv", help="输出 CSV 路径")
    parser.add_argument("--threads", type=int, default=4, help="并行线程数")
    args = parser.parse_args()

    ref = os.path.abspath(args.ref)
    workdir = os.path.abspath(args.workdir)
    out_path = os.path.abspath(args.out)
    threads = args.threads

    bam = os.path.join(workdir, "aligned.bam")
    vcf = os.path.join(workdir, "variants.vcf")

    if not os.path.isfile(ref):
        print(f"错误: 参考基因组不存在: {ref}", file=sys.stderr)
        sys.exit(1)
    if not os.path.isfile(bam):
        print(f"错误: BAM 不存在: {bam}", file=sys.stderr)
        sys.exit(1)
    bai = bam + ".bai"
    if not os.path.isfile(bai):
        print(f"错误: BAM 索引不存在: {bai}", file=sys.stderr)
        sys.exit(1)

    # 1. bcftools mpileup
    print("1. bcftools mpileup...")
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

    # 2. bcftools call
    print("2. bcftools call...")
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

    # 3. 解析 VCF 并写 CSV
    print("3. 解析 VCF 并写入", out_path)
    mutations = parse_vcf_to_mutations(vcf)
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("chrom,start_pos,ref,alt\n")
        for m in mutations:
            f.write(f"{m['chrom']},{m['start_pos']},{m['ref']},{m['alt']}\n")

    print(f"完成。共 {len(mutations)} 个变异，已写入 {out_path}")
    if mutations:
        print("示例（前 5 条）:")
        for m in mutations[:5]:
            print(f"  chrom={m['chrom']!r}, start_pos={m['start_pos']}, ref={m['ref']!r}, alt={m['alt']!r}")


if __name__ == "__main__":
    main()
