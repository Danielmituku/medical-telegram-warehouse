"""
YOLO Detection Results Loader

This module loads YOLO detection results from CSV into PostgreSQL.
"""

import os
import csv
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any

import psycopg2
from psycopg2.extras import execute_values
from dotenv import load_dotenv
from loguru import logger

# Load environment variables
load_dotenv()

# Configure logging
LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)
logger.add(
    LOG_DIR / "yolo_loader_{time}.log",
    rotation="1 day",
    retention="7 days",
    level="INFO",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}"
)

# Database configuration
DB_CONFIG = {
    "host": os.getenv("POSTGRES_HOST", "localhost"),
    "port": os.getenv("POSTGRES_PORT", "5432"),
    "dbname": os.getenv("POSTGRES_DB", "medical_warehouse"),
    "user": os.getenv("POSTGRES_USER", "postgres"),
    "password": os.getenv("POSTGRES_PASSWORD", "postgres"),
}

# Paths
RESULTS_CSV = Path("data/processed/yolo_detections.csv")


class YOLOLoader:
    """Loader for YOLO detection results to PostgreSQL."""
    
    def __init__(self, db_config: Dict[str, str]):
        """
        Initialize the loader.
        
        Args:
            db_config: Database connection configuration
        """
        self.db_config = db_config
        self.conn = None
        
    def connect(self) -> None:
        """Connect to PostgreSQL database."""
        try:
            self.conn = psycopg2.connect(**self.db_config)
            logger.info("Connected to PostgreSQL successfully")
        except Exception as e:
            logger.error(f"Failed to connect to PostgreSQL: {str(e)}")
            raise
            
    def disconnect(self) -> None:
        """Disconnect from PostgreSQL database."""
        if self.conn:
            self.conn.close()
            logger.info("Disconnected from PostgreSQL")
            
    def create_table(self) -> None:
        """Create YOLO detections table if it doesn't exist."""
        create_sql = """
        CREATE TABLE IF NOT EXISTS raw.yolo_detections (
            id SERIAL PRIMARY KEY,
            message_id BIGINT NOT NULL,
            channel_name VARCHAR(255) NOT NULL,
            image_path VARCHAR(500),
            detected_class VARCHAR(100),
            confidence FLOAT,
            bbox_x1 FLOAT,
            bbox_y1 FLOAT,
            bbox_x2 FLOAT,
            bbox_y2 FLOAT,
            image_category VARCHAR(50),
            detected_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
        );
        
        CREATE INDEX IF NOT EXISTS idx_yolo_detections_message 
            ON raw.yolo_detections(channel_name, message_id);
        CREATE INDEX IF NOT EXISTS idx_yolo_detections_category 
            ON raw.yolo_detections(image_category);
        """
        
        try:
            with self.conn.cursor() as cur:
                cur.execute(create_sql)
                self.conn.commit()
                logger.info("YOLO detections table created successfully")
        except Exception as e:
            self.conn.rollback()
            logger.error(f"Error creating table: {str(e)}")
            raise
            
    def load_csv(self, csv_path: Path) -> List[Dict[str, Any]]:
        """
        Load detection results from CSV file.
        
        Args:
            csv_path: Path to CSV file
            
        Returns:
            List of detection dictionaries
        """
        results = []
        
        try:
            with open(csv_path, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    results.append(row)
                    
            logger.info(f"Loaded {len(results)} records from {csv_path}")
            
        except Exception as e:
            logger.error(f"Error loading CSV: {str(e)}")
            
        return results
        
    def insert_detections(self, detections: List[Dict[str, Any]]) -> int:
        """
        Insert detection results into PostgreSQL.
        
        Args:
            detections: List of detection dictionaries
            
        Returns:
            Number of rows inserted
        """
        if not detections:
            return 0
            
        # Clear existing data for fresh load
        clear_sql = "TRUNCATE TABLE raw.yolo_detections RESTART IDENTITY;"
        
        insert_sql = """
        INSERT INTO raw.yolo_detections (
            message_id, channel_name, image_path,
            detected_class, confidence,
            bbox_x1, bbox_y1, bbox_x2, bbox_y2,
            image_category, detected_at
        ) VALUES %s
        """
        
        # Prepare values
        values = []
        for det in detections:
            try:
                values.append((
                    int(det["message_id"]) if det["message_id"] else None,
                    det["channel_name"],
                    det["image_path"],
                    det["detected_class"] if det["detected_class"] else None,
                    float(det["confidence"]) if det["confidence"] else None,
                    float(det["bbox_x1"]) if det["bbox_x1"] else None,
                    float(det["bbox_y1"]) if det["bbox_y1"] else None,
                    float(det["bbox_x2"]) if det["bbox_x2"] else None,
                    float(det["bbox_y2"]) if det["bbox_y2"] else None,
                    det["image_category"],
                    det["detected_at"]
                ))
            except (ValueError, KeyError) as e:
                logger.warning(f"Skipping invalid record: {str(e)}")
                continue
                
        try:
            with self.conn.cursor() as cur:
                cur.execute(clear_sql)
                execute_values(cur, insert_sql, values)
                self.conn.commit()
                logger.info(f"Inserted {len(values)} detection records")
                return len(values)
        except Exception as e:
            self.conn.rollback()
            logger.error(f"Error inserting detections: {str(e)}")
            raise


def main():
    """Main function to load YOLO results to PostgreSQL."""
    logger.info("=" * 50)
    logger.info("Starting YOLO Results Loader")
    logger.info("=" * 50)
    
    if not RESULTS_CSV.exists():
        logger.error(f"Results CSV not found: {RESULTS_CSV}")
        logger.info("Run yolo_detect.py first to generate detection results")
        return
        
    loader = YOLOLoader(DB_CONFIG)
    
    try:
        loader.connect()
        loader.create_table()
        
        # Load CSV
        detections = loader.load_csv(RESULTS_CSV)
        
        # Insert to database
        if detections:
            loader.insert_detections(detections)
        else:
            logger.warning("No detections to load")
            
    finally:
        loader.disconnect()
        
    logger.info("=" * 50)
    logger.info("YOLO Results Loader completed!")
    logger.info("=" * 50)


if __name__ == "__main__":
    main()

