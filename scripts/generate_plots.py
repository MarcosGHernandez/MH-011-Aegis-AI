"""
Sentinel Edge AI Security System
High-Resolution Training & Latency Visualization Pipeline
"""

import os
import sys
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CSV_PATH = os.path.join(BASE_DIR, "runs", "detect", "runs", "detect", "sentinel_threat_v1", "results.csv")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")

os.makedirs(REPORTS_DIR, exist_ok=True)

# Dark modern industrial theme
plt.style.use('dark_background')
plt.rcParams['font.sans-serif'] = 'Segoe UI'
plt.rcParams['axes.edgecolor'] = '#444444'
plt.rcParams['axes.linewidth'] = 1.2


def plot_metrics_evolution(df: pd.DataFrame):
    """Plots Precision, Recall, mAP50, and mAP50-95 evolution over training epochs."""
    fig, ax = plt.subplots(figsize=(10, 6), dpi=300)
    
    epochs = df['epoch']
    
    ax.plot(epochs, df['metrics/precision(B)'] * 100, label='Precision (P)', color='#00E676', linewidth=2.5, marker='o', markersize=4)
    ax.plot(epochs, df['metrics/recall(B)'] * 100, label='Recall (R)', color='#29B6F6', linewidth=2.5, marker='s', markersize=4)
    ax.plot(epochs, df['metrics/mAP50(B)'] * 100, label='mAP50', color='#FFD54F', linewidth=3.0, marker='^', markersize=5)
    ax.plot(epochs, df['metrics/mAP50-95(B)'] * 100, label='mAP50-95', color='#FF4081', linewidth=2.5, marker='d', markersize=4)
    
    ax.set_title("Sentinel YOLOv8m - Detection Performance Metrics Evolution", fontsize=14, pad=15, fontweight='bold', color='#FFFFFF')
    ax.set_xlabel("Epoch", fontsize=12, color='#CCCCCC')
    ax.set_ylabel("Percentage (%)", fontsize=12, color='#CCCCCC')
    ax.set_ylim(0, 105)
    ax.grid(True, linestyle='--', alpha=0.3, color='#555555')
    ax.legend(loc='lower right', frameon=True, facecolor='#222222', edgecolor='#444444', fontsize=11)
    
    # Highlight final mAP50
    final_map50 = df['metrics/mAP50(B)'].iloc[-1] * 100
    final_epoch = epochs.iloc[-1]
    ax.annotate(f'Final mAP50: {final_map50:.1f}%', xy=(final_epoch, final_map50), xytext=(final_epoch - 4, final_map50 - 10),
                arrowprops=dict(facecolor='#FFD54F', shrink=0.05, width=1.5, headwidth=6),
                fontsize=10, fontweight='bold', color='#FFD54F', bbox=dict(boxstyle='round,pad=0.3', facecolor='#222222', edgecolor='#FFD54F'))

    plt.tight_layout()
    output_path = os.path.join(REPORTS_DIR, "metrics_evolution.png")
    plt.savefig(output_path)
    plt.close()
    print(f"Metrics plot saved to: {output_path}")


