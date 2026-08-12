"""
Sentinel Edge AI Security System
Phase 2: Model Fine-Tuning Pipeline

This script trains a high-precision YOLO object detector (YOLOv8/v9/v10) on the preprocessed
Sentinel dataset (22,837 images) utilizing GPU FP16 CUDA acceleration.
"""

import os
import sys
import yaml
import logging
import argparse
import torch
from ultralytics import YOLO

# Configure logging according to AGENTS.md conventions
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s'
)
logger = logging.getLogger("sentinel.model_training")

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_YAML = os.path.join(BASE_DIR, "Data", "data.yaml")
DEFAULT_WEIGHTS = os.path.join(BASE_DIR, "models", "weights", "yolov8m.pt")
OUTPUT_WEIGHTS_DIR = os.path.join(BASE_DIR, "models", "weights")


def check_environment() -> str:
    """Verifies GPU availability and returns target device string."""
    if not torch.cuda.is_available():
        logger.warning("CUDA GPU not detected! Training will fall back to CPU (Not recommended for production).")
        return "cpu"
    
    device_name = torch.cuda.get_device_name(0)
    vram_gb = torch.cuda.get_device_properties(0).total_memory / (1024 ** 3)
    logger.info(f"Detected GPU Hardware: {device_name} ({vram_gb:.2f} GB VRAM)")
    logger.info(f"PyTorch Version: {torch.__version__} with CUDA support")
    return "0"


def train_sentinel_model(
    model_path: str = DEFAULT_WEIGHTS,
    data_config: str = DATA_YAML,
    epochs: int = 50,
    batch_size: int = 16,
    img_size: int = 640,
    project_name: str = "runs/detect",
    run_name: str = "sentinel_threat_v1",
    resume: bool = False
):
    """Executes YOLO fine-tuning on Sentinel Threat Dataset.

    Args:
        model_path: Path to pretrained PyTorch weights (.pt) or checkpoint to resume.
        data_config: Path to data.yaml file.
        epochs: Number of training epochs.
        batch_size: Training batch size.
        img_size: Image input size (640x640).
        project_name: Directory path for experiment runs.
        run_name: Name of current training run.
        resume: Resume training from last checkpoint.
    """
    device = check_environment()
    
    if not os.path.exists(data_config):
        logger.error(f"data.yaml not found at {data_config}. Run scripts/01_preprocess.py first!")
        sys.exit(1)

    checkpoint_last = os.path.join(project_name, run_name, "weights", "last.pt")
    checkpoint_ep15 = os.path.join(project_name, run_name, "weights", "epoch15.pt")
    
    if resume:
        if os.path.exists(checkpoint_ep15):
            model_path = checkpoint_ep15
            logger.info(f"Resuming fine-tuning from epoch15 checkpoint: {model_path}")
        elif os.path.exists(checkpoint_last):
            model_path = checkpoint_last
            logger.info(f"Resuming fine-tuning from last checkpoint: {model_path}")
        else:
            logger.warning(f"No checkpoint found, using base model: {model_path}")

    if not os.path.exists(model_path):
        logger.warning(f"Weights file not found at {model_path}, attempting Ultralytics auto-download...")

    logger.info("==================================================")
    logger.info("      SENTINEL MODEL FINE-TUNING PIPELINE         ")
    logger.info("==================================================")
    logger.info(f"Pretrained Model : {model_path}")
    logger.info(f"Dataset Config   : {data_config}")
    logger.info(f"Target Epochs    : {epochs}")
    logger.info(f"Batch Size       : {batch_size}")
    logger.info(f"Resolution       : {img_size}x{img_size}")
    logger.info(f"Target Device    : GPU {device}")
    logger.info("==================================================")

    # Initialize YOLO Model
    model = YOLO(model_path)

    # Execute Training
    results = model.train(
        data=data_config,
        epochs=epochs,
        batch=batch_size,
        imgsz=img_size,
        device=device,
        half=True,             # AMP FP16 Mixed Precision
        workers=4,
        project=project_name,
        name=run_name,
        exist_ok=True,
        pretrained=True,
        optimizer="AdamW",
        lr0=0.001,
        lrf=0.01,
        save=True,
        save_period=5,
        plots=True
    )

    logger.info("Training finished successfully!")

    # Locate and copy best model to models/weights/sentinel_best.pt
    best_pt_path = os.path.join(project_name, run_name, "weights", "best.pt")
    if os.path.exists(best_pt_path):
        dest_best = os.path.join(OUTPUT_WEIGHTS_DIR, "sentinel_best.pt")
        import shutil
        shutil.copy(best_pt_path, dest_best)
        logger.info(f"Best fine-tuned model saved to: {dest_best}")
    else:
        logger.warning("Could not find best.pt in run output folder.")

    return results


def main():
    parser = argparse.ArgumentParser(description="Sentinel YOLO Fine-Tuning Pipeline")
    parser.add_argument("--model", type=str, default=DEFAULT_WEIGHTS, help="Path to pretrained model weights")
    parser.add_argument("--data", type=str, default=DATA_YAML, help="Path to data.yaml")
    parser.add_argument("--epochs", type=int, default=50, help="Number of epochs to train")
    parser.add_argument("--batch", type=int, default=16, help="Batch size")
    parser.add_argument("--imgsz", type=int, default=640, help="Image resolution")
    parser.add_argument("--resume", action="store_true", help="Resume training from last checkpoint")
    args = parser.parse_args()

    train_sentinel_model(
        model_path=args.model,
        data_config=args.data,
        epochs=args.epochs,
        batch_size=args.batch,
        img_size=args.imgsz,
        resume=args.resume
    )


if __name__ == "__main__":
    main()
