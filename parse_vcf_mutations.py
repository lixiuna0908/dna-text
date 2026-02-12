#!/usr/bin/env python3
"""
解析 VCF 文件，输出 hg19 格式的变异列表：chrom、start_pos、ref、alt。

用法:
  python3 parse_vcf_mutations.py variants.vcf -o mutations.csv
  或仅打印:
  python3 parse_vcf_mutations.py variants.vcf
"""

import argparse
import sys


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
    parser = argparse.ArgumentParser(description="解析 VCF，输出 chrom/start_pos/ref/alt")
    parser.add_argument("vcf", help="VCF 文件路径")
    parser.add_argument("-o", "--out", default="", help="输出 CSV 路径，不填则只打印")
    args = parser.parse_args()

    mutations = parse_vcf_to_mutations(args.vcf)
    print(f"共解析到 {len(mutations)} 个变异")

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write("chrom,start_pos,ref,alt\n")
            for m in mutations:
                f.write(f"{m['chrom']},{m['start_pos']},{m['ref']},{m['alt']}\n")
        print(f"已写入 {args.out}")

    # 打印示例（前 10 条）
    print("示例（chrom, start_pos, ref, alt）:")
    for m in mutations[:10]:
        print(f"  chrom={m['chrom']!r}, start_pos={m['start_pos']}, ref={m['ref']!r}, alt={m['alt']!r}")


if __name__ == "__main__":
    main()
