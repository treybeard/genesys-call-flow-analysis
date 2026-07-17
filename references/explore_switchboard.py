#!/usr/bin/env python3
"""
Deep-dive analysis of Switchboard CSV data.
Looks for patterns in call flows, queue routing, user interactions, and anomalies.
"""

import os
import pandas as pd
import numpy as np
from collections import Counter, defaultdict
from datetime import datetime

CSV_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../CSV Files/")

def load_switchboard_data():
    """Load all 3 monthly Switchboard CSV files."""
    files = []
    for f in sorted(os.listdir(CSV_DIR)):
        if "Switch" in f and f.endswith(".csv") and len(f.split("-")) == 3:
            files.append(f)
    
    print(f"Found {len(files)} Switchboard files:")
    for f in files:
        print(f"  {f}")
    
    dfs = {}
    for f in files:
        dfs[f] = pd.read_csv(os.path.join(CSV_DIR, f), dtype=str)
    
    return dfs

def analyze_columns(dfs):
    """Print all columns and their data types."""
    all_dfs = list(dfs.values())
    if not all_dfs:
        print("No data!")
        return
    
    # All columns from first dataframe
    cols = list(all_dfs[0].columns)
    print("\n=== COLUMNS ===")
    print(f"Total columns: {len(cols)}")
    print("Columns: " + ", ".join(cols))
    return cols

def analyze_call_flow(dfs, cols):
    """Analyze call flow through queues and user interactions."""
    print("\n=== CALL FLOW ANALYSIS ===")
    
    # Look for queues
    queue_cols = [c for c in cols if "ueue" in c.lower()]
    print(f"\nQueue columns found: {queue_cols}")
    
    # Look for outcomes
    outcome_cols = [c for c in cols if "utcome" in c.lower() or "tat" in c.lower() or "tatus" in c.lower()]
    print(f"Outcome/Trend columns found: {outcome_cols}")
    
    # Look for user interactions
    interaction_cols = [c for c in cols if "nteract" in c.lower() or "ser" in c.lower() or "ction" in c.lower() or "ookup" in c.lower() or "ervice" in c.lower()]
    print(f"User interaction columns found: {interaction_cols}")
    
    # Analyze each month
    for fname, df in dfs.items():
        print(f"\n--- {fname} ---")
        print(f"  Shape: {df.shape}")
        
        # Print some sample rows to understand data structure
        print(f"  Sample row (first 5 columns):")
        for i, col in enumerate(cols[:5]):
            val = df.iloc[0][col]
            print(f"    {col}: {val}")
        
        # Analyze queues
        for qcol in queue_cols:
            unique_values = df[qcol].dropna().unique()
            print(f"  {qcol}: {len(unique_values)} unique values")
            print(f"    Top 5: {Counter(df[qcol].dropna()).most_common(5)}")
        
        # Analyze outcomes
        for ocol in outcome_cols:
            unique_values = df[ocol].dropna().unique()
            print(f"  {ocol}: {len(unique_values)} unique values")
            print(f"    Top 5: {Counter(df[ocol].dropna()).most_common(5)}")
        
        # Analyze user interactions
        for icol in interaction_cols:
            unique_values = df[icol].dropna().unique()
            print(f"  {icol}: {len(unique_values)} unique values")
            print(f"    Top 5: {Counter(df[icol].dropna()).most_common(5)}")

def analyze_routing_patterns(dfs, cols):
    """Look for routing patterns, transfer behaviors, and service tree logic."""
    print("\n=== ROUTING PATTERNS ===")
    
    for fname, df in dfs.items():
        print(f"\n--- {fname} ---")
        
        # Look for transfer-related columns
        transfer_cols = [c for c in cols if "ransfer" in c.lower() or "irect" in c.lower() or "route" in c.lower()]
        if transfer_cols:
            print(f"  Transfer/routing columns: {transfer_cols}")
            for tcol in transfer_cols:
                unique_vals = df[tcol].dropna().unique()
                print(f"    {tcol}: {len(unique_vals)} unique values")
                if len(unique_vals) <= 20:  # Print all if small number
                    print(f"    Values: {list(unique_vals)[:20]}")
        
        # Look for caller entered data (dialpad, voice menu choices)
        dialpad_cols = [c for c in cols if "ialpad" in c.lower() or "oice" in c.lower() or "enu" in c.lower() or "hoice" in c.lower()]
        if dialpad_cols:
            print(f"  Caller input columns: {dialpad_cols}")
            for dcol in dialpad_cols:
                unique_vals = df[dcol].dropna().unique()
                print(f"    {dcol}: {len(unique_vals)} unique values")

def analyze_timing_patterns(dfs, cols):
    """Analyze timing, duration, and time-of-day patterns."""
    print("\n=== TIMING PATTERNS ===")
    
    for fname, df in dfs.items():
        print(f"\n--- {fname} ---")
        
        # Look for timing columns
        timing_cols = [c for c in cols if "ime" in c.lower() or "uration" in c.lower() or "elay" in c.lower() or "wait" in c.lower()]
        print(f"  Timing columns: {timing_cols}")
        
        for tcol in timing_cols:
            try:
                vals = pd.to_numeric(df[tcol], errors="coerce").dropna()
                print(f"    {tcol}: mean={vals.mean():.2f}, median={vals.median():.2f}, p95={vals.quantile(0.95):.2f}")
            except:
                print(f"    {tcol}: not numeric, unique values: {len(df[tcol].dropna().unique())}")

def analyze_service_trees(dfs, cols):
    """Analyze service tree patterns and routing logic."""
    print("\n=== SERVICE TREE ANALYSIS ===")
    
    for fname, df in dfs.items():
        print(f"\n--- {fname} ---")
        
        # Look for service tree columns
        service_cols = [c for c in cols if "ervice" in c.lower() or "ree" in c.lower() or "branch" in c.lower()]
        if service_cols:
            print(f"  Service tree columns: {service_cols}")
            for scol in service_cols:
                unique_vals = df[scol].dropna().unique()
                print(f"    {scol}: {len(unique_vals)} unique values")
                if len(unique_vals) <= 20:
                    print(f"    Top 10: {Counter(df[scol].dropna()).most_common(10)}")

def main():
    """Run full analysis on Switchboard data."""
    print("Analyzing Switchboard Call Data...")
    print(f"CSV Directory: {CSV_DIR}")
    
    dfs = load_switchboard_data()
    if not dfs:
        print("No data found!")
        return
    
    cols = analyze_columns(dfs)
    analyze_call_flow(dfs, cols)
    analyze_routing_patterns(dfs, cols)
    analyze_timing_patterns(dfs, cols)
    analyze_service_trees(dfs, cols)
    
    print("\n=== SUMMARY ===")
    print("Check the above for interesting patterns in:")
    print("  - Call flow through queues")
    print("  - User interactions and routing choices")
    print("  - Transfer behaviors")
    print("  - Timing patterns and bottlenecks")
    print("  - Service tree usage")

if __name__ == "__main__":
    main()