def plot_loss_curves(df: pd.DataFrame):
    """Plots Box Loss, Class Loss, and DFL Loss curves."""
    fig, axes = plt.subplots(1, 3, figsize=(15, 5), dpi=300)
    epochs = df['epoch']

    # Box Loss
    axes[0].plot(epochs, df['train/box_loss'], label='Train Box Loss', color='#FF5252', linewidth=2)
    axes[0].plot(epochs, df['val/box_loss'], label='Val Box Loss', color='#FF8A80', linewidth=2, linestyle='--')
    axes[0].set_title("Box Bounding Loss", fontsize=12, fontweight='bold')
    axes[0].set_xlabel("Epoch")
    axes[0].set_ylabel("Loss")
    axes[0].grid(True, alpha=0.3)
    axes[0].legend(facecolor='#222222', edgecolor='#444444')

    # Class Loss
    axes[1].plot(epochs, df['train/cls_loss'], label='Train Class Loss', color='#7C4DFF', linewidth=2)
    axes[1].plot(epochs, df['val/cls_loss'], label='Val Class Loss', color='#B388FF', linewidth=2, linestyle='--')
    axes[1].set_title("Classification Loss", fontsize=12, fontweight='bold')
    axes[1].set_xlabel("Epoch")
    axes[1].set_ylabel("Loss")
    axes[1].grid(True, alpha=0.3)
    axes[1].legend(facecolor='#222222', edgecolor='#444444')

    # DFL Loss
    axes[2].plot(epochs, df['train/dfl_loss'], label='Train DFL Loss', color='#00E5FF', linewidth=2)
    axes[2].plot(epochs, df['val/dfl_loss'], label='Val DFL Loss', color='#84FFFF', linewidth=2, linestyle='--')
    axes[2].set_title("Distribution Focal Loss (DFL)", fontsize=12, fontweight='bold')
    axes[2].set_xlabel("Epoch")
    axes[2].set_ylabel("Loss")
    axes[2].grid(True, alpha=0.3)
    axes[2].legend(facecolor='#222222', edgecolor='#444444')

    plt.tight_layout()
    output_path = os.path.join(REPORTS_DIR, "loss_curves.png")
    plt.savefig(output_path)
    plt.close()
    print(f"Loss curves saved to: {output_path}")


def plot_latency_benchmark():
    """Plots Latency and Throughput comparison between PyTorch CUDA and TensorRT FP16."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5), dpi=300)

    engines = ['PyTorch CUDA FP16', 'TensorRT FP16 (.engine)']
    latencies = [21.62, 16.73]  # ms
    fps = [46.3, 59.8]           # FPS
    colors = ['#FF7043', '#00E676']

    # Latency Bar Chart
    bars1 = ax1.bar(engines, latencies, color=colors, width=0.45, edgecolor='#FFFFFF', linewidth=1)
    ax1.axhline(y=20.0, color='#FF5252', linestyle='--', linewidth=2, label='Zero-Latency Constraint (<=20 ms)')
    ax1.set_title("Frame Inference Latency (ms)", fontsize=12, fontweight='bold')
    ax1.set_ylabel("Milliseconds (lower is better)")
    ax1.set_ylim(0, 30)
    ax1.grid(True, alpha=0.3, axis='y')
    ax1.legend(loc='upper right', facecolor='#222222', edgecolor='#444444')

    for bar in bars1:
        yval = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width()/2.0, yval + 0.8, f'{yval:.2f} ms', ha='center', va='bottom', fontweight='bold', fontsize=11)

    # FPS Bar Chart
    bars2 = ax2.bar(engines, fps, color=colors, width=0.45, edgecolor='#FFFFFF', linewidth=1)
    ax2.set_title("Throughput Rate (FPS)", fontsize=12, fontweight='bold')
    ax2.set_ylabel("Frames Per Second (higher is better)")
    ax2.set_ylim(0, 75)
    ax2.grid(True, alpha=0.3, axis='y')

    for bar in bars2:
        yval = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width()/2.0, yval + 1.5, f'{yval:.1f} FPS', ha='center', va='bottom', fontweight='bold', fontsize=11)

    plt.tight_layout()
    output_path = os.path.join(REPORTS_DIR, "latency_comparison.png")
    plt.savefig(output_path)
    plt.close()
    print(f"Latency comparison plot saved to: {output_path}")


def main():
    if not os.path.exists(CSV_PATH):
        print(f"CSV file not found at: {CSV_PATH}")
        sys.exit(1)
        
    df = pd.read_csv(CSV_PATH)
    # Strip whitespace from column names
    df.columns = df.columns.str.strip()
    
    plot_metrics_evolution(df)
    plot_loss_curves(df)
    plot_latency_benchmark()
    print("All high-resolution visualization charts generated successfully!")


if __name__ == "__main__":
    main()
