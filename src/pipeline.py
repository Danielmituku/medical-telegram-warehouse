"""
Dagster Pipeline for Medical Telegram Warehouse

This module defines the complete data pipeline using Dagster for orchestration.
The pipeline includes:
1. Telegram data scraping
2. Loading raw data to PostgreSQL
3. dbt transformations
4. YOLO image enrichment
"""

import os
import subprocess
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any

from dagster import (
    asset,
    define_asset_job,
    AssetSelection,
    Definitions,
    ScheduleDefinition,
    AssetKey,
    Output,
    MetadataValue,
    AssetExecutionContext,
    Config,
    RunConfig,
    op,
    job,
    graph,
    In,
    Out,
    DagsterLogManager,
    schedule,
    sensor,
    RunRequest,
    SkipReason,
)
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Paths
PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
MESSAGES_DIR = RAW_DIR / "telegram_messages"
IMAGES_DIR = RAW_DIR / "images"
DBT_PROJECT_DIR = PROJECT_ROOT / "medical_warehouse"


# =============================================================================
# Configuration Classes
# =============================================================================

class ScraperConfig(Config):
    """Configuration for the scraper asset."""
    channels: List[str] = [
        "DoctorsET",
        "lobelia4cosmetics",
        "tikvahpharmacy",
        "yaboraboraET",
        "kenaboraET",
    ]
    message_limit: int = 500


class DBTConfig(Config):
    """Configuration for dbt operations."""
    target: str = "dev"
    full_refresh: bool = False


# =============================================================================
# Assets
# =============================================================================

@asset(
    group_name="extract",
    description="Scrape messages and images from Telegram channels",
    compute_kind="python"
)
def telegram_raw_data(context: AssetExecutionContext, config: ScraperConfig) -> Output[Dict[str, Any]]:
    """
    Scrape data from Telegram channels.
    
    This asset runs the Telegram scraper to extract messages and images
    from configured medical/pharmaceutical channels.
    """
    context.log.info("Starting Telegram scraper...")
    
    # Check if scraper can be run (credentials available)
    api_id = os.getenv("TELEGRAM_API_ID")
    api_hash = os.getenv("TELEGRAM_API_HASH")
    
    if not api_id or not api_hash:
        context.log.warning("Telegram credentials not configured. Skipping scrape.")
        return Output(
            value={"status": "skipped", "reason": "no_credentials"},
            metadata={
                "status": MetadataValue.text("skipped"),
                "channels": MetadataValue.json(config.channels)
            }
        )
    
    try:
        # Import and run scraper
        from src.scraper import TelegramScraper, CHANNELS
        import asyncio
        
        async def run_scraper():
            scraper = TelegramScraper(api_id, api_hash, os.getenv("TELEGRAM_PHONE"))
            total_messages = 0
            
            try:
                await scraper.connect()
                
                for channel in config.channels:
                    context.log.info(f"Scraping channel: {channel}")
                    messages = await scraper.scrape_channel(
                        channel_username=channel,
                        limit=config.message_limit
                    )
                    
                    if messages:
                        scraper.save_to_json(messages, channel)
                        total_messages += len(messages)
                        
            finally:
                await scraper.disconnect()
                
            return total_messages
        
        total = asyncio.run(run_scraper())
        
        context.log.info(f"Scraping complete. Total messages: {total}")
        
        return Output(
            value={
                "status": "success",
                "total_messages": total,
                "channels": config.channels
            },
            metadata={
                "total_messages": MetadataValue.int(total),
                "channels_scraped": MetadataValue.int(len(config.channels)),
                "timestamp": MetadataValue.text(datetime.now().isoformat())
            }
        )
        
    except Exception as e:
        context.log.error(f"Scraper failed: {str(e)}")
        raise


@asset(
    group_name="load",
    description="Load raw JSON data into PostgreSQL",
    compute_kind="python",
    deps=[telegram_raw_data]
)
def raw_postgres_data(context: AssetExecutionContext) -> Output[Dict[str, Any]]:
    """
    Load scraped data from JSON files into PostgreSQL.
    
    This asset reads JSON files from the data lake and loads them
    into the raw.telegram_messages table.
    """
    context.log.info("Starting data loader...")
    
    try:
        from src.loader import DataLoader, DB_CONFIG
        
        loader = DataLoader(DB_CONFIG)
        
        try:
            loader.connect()
            loader.create_raw_schema()
            
            # Load all JSON files
            total = loader.load_all_json_files()
            
            # Get statistics
            stats = loader.get_stats()
            
        finally:
            loader.disconnect()
            
        context.log.info(f"Loading complete. Total rows: {total}")
        
        return Output(
            value={
                "status": "success",
                "rows_loaded": total,
                "stats": stats
            },
            metadata={
                "rows_loaded": MetadataValue.int(total),
                "total_channels": MetadataValue.int(stats.get("total_channels", 0)),
                "messages_with_media": MetadataValue.int(stats.get("messages_with_media", 0))
            }
        )
        
    except Exception as e:
        context.log.error(f"Loader failed: {str(e)}")
        raise


