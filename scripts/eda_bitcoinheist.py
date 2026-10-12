#!/usr/bin/env python3
"""
B0: Exploratory Data Analysis on BitcoinHeistData.csv.
Computes dataset dimensions, address uniqueness, class prevalence,
temporal distribution, and address overlap across time.
"""

import os
import sys
import numpy as np
import pandas as pd

def main():
    csv_path = "Dataset/Bitcoin Heist Ransomware Address/BitcoinHeistData.csv"
    if not os.path.exists(csv_path):
        print(f"Error: {csv_path} does not exist.")
        sys.exit(1)

    print(f"[EDA] Reading {csv_path}...")
    df = pd.read_csv(csv_path)

    total_rows, total_cols = df.shape
    cols = list(df.columns)

    # Label & target
    df["is_ransomware"] = (df["label"].astype(str).str.lower() != "white").astype(int)
    pos_rows = int(df["is_ransomware"].sum())
    neg_rows = total_rows - pos_rows
    pos_prevalence = pos_rows / total_rows

    # Address uniqueness and distribution
    unique_addresses = df["address"].nunique()
    addr_counts = df["address"].value_counts()
    
    # Address-level labels: does any address have both positive and negative labels?
    addr_pos_counts = df[df["is_ransomware"] == 1]["address"].nunique()
    addr_neg_counts = df[df["is_ransomware"] == 0]["address"].nunique()
    
    # Check overlap of addresses between positive and negative rows
    pos_addrs = set(df[df["is_ransomware"] == 1]["address"])
    neg_addrs = set(df[df["is_ransomware"] == 0]["address"])
    overlapping_addrs = len(pos_addrs.intersection(neg_addrs))

    # Temporal distribution
    min_year, max_year = int(df["year"].min()), int(df["year"].max())
    min_day, max_day = int(df["day"].min()), int(df["day"].max())

    year_summary = df.groupby("year").agg(
        total_rows=("is_ransomware", "count"),
        pos_rows=("is_ransomware", "sum"),
        unique_addresses=("address", "nunique")
    ).reset_index()
    year_summary["pos_prevalence_%"] = (year_summary["pos_rows"] / year_summary["total_rows"]) * 100

    # Address overlap across years
    year_addrs = {y: set(df[df["year"] == y]["address"]) for y in sorted(df["year"].unique())}
    cross_year_overlap = {}
    years = sorted(df["year"].unique())
    for i in range(len(years) - 1):
        y1, y2 = years[i], years[i+1]
        inter = len(year_addrs[y1].intersection(year_addrs[y2]))
        cross_year_overlap[f"{y1} -> {y2}"] = inter

    print("=" * 80)
    print("BITCOINHEIST EXPLORATORY DATA ANALYSIS (B0 REPORT)")
    print("=" * 80)
    print(f"Total Rows:                   {total_rows:,}")
    print(f"Total Columns:                {total_cols} {cols}")
    print(f"Memory Usage:                 {df.memory_usage().sum() / (1024**2):.2f} MB")
    print("-" * 80)
    print(f"Row-Level Class Distribution:")
    print(f"  Negative ('white') Rows:    {neg_rows:,} ({neg_rows/total_rows*100:.3f}%)")
    print(f"  Positive (Ransomware) Rows: {pos_rows:,} ({pos_prevalence*100:.3f}%)")
    print(f"  Prevalence (Base Rate):     {pos_prevalence:.6f}")
    print("-" * 80)
    print(f"Address-Level Distribution:")
    print(f"  Total Unique Addresses:     {unique_addresses:,}")
    print(f"  Unique Negative Addresses:  {addr_neg_counts:,}")
    print(f"  Unique Positive Addresses:  {addr_pos_counts:,}")
    print(f"  Mixed-Label Addresses:      {overlapping_addrs} (addresses appearing as both pos and neg)")
    print(f"  Rows per Address Percentiles:")
    print(f"    Min:                      {addr_counts.min()}")
    print(f"    25%:                      {addr_counts.quantile(0.25):.1f}")
    print(f"    Median (50%):             {addr_counts.quantile(0.50):.1f}")
    print(f"    75%:                      {addr_counts.quantile(0.75):.1f}")
    print(f"    90%:                      {addr_counts.quantile(0.90):.1f}")
    print(f"    99%:                      {addr_counts.quantile(0.99):.1f}")
    print(f"    Max:                      {addr_counts.max()}")
    print("-" * 80)
    print(f"Temporal Span:                Year {min_year} - {max_year}, Day {min_day} - {max_day}")
    print("\nYear-by-Year Breakdown:")
    print(year_summary.to_string(index=False))
    print("\nConsecutive-Year Address Overlap:")
    for pair, count in cross_year_overlap.items():
        print(f"  {pair}: {count:,} shared addresses")

    print("\n" + "-" * 80)
    print("Ransomware Families Breakdown:")
    ransomware_df = df[df["is_ransomware"] == 1]
    family_summary = ransomware_df.groupby("label").agg(
        positive_rows=("address", "count"),
        positive_addresses=("address", "nunique")
    ).reset_index().sort_values(by="positive_rows", ascending=False)
    family_summary["rows_per_address"] = (family_summary["positive_rows"] / family_summary["positive_addresses"]).round(3)
    family_summary["prevalence_share_%"] = (family_summary["positive_rows"] / len(ransomware_df) * 100).round(2)
    print(family_summary.to_string(index=False))
    print("=" * 80)

if __name__ == "__main__":
    main()
