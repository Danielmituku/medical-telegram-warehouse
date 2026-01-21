"""
Data Loader for Medical Telegram Warehouse

This module loads raw JSON data from the data lake into PostgreSQL.
"""

import os
import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional

import psycopg2
from psycopg2.extras import execute_values, Json
from dotenv import load_dotenv
from loguru import logger

# Load environment variables
load_dotenv()

# Configure logging
LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)
logger.add(
    LOG_DIR / "loader_{time}.log",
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

# Data paths
DATA_DIR = Path("data/raw")
MESSAGES_DIR = DATA_DIR / "telegram_messages"


class DataLoader:
    """Loader for raw JSON data to PostgreSQL."""
    
    def __init__(self, db_config: Dict[str, str]):
        """
        Initialize the data loader.
        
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
            
    def create_raw_schema(self) -> None:
        """Create raw schema and tables if they don't exist."""
        create_schema_sql = """
        CREATE SCHEMA IF NOT EXISTS raw;
        """
        
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS raw.telegram_messages (
            id SERIAL PRIMARY KEY,
            message_id BIGINT NOT NULL,
            channel_name VARCHAR(255) NOT NULL,
            channel_username VARCHAR(255),
            message_date TIMESTAMP WITH TIME ZONE,
            message_text TEXT,
            has_media BOOLEAN DEFAULT FALSE,
            media_type VARCHAR(50),
            image_path VARCHAR(500),
            views INTEGER DEFAULT 0,
            forwards INTEGER DEFAULT 0,
            replies INTEGER DEFAULT 0,
            edit_date TIMESTAMP WITH TIME ZONE,
            raw_json JSONB,
            scraped_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(channel_name, message_id)
        );
        
        CREATE INDEX IF NOT EXISTS idx_telegram_messages_channel 
            ON raw.telegram_messages(channel_name);
        CREATE INDEX IF NOT EXISTS idx_telegram_messages_date 
            ON raw.telegram_messages(message_date);
        CREATE INDEX IF NOT EXISTS idx_telegram_messages_has_media 
            ON raw.telegram_messages(has_media);
        """
        
        try:
            with self.conn.cursor() as cur:
                cur.execute(create_schema_sql)
                cur.execute(create_table_sql)
                self.conn.commit()
                logger.info("Raw schema and tables created successfully")
        except Exception as e:
            self.conn.rollback()
            logger.error(f"Error creating schema: {str(e)}")
            raise
            
    def load_json_file(self, file_path: Path) -> List[Dict[str, Any]]:
        """
        Load messages from a JSON file.
        
        Args:
            file_path: Path to JSON file
            
        Returns:
            List of message dictionaries
        """
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                logger.info(f"Loaded {len(data)} messages from {file_path}")
                return data
        except Exception as e:
            logger.error(f"Error loading {file_path}: {str(e)}")
            return []
            
    def insert_messages(self, messages: List[Dict[str, Any]]) -> int:
        """
        Insert messages into PostgreSQL.
        
        Uses upsert (INSERT ... ON CONFLICT) to handle duplicates.
        
        Args:
            messages: List of message dictionaries
            
        Returns:
            Number of rows inserted/updated
        """
        if not messages:
            return 0
            
        insert_sql = """
        INSERT INTO raw.telegram_messages (
            message_id, channel_name, channel_username, message_date,
            message_text, has_media, media_type, image_path,
            views, forwards, replies, edit_date, raw_json
        ) VALUES %s
        ON CONFLICT (channel_name, message_id) 
        DO UPDATE SET
            message_text = EXCLUDED.message_text,
            views = EXCLUDED.views,
            forwards = EXCLUDED.forwards,
            replies = EXCLUDED.replies,
            edit_date = EXCLUDED.edit_date,
            raw_json = EXCLUDED.raw_json,
            scraped_at = CURRENT_TIMESTAMP
        """
        
        # Prepare data for bulk insert
        values = []
        for msg in messages:
            values.append((
                msg.get("message_id"),
                msg.get("channel_name"),
                msg.get("channel_username"),
                msg.get("message_date"),
                msg.get("message_text", ""),
                msg.get("has_media", False),
                msg.get("media_type"),
                msg.get("image_path"),
                msg.get("views", 0),
                msg.get("forwards", 0),
                msg.get("replies", 0),
                msg.get("edit_date"),
                Json(msg.get("raw_json", {}))
            ))
            
        try:
            with self.conn.cursor() as cur:
                execute_values(cur, insert_sql, values)
                self.conn.commit()
                logger.info(f"Inserted/updated {len(values)} messages")
                return len(values)
        except Exception as e:
            self.conn.rollback()
            logger.error(f"Error inserting messages: {str(e)}")
            raise
            
    def load_all_json_files(self, date_filter: Optional[str] = None) -> int:
        """
        Load all JSON files from the data lake.
        
        Args:
            date_filter: Optional date string (YYYY-MM-DD) to filter files
            
        Returns:
            Total number of rows loaded
        """
        total_loaded = 0
        
        if not MESSAGES_DIR.exists():
            logger.warning(f"Messages directory does not exist: {MESSAGES_DIR}")
            return 0
            
        # Find all date directories
        date_dirs = sorted(MESSAGES_DIR.iterdir()) if MESSAGES_DIR.exists() else []
        
        for date_dir in date_dirs:
            if not date_dir.is_dir():
                continue
                
            # Apply date filter if specified
            if date_filter and date_dir.name != date_filter:
                continue
                
            logger.info(f"Processing date directory: {date_dir.name}")
            
            # Process each JSON file in the directory
            for json_file in date_dir.glob("*.json"):
                messages = self.load_json_file(json_file)
                if messages:
                    loaded = self.insert_messages(messages)
                    total_loaded += loaded
                    
        return total_loaded
        
    def get_stats(self) -> Dict[str, Any]:
        """
        Get statistics about loaded data.
        
        Returns:
            Dictionary with stats
        """
        stats_sql = """
        SELECT 
            COUNT(*) as total_messages,
            COUNT(DISTINCT channel_name) as total_channels,
            MIN(message_date) as earliest_message,
            MAX(message_date) as latest_message,
            SUM(CASE WHEN has_media THEN 1 ELSE 0 END) as messages_with_media,
            AVG(views) as avg_views
        FROM raw.telegram_messages
        """
        
        channel_sql = """
        SELECT 
            channel_name,
            COUNT(*) as message_count,
            SUM(CASE WHEN has_media THEN 1 ELSE 0 END) as media_count,
            AVG(views) as avg_views
        FROM raw.telegram_messages
        GROUP BY channel_name
        ORDER BY message_count DESC
        """
        
        try:
            with self.conn.cursor() as cur:
                cur.execute(stats_sql)
                row = cur.fetchone()
                
                cur.execute(channel_sql)
                channels = cur.fetchall()
                
                return {
                    "total_messages": row[0],
                    "total_channels": row[1],
                    "earliest_message": str(row[2]) if row[2] else None,
                    "latest_message": str(row[3]) if row[3] else None,
                    "messages_with_media": row[4],
                    "avg_views": float(row[5]) if row[5] else 0,
                    "channels": [
                        {
                            "name": ch[0],
                            "message_count": ch[1],
                            "media_count": ch[2],
                            "avg_views": float(ch[3]) if ch[3] else 0
                        }
                        for ch in channels
                    ]
                }
        except Exception as e:
            logger.error(f"Error getting stats: {str(e)}")
            return {}


def main():
    """Main function to run the data loader."""
    logger.info("=" * 50)
    logger.info("Starting Data Loader")
    logger.info("=" * 50)
    
    loader = DataLoader(DB_CONFIG)
    
    try:
        loader.connect()
        loader.create_raw_schema()
        
        # Load all JSON files
        total = loader.load_all_json_files()
        logger.info(f"Total messages loaded: {total}")
        
        # Print statistics
        stats = loader.get_stats()
        if stats:
            logger.info("=" * 50)
            logger.info("Data Statistics:")
            logger.info(f"  Total messages: {stats.get('total_messages', 0)}")
            logger.info(f"  Total channels: {stats.get('total_channels', 0)}")
            logger.info(f"  Messages with media: {stats.get('messages_with_media', 0)}")
            logger.info(f"  Average views: {stats.get('avg_views', 0):.2f}")
            logger.info("=" * 50)
            
            for ch in stats.get('channels', []):
                logger.info(
                    f"  {ch['name']}: {ch['message_count']} messages, "
                    f"{ch['media_count']} with media"
                )
                
    finally:
        loader.disconnect()
        
    logger.info("=" * 50)
    logger.info("Data loading completed!")
    logger.info("=" * 50)


if __name__ == "__main__":
    main()

