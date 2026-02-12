#!/bin/bash
# hg19/GRCh37 参考基因组下载脚本（优先使用较快源）
# 用法: ./download_hg19.sh [输出目录，默认当前目录]
# 下载完成后需执行: bwa index hg19.fa

set -e
OUTDIR="${1:-.}"
cd "$OUTDIR"

echo "=== hg19 参考基因组下载 ==="
echo "输出目录: $(pwd)"
echo ""

# 方案 A：Ensembl GRCh37 单文件（约 830M，国内/亚洲往往比 UCSC 快）
URL_ENSEMBL="https://ftp.ensembl.org/pub/grch37/current/fasta/homo_sapiens/dna/Homo_sapiens.GRCh37.dna.primary_assembly.fa.gz"

# 方案 B：UCSC hg19 备用（可换 cse 或 soe 试试）
URL_UCSC_SOE="https://hgdownload.soe.ucsc.edu/goldenPath/hg19/bigZips/latest/hg19.fa.gz"
URL_UCSC_CSE="https://hgdownload.cse.ucsc.edu/goldenPath/hg19/bigZips/latest/hg19.fa.gz"

download_with_curl() {
  local url="$1"
  local out="$2"
  echo "尝试: $url"
  if curl -L -f --connect-timeout 10 -o "$out" "$url"; then
    return 0
  fi
  return 1
}

# 优先 Ensembl
if download_with_curl "$URL_ENSEMBL" "hg19.fa.gz"; then
  echo "下载完成（Ensembl），解压中..."
  gunzip -f hg19.fa.gz
  # Ensembl 染色体名为 1,2,...,X,MT，BWA 兼容；变异检测脚本输出会统一为 chr*
  if head -1 hg19.fa | grep -q ">1 "; then
    echo "说明: 参考为 GRCh37，染色体名为 1,2,...,X,MT；变异结果中会统一为 chr1,chr2,..."
  fi
else
  echo "Ensembl 下载失败，尝试 UCSC..."
  if download_with_curl "$URL_UCSC_CSE" "hg19.fa.gz"; then
    echo "下载完成（UCSC CSE），解压中..."
    gunzip -f hg19.fa.gz
  elif download_with_curl "$URL_UCSC_SOE" "hg19.fa.gz"; then
    echo "下载完成（UCSC SOE），解压中..."
    gunzip -f hg19.fa.gz
  else
    echo "所有源均失败。可手动下载："
    echo "  Ensembl: $URL_ENSEMBL"
    echo "  UCSC:    $URL_UCSC_CSE"
    exit 1
  fi
fi

echo ""
echo "解压完成。请执行 BWA 索引（约 10–30 分钟）："
echo "  bwa index hg19.fa"
echo ""
