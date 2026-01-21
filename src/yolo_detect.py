"""
YOLO Object Detection for Medical Telegram Images

This module uses YOLOv8 to detect objects in images downloaded from
Telegram channels and categorizes them for analytical purposes.
"""

import os
import csv
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple

import cv2
import numpy as np
from ultralytics import YOLO
from dotenv import load_dotenv
from loguru import logger

# Load environment variables
load_dotenv()

# Configure logging
LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)
logger.add(
    LOG_DIR / "yolo_detect_{time}.log",
    rotation="1 day",
    retention="7 days",
    level="INFO",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}"
)

# Paths
IMAGES_DIR = Path("data/raw/images")
OUTPUT_DIR = Path("data/processed")
RESULTS_CSV = OUTPUT_DIR / "yolo_detections.csv"

# YOLO model
MODEL_NAME = "yolov8n.pt"  # nano model for efficiency

# Classes relevant for categorization
PERSON_CLASSES = {"person"}
PRODUCT_CLASSES = {"bottle", "cup", "bowl", "vase", "potted plant"}
CONTAINER_CLASSES = {"bottle", "cup", "bowl", "vase", "box"}


class YOLODetector:
    """YOLO-based object detector for medical product images."""
    
    def __init__(self, model_name: str = MODEL_NAME):
        """
        Initialize the YOLO detector.
        
        Args:
            model_name: Name of the YOLO model to use
        """
        self.model_name = model_name
        self.model: Optional[YOLO] = None
        self.class_names: Dict[int, str] = {}
        
        # Create output directory
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        
    def load_model(self) -> None:
        """Load the YOLO model."""
        logger.info(f"Loading YOLO model: {self.model_name}")
        try:
            self.model = YOLO(self.model_name)
            self.class_names = self.model.names
            logger.info(f"Model loaded successfully. {len(self.class_names)} classes available.")
        except Exception as e:
            logger.error(f"Failed to load YOLO model: {str(e)}")
            raise
            
    def detect_objects(
        self, 
        image_path: Path, 
        confidence_threshold: float = 0.25
    ) -> List[Dict[str, Any]]:
        """
        Detect objects in an image.
        
        Args:
            image_path: Path to the image file
            confidence_threshold: Minimum confidence for detections
            
        Returns:
            List of detection dictionaries
        """
        if self.model is None:
            self.load_model()
            
        detections = []
        
        try:
            # Run inference
            results = self.model(str(image_path), conf=confidence_threshold, verbose=False)
            
            for result in results:
                boxes = result.boxes
                
                if boxes is None or len(boxes) == 0:
                    continue
                    
                for i, box in enumerate(boxes):
                    detection = {
                        "class_id": int(box.cls[0]),
                        "class_name": self.class_names[int(box.cls[0])],
                        "confidence": float(box.conf[0]),
                        "bbox_x1": float(box.xyxy[0][0]),
                        "bbox_y1": float(box.xyxy[0][1]),
                        "bbox_x2": float(box.xyxy[0][2]),
                        "bbox_y2": float(box.xyxy[0][3]),
                    }
                    detections.append(detection)
                    
            logger.debug(f"Found {len(detections)} objects in {image_path.name}")
            
        except Exception as e:
            logger.error(f"Error detecting objects in {image_path}: {str(e)}")
            
        return detections
    
    def categorize_image(self, detections: List[Dict[str, Any]]) -> str:
        """
        Categorize an image based on detected objects.
        
        Categories:
        - promotional: Contains person + product (someone showing/holding item)
        - product_display: Contains bottle/container, no person
        - lifestyle: Contains person, no product
        - other: Neither detected
        
        Args:
            detections: List of detection dictionaries
            
        Returns:
            Image category string
        """
        if not detections:
            return "other"
            
        detected_classes = {d["class_name"] for d in detections}
        
        has_person = bool(detected_classes & PERSON_CLASSES)
        has_product = bool(detected_classes & PRODUCT_CLASSES)
        has_container = bool(detected_classes & CONTAINER_CLASSES)
        
        if has_person and (has_product or has_container):
            return "promotional"
        elif has_product or has_container:
            return "product_display"
        elif has_person:
            return "lifestyle"
        else:
            return "other"
            
    def process_channel_images(self, channel_name: str) -> List[Dict[str, Any]]:
        """
        Process all images from a specific channel.
        
        Args:
            channel_name: Name of the channel directory
            
        Returns:
            List of detection results
        """
        channel_dir = IMAGES_DIR / channel_name
        results = []
        
        if not channel_dir.exists():
            logger.warning(f"Channel directory not found: {channel_dir}")
            return results
            
        image_files = list(channel_dir.glob("*.jpg")) + list(channel_dir.glob("*.png"))
        logger.info(f"Processing {len(image_files)} images from {channel_name}")
        
        for image_path in image_files:
            try:
                # Extract message_id from filename (assuming format: message_id.jpg)
                message_id = image_path.stem
                
                # Detect objects
                detections = self.detect_objects(image_path)
                
                # Categorize image
                category = self.categorize_image(detections)
                
                # Create result entry for each detection
                if detections:
                    for det in detections:
                        result = {
                            "message_id": message_id,
                            "channel_name": channel_name,
                            "image_path": str(image_path),
                            "detected_class": det["class_name"],
                            "confidence": det["confidence"],
                            "bbox_x1": det["bbox_x1"],
                            "bbox_y1": det["bbox_y1"],
                            "bbox_x2": det["bbox_x2"],
                            "bbox_y2": det["bbox_y2"],
                            "image_category": category,
                            "detected_at": datetime.now().isoformat()
                        }
                        results.append(result)
                else:
                    # No detections - still record the image
                    result = {
                        "message_id": message_id,
                        "channel_name": channel_name,
                        "image_path": str(image_path),
                        "detected_class": None,
                        "confidence": None,
                        "bbox_x1": None,
                        "bbox_y1": None,
                        "bbox_x2": None,
                        "bbox_y2": None,
                        "image_category": category,
                        "detected_at": datetime.now().isoformat()
                    }
                    results.append(result)
                    
            except Exception as e:
                logger.error(f"Error processing {image_path}: {str(e)}")
                
        return results
    
    def process_all_channels(self) -> List[Dict[str, Any]]:
        """
        Process images from all channel directories.
        
        Returns:
            Combined list of all detection results
        """
        all_results = []
        
        if not IMAGES_DIR.exists():
            logger.warning(f"Images directory not found: {IMAGES_DIR}")
            return all_results
            
        # Find all channel directories
        channel_dirs = [d for d in IMAGES_DIR.iterdir() if d.is_dir()]
        logger.info(f"Found {len(channel_dirs)} channel directories")
        
        for channel_dir in channel_dirs:
            results = self.process_channel_images(channel_dir.name)
            all_results.extend(results)
            
        logger.info(f"Total detections: {len(all_results)}")
        return all_results
    
    def save_results_to_csv(self, results: List[Dict[str, Any]]) -> Path:
        """
        Save detection results to CSV file.
        
        Args:
            results: List of detection result dictionaries
            
        Returns:
            Path to saved CSV file
        """
        if not results:
            logger.warning("No results to save")
            return RESULTS_CSV
            
        fieldnames = [
            "message_id", "channel_name", "image_path",
            "detected_class", "confidence",
            "bbox_x1", "bbox_y1", "bbox_x2", "bbox_y2",
            "image_category", "detected_at"
        ]
        
        with open(RESULTS_CSV, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(results)
            
        logger.info(f"Saved {len(results)} results to {RESULTS_CSV}")
        return RESULTS_CSV
    
    def get_category_statistics(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Calculate statistics about image categories.
        
        Args:
            results: List of detection results
            
        Returns:
            Dictionary with statistics
        """
        if not results:
            return {}
            
        # Get unique images (by message_id and channel)
        unique_images = {}
        for r in results:
            key = (r["message_id"], r["channel_name"])
            if key not in unique_images:
                unique_images[key] = r["image_category"]
                
        # Count categories
        category_counts = {}
        for category in unique_images.values():
            category_counts[category] = category_counts.get(category, 0) + 1
            
        # Count detected classes
        class_counts = {}
        for r in results:
            if r["detected_class"]:
                cls = r["detected_class"]
                class_counts[cls] = class_counts.get(cls, 0) + 1
                
        return {
            "total_images": len(unique_images),
            "category_distribution": category_counts,
            "top_detected_classes": dict(
                sorted(class_counts.items(), key=lambda x: x[1], reverse=True)[:10]
            )
        }


def main():
    """Main function to run YOLO detection pipeline."""
    logger.info("=" * 50)
    logger.info("Starting YOLO Object Detection Pipeline")
    logger.info("=" * 50)
    
    detector = YOLODetector()
    
    try:
        # Load model
        detector.load_model()
        
        # Process all channel images
        results = detector.process_all_channels()
        
        if results:
            # Save to CSV
            detector.save_results_to_csv(results)
            
            # Print statistics
            stats = detector.get_category_statistics(results)
            logger.info("=" * 50)
            logger.info("Detection Statistics:")
            logger.info(f"  Total images processed: {stats.get('total_images', 0)}")
            logger.info("  Category distribution:")
            for cat, count in stats.get('category_distribution', {}).items():
                logger.info(f"    {cat}: {count}")
            logger.info("  Top detected classes:")
            for cls, count in stats.get('top_detected_classes', {}).items():
                logger.info(f"    {cls}: {count}")
        else:
            logger.warning("No images found to process")
            
    except Exception as e:
        logger.error(f"Pipeline failed: {str(e)}")
        raise
        
    logger.info("=" * 50)
    logger.info("YOLO Detection Pipeline completed!")
    logger.info("=" * 50)


if __name__ == "__main__":
    main()

