"""
Sentinel Edge AI Security System
Phase 1: Data Engineering & Parallel Preprocessing Pipeline

This script normalizes bounding box annotations, cleans up temporary/incomplete download files,
remaps class IDs to a unified schema (Binary 'weapon' mode by default), updates data.yaml,
and validates the integrity of the train/valid/test datasets using multithreading for ultra-fast I/O.
"""

import os
import yaml
import logging
import argparse
from typing import Dict, List, Tuple
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed

# Configure logging according to AGENTS.md conventions
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s'
)
logger = logging.getLogger("sentinel.data_preprocessing")

DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "Data"))
MAX_WORKERS = 32


def remove_incomplete_downloads(data_dir: str) -> List[str]:
    """Scans and removes incomplete browser download files (.opdownload)."""
    deleted_files = []
    for root, _, files in os.walk(data_dir):
        for f in files:
            if f.endswith('.opdownload') or f.endswith('.tmp'):
                path = os.path.join(root, f)
                try:
                    os.remove(path)
                    deleted_files.append(path)
                    logger.info(f"Removed incomplete download file: {path}")
                except Exception as e:
                    logger.warning(f"Failed to remove file {path}: {e}")
    return deleted_files


def _process_single_label_file(file_path: str, mode: str) -> Tuple[bool, int, Counter]:
    """Helper function to audit and remap a single label file in parallel."""
    modified = False
    box_count = 0
    local_counter = Counter()
    lines_to_write = []

    with open(file_path, 'r') as f:
        lines = f.readlines()

    for line in lines:
        parts = line.strip().split()
        if len(parts) >= 5:
            box_count += 1
            orig_cls = parts[0]
            try:
                local_counter[int(orig_cls)] += 1
            except ValueError:
                pass

            if mode == "binary":
                clamped_coords = []
                for val_str in parts[1:5]:
                    try:
                        val = float(val_str)
                        clamped_val = max(0.0, min(1.0, val))
                        clamped_coords.append(f"{clamped_val:.6f}")
                    except ValueError:
                        clamped_coords.append(val_str)

                if orig_cls != "0":
                    modified = True
                lines_to_write.append(f"0 {' '.join(clamped_coords)}\n")
            else:
                lines_to_write.append(line)
        else:
            lines_to_write.append(line)

    if mode == "binary" and modified:
        with open(file_path, 'w') as f:
            f.writelines(lines_to_write)

    return modified, box_count, local_counter


def process_split_parallel(split_path: str, mode: str = "binary") -> Tuple[int, int, int, Counter]:
    """Processes a dataset split in parallel using ThreadPoolExecutor."""
    img_dir = os.path.join(split_path, "images")
    lbl_dir = os.path.join(split_path, "labels")

    if not os.path.exists(img_dir) or not os.path.exists(lbl_dir):
        logger.error(f"Directory missing in split path: {split_path}")
        return 0, 0, 0, Counter()

    valid_imgs = 0
    corrupt_imgs = 0

    with os.scandir(img_dir) as it:
        for entry in it:
            if entry.is_file() and entry.name.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp')):
                if entry.stat().st_size > 0:
                    valid_imgs += 1
                else:
                    corrupt_imgs += 1

    label_files = []
    with os.scandir(lbl_dir) as it:
        for entry in it:
            if entry.is_file() and entry.name.endswith('.txt'):
                label_files.append(entry.path)

    total_modified = 0
    total_boxes = 0
    aggregated_counter = Counter()

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = [executor.submit(_process_single_label_file, f, mode) for f in label_files]
        for future in as_completed(futures):
            mod, boxes, cnt = future.result()
            if mod:
                total_modified += 1
            total_boxes += boxes
            aggregated_counter.update(cnt)

    return valid_imgs, corrupt_imgs, len(label_files), total_modified, total_boxes, aggregated_counter


def update_data_yaml(data_dir: str, num_classes: int = 1, class_names: List[str] = None) -> str:
    """Creates or updates the data.yaml file for YOLO training."""
    if class_names is None:
        class_names = ["weapon"]

    yaml_path = os.path.join(data_dir, "data.yaml")
    data_config = {
        "path": os.path.abspath(data_dir).replace("\\", "/"),
        "train": "train/images",
        "val": "valid/images",
        "test": "test/images",
        "nc": num_classes,
        "names": class_names,
        "sentinel_metadata": {
            "version": "1.0.0",
            "task": "Threat Detection",
            "edge_target": "TensorRT FP16 / YOLOv8-v10",
        }
    }

    with open(yaml_path, 'w') as f:
        yaml.dump(data_config, f, default_flow_style=False, sort_keys=False)

    logger.info(f"Updated data.yaml successfully at {yaml_path}")
    return yaml_path


def main():
    parser = argparse.ArgumentParser(description="Sentinel Data Preprocessing & Sanitization Pipeline")
    parser.add_argument("--data-dir", type=str, default=DATA_DIR, help="Path to Data folder")
    parser.add_argument("--mode", type=str, choices=["binary", "audit"], default="binary",
                        help="Mode: 'binary' to remap all classes to 0 ('weapon'), 'audit' for inspection only")
    args = parser.parse_args()

    data_dir = args.data_dir
    logger.info(f"Starting Data Preprocessing Pipeline on: {data_dir} with {MAX_WORKERS} threads")

    # Step 1: Cleanup incomplete downloads
    deleted = remove_incomplete_downloads(data_dir)
    logger.info(f"Cleaned up {len(deleted)} incomplete download files.")

    # Step 2: Parallel Process Splits
    splits = ["train", "valid", "test"]
    for split in splits:
        split_path = os.path.join(data_dir, split)
        v_img, c_img, n_lbls, n_mod, n_boxes, cls_dist = process_split_parallel(split_path, mode=args.mode)
        logger.info(
            f"Split [{split:5s}]: Images={v_img} (Corrupt={c_img}), Labels={n_lbls}, "
            f"Remapped={n_mod}, BBoxes={n_boxes}, ClassDist={dict(cls_dist)}"
        )

    # Step 3: Update data.yaml
    if args.mode == "binary":
        update_data_yaml(data_dir, num_classes=1, class_names=["weapon"])

    logger.info("Data Preprocessing & Sanitization Pipeline completed successfully.")


if __name__ == "__main__":
    main()
