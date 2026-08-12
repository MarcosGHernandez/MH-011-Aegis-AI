"""
Sentinel Edge AI Security System
Phase 3: Hardware Acceleration & TensorRT FP16 Export Pipeline

This script exports trained PyTorch model checkpoints (.pt) to ONNX and optimized TensorRT FP16 engines (.engine)
and benchmarks inference latency on NVIDIA RTX 3070 Ti to guarantee the Zero-Latency Constraint (<=20 ms / frame).
"""

import os
import sys
import time
import logging
import argparse
import numpy as np
import torch
from ultralytics import YOLO

# Configure logging according to AGENTS.md conventions
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s'
)
logger = logging.getLogger("sentinel.tensorrt_export")

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DEFAULT_MODEL = os.path.join(BASE_DIR, "models", "weights", "sentinel_best.pt")
EXPORT_DIR = os.path.join(BASE_DIR, "models", "exported")


def export_to_tensorrt(model_path: str, format_type: str = "engine", half: bool = True, imgsz: int = 640) -> str:
    """Exports a PyTorch YOLO model to TensorRT FP16 engine.

    Args:
        model_path: Path to PyTorch .pt weights file.
        format_type: Export format ('engine' for TensorRT, 'onnx' for ONNX).
        half: Enable FP16 half precision.
        imgsz: Image resolution size.

    Returns:
        Path to exported engine/onnx file.
    """
    if not os.path.exists(model_path):
        # Fallback to pretrained model if sentinel_best.pt not found yet
        fallback = os.path.join(BASE_DIR, "models", "weights", "yolov8m.pt")
        if os.path.exists(fallback):
            logger.warning(f"Target model {model_path} not found. Using fallback: {fallback}")
            model_path = fallback
        else:
            logger.error(f"No model found at {model_path} or fallback {fallback}.")
            sys.exit(1)

    logger.info(f"Loading PyTorch model for export: {model_path}")
    model = YOLO(model_path)

    os.makedirs(EXPORT_DIR, exist_ok=True)
    logger.info(f"Exporting model to format='{format_type}' (half={half}, imgsz={imgsz})...")

    export_kwargs = {
        "format": format_type,
        "imgsz": imgsz,
        "device": 0,
        "dynamic": False
    }
    if format_type == "engine":
        export_kwargs["half"] = half
        export_kwargs["workspace"] = 4

    exported_path = model.export(**export_kwargs)

    logger.info(f"Export completed! Engine artifact saved at: {exported_path}")
    return exported_path


def benchmark_inference_latency(model_path: str, iterations: int = 100, imgsz: int = 640):
    """Benchmarks inference latency per frame over dummy GPU tensors.

    Args:
        model_path: Path to exported engine or PyTorch model.
        iterations: Number of test iterations.
        imgsz: Input resolution.
    """
    if not torch.cuda.is_available():
        logger.warning("CUDA GPU not available for benchmark.")
        return

    logger.info(f"Running Inference Latency Benchmark on: {model_path}")
    model = YOLO(model_path)

    # Warmup runs
    dummy_input = np.random.randint(0, 255, (imgsz, imgsz, 3), dtype=np.uint8)
    logger.info("Warming up GPU TensorRT engine...")
    for _ in range(10):
        model.predict(dummy_input, device=0, verbose=False)

    latencies = []
    logger.info(f"Measuring average latency across {iterations} frames...")
    for i in range(iterations):
        t0 = time.perf_counter()
        results = model.predict(dummy_input, device=0, verbose=False)
        t1 = time.perf_counter()
        latencies.append((t1 - t0) * 1000.0)

    avg_ms = np.mean(latencies)
    std_ms = np.std(latencies)
    min_ms = np.min(latencies)
    max_ms = np.max(latencies)
    fps = 1000.0 / avg_ms

    logger.info("==================================================")
    logger.info("       SENTINEL LATENCY BENCHMARK RESULTS         ")
    logger.info("==================================================")
    logger.info(f"Average Frame Latency : {avg_ms:.2f} ms (+/- {std_ms:.2f} ms)")
    logger.info(f"Min / Max Latency     : {min_ms:.2f} ms / {max_ms:.2f} ms")
    logger.info(f"Estimated Throughput  : {fps:.1f} FPS")
    
    if avg_ms <= 20.0:
        logger.info("✅ PASS: Zero-Latency Constraint (<=20 ms) achieved!")
    else:
        logger.warning("⚠️ FAIL: Latency exceeds 20 ms constraint!")
    logger.info("==================================================")


def main():
    parser = argparse.ArgumentParser(description="Sentinel TensorRT Export & Latency Benchmark")
    parser.add_argument("--model", type=str, default=DEFAULT_MODEL, help="Path to input PyTorch model (.pt)")
    parser.add_argument("--format", type=str, default="engine", choices=["engine", "onnx"], help="Export format")
    parser.add_argument("--imgsz", type=int, default=640, help="Resolution")
    parser.add_argument("--benchmark", action="store_true", help="Run latency benchmark after export")
    args = parser.parse_args()

    exported_file = export_to_tensorrt(model_path=args.model, format_type=args.format, half=True, imgsz=args.imgsz)
    
    if args.benchmark:
        benchmark_inference_latency(exported_file, iterations=100, imgsz=args.imgsz)


if __name__ == "__main__":
    main()
