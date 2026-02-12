#!/usr/bin/env python3
"""
Mac 下分析 .fq.gz 的简单脚本：统计 reads 数、碱基数、长度分布、质量概览。
用法: python3 analyze_fastq.py <xxx.fq.gz>
"""

import gzip
import sys
from collections import Counter

def phred_to_q(char):
    """FASTQ 质量字符转 Phred 分数 (Sanger/Illumina 1.8+)."""
    return ord(char) - 33

def analyze_fastq(path: str, max_reads: int = 100000):
    """分析 gzip 压缩的 FASTQ，只读前 max_reads 条以控制内存."""
    total_reads = 0
    total_bases = 0
    lengths = []
    qual_sum = 0
    qual_count = 0

    with gzip.open(path, "rt") as f:
        while total_reads < max_reads:
            id_line = f.readline()
            if not id_line:
                break
            seq = f.readline().strip()
            plus = f.readline()
            qual = f.readline().strip()
            if not seq or not qual:
                break
            total_reads += 1
            L = len(seq)
            total_bases += L
            lengths.append(L)
            for c in qual:
                qual_sum += phred_to_q(c)
                qual_count += 1

    if not total_reads:
        print("未读到任何 reads，请检查文件路径与格式。")
        return

    lengths.sort()
    n = len(lengths)
    avg_len = total_bases / total_reads
    avg_q = qual_sum / qual_count if qual_count else 0
    min_len = min(lengths)
    max_len = max(lengths)
    median_len = lengths[n // 2] if n else 0

    print("=" * 50)
    print("FASTQ 分析结果 (前 {} 条 reads)".format(total_reads))
    print("=" * 50)
    print("总 reads 数 (本样本):  ", total_reads)
    print("总碱基数:             ", total_bases)
    print("平均长度:             ", round(avg_len, 1))
    print("长度范围:             ", min_len, "~", max_len)
    print("长度中位数:           ", median_len)
    print("平均 Phred 质量 (Q):  ", round(avg_q, 2))
    print("=" * 50)
    print("提示: 完整质控建议用 FastQC: brew install fastqc && fastqc", path)
    print("=" * 50)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python3 analyze_fastq.py <file.fq.gz>")
        sys.exit(1)
    analyze_fastq(sys.argv[1])