@asset(
    group_name="transform",
    description="Run dbt transformations to build star schema",
    compute_kind="dbt",
    deps=[raw_postgres_data]
)
def dbt_transformations(context: AssetExecutionContext, config: DBTConfig) -> Output[Dict[str, Any]]:
    """
    Run dbt to transform raw data into dimensional model.
    
    This asset executes dbt run to build:
    - Staging models (stg_telegram_messages)
    - Dimension tables (dim_channels, dim_dates)
    - Fact tables (fct_messages)
    """
    context.log.info("Running dbt transformations...")
    
    try:
        # Build dbt command
        dbt_cmd = ["dbt", "run", "--target", config.target]
        
        if config.full_refresh:
            dbt_cmd.append("--full-refresh")
            
        # Run dbt
        result = subprocess.run(
            dbt_cmd,
            cwd=str(DBT_PROJECT_DIR),
            capture_output=True,
            text=True,
            env={**os.environ, "DBT_PROFILES_DIR": str(DBT_PROJECT_DIR)}
        )
        
        context.log.info(f"dbt stdout: {result.stdout}")
        
        if result.returncode != 0:
            context.log.error(f"dbt stderr: {result.stderr}")
            raise Exception(f"dbt run failed with return code {result.returncode}")
            
        # Run dbt tests
        context.log.info("Running dbt tests...")
        test_result = subprocess.run(
            ["dbt", "test", "--target", config.target],
            cwd=str(DBT_PROJECT_DIR),
            capture_output=True,
            text=True,
            env={**os.environ, "DBT_PROFILES_DIR": str(DBT_PROJECT_DIR)}
        )
        
        context.log.info(f"dbt test stdout: {test_result.stdout}")
        
        return Output(
            value={
                "status": "success",
                "dbt_run_output": result.stdout,
                "dbt_test_output": test_result.stdout
            },
            metadata={
                "dbt_run_success": MetadataValue.bool(result.returncode == 0),
                "dbt_test_success": MetadataValue.bool(test_result.returncode == 0),
                "target": MetadataValue.text(config.target)
            }
        )
        
    except Exception as e:
        context.log.error(f"dbt transformations failed: {str(e)}")
        raise


@asset(
    group_name="enrich",
    description="Run YOLO object detection on images",
    compute_kind="python",
    deps=[dbt_transformations]
)
def yolo_enrichment(context: AssetExecutionContext) -> Output[Dict[str, Any]]:
    """
    Run YOLO object detection on downloaded images.
    
    This asset:
    1. Scans for images in the data lake
    2. Runs YOLOv8 detection on each image
    3. Saves results to CSV
    4. Loads results to PostgreSQL
    """
    context.log.info("Starting YOLO enrichment...")
    
    try:
        from src.yolo_detect import YOLODetector, RESULTS_CSV
        from src.yolo_loader import YOLOLoader, DB_CONFIG
        
        # Run detection
        detector = YOLODetector()
        detector.load_model()
        
        results = detector.process_all_channels()
        
        if results:
            detector.save_results_to_csv(results)
            stats = detector.get_category_statistics(results)
            
            # Load to PostgreSQL
            loader = YOLOLoader(DB_CONFIG)
            try:
                loader.connect()
                loader.create_table()
                detections = loader.load_csv(RESULTS_CSV)
                loader.insert_detections(detections)
            finally:
                loader.disconnect()
                
            context.log.info(f"YOLO enrichment complete. Processed {stats.get('total_images', 0)} images")
            
            return Output(
                value={
                    "status": "success",
                    "total_images": stats.get("total_images", 0),
                    "category_distribution": stats.get("category_distribution", {})
                },
                metadata={
                    "total_images": MetadataValue.int(stats.get("total_images", 0)),
                    "categories": MetadataValue.json(stats.get("category_distribution", {}))
                }
            )
        else:
            context.log.warning("No images found to process")
            return Output(
                value={"status": "no_images"},
                metadata={"total_images": MetadataValue.int(0)}
            )
            
    except Exception as e:
        context.log.error(f"YOLO enrichment failed: {str(e)}")
        raise


@asset(
    group_name="enrich",
    description="Run dbt to create image detection fact table",
    compute_kind="dbt",
    deps=[yolo_enrichment]
)
def dbt_image_detections(context: AssetExecutionContext, config: DBTConfig) -> Output[Dict[str, Any]]:
    """
    Run dbt to create fct_image_detections model.
    
    This asset runs dbt to transform YOLO detection results
    and join them with the message facts.
    """
    context.log.info("Running dbt for image detections model...")
    
    try:
        result = subprocess.run(
            ["dbt", "run", "--select", "fct_image_detections", "--target", config.target],
            cwd=str(DBT_PROJECT_DIR),
            capture_output=True,
            text=True,
            env={**os.environ, "DBT_PROFILES_DIR": str(DBT_PROJECT_DIR)}
        )
        
        context.log.info(f"dbt output: {result.stdout}")
        
        if result.returncode != 0:
            context.log.error(f"dbt stderr: {result.stderr}")
            raise Exception(f"dbt run failed with return code {result.returncode}")
            
        return Output(
            value={"status": "success"},
            metadata={
                "success": MetadataValue.bool(True),
                "model": MetadataValue.text("fct_image_detections")
            }
        )
        
    except Exception as e:
        context.log.error(f"dbt image detections failed: {str(e)}")
        raise


# =============================================================================
# Jobs and Schedules
# =============================================================================

# Full pipeline job
full_pipeline_job = define_asset_job(
    name="full_pipeline",
    description="Run the complete data pipeline from scraping to enrichment",
    selection=AssetSelection.all()
)

# Transformation only job (for when data is already scraped)
transform_job = define_asset_job(
    name="transform_only",
    description="Run only dbt transformations (skip scraping)",
    selection=AssetSelection.groups("transform", "enrich")
)

# Daily schedule
daily_schedule = ScheduleDefinition(
    job=full_pipeline_job,
    cron_schedule="0 2 * * *",  # Run at 2 AM daily
    execution_timezone="Africa/Addis_Ababa",
)


# =============================================================================
# Dagster Definitions
# =============================================================================

defs = Definitions(
    assets=[
        telegram_raw_data,
        raw_postgres_data,
        dbt_transformations,
        yolo_enrichment,
        dbt_image_detections,
    ],
    jobs=[full_pipeline_job, transform_job],
    schedules=[daily_schedule],
)

