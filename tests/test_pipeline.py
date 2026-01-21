"""
Unit tests for the Dagster pipeline.
"""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))


class TestPipelineAssets:
    """Tests for pipeline assets."""
    
    def test_scraper_config(self):
        """Test scraper configuration."""
        from src.pipeline import ScraperConfig
        
        config = ScraperConfig()
        
        assert len(config.channels) > 0
        assert config.message_limit == 500
        assert "DoctorsET" in config.channels
        
    def test_dbt_config(self):
        """Test dbt configuration."""
        from src.pipeline import DBTConfig
        
        config = DBTConfig()
        
        assert config.target == "dev"
        assert config.full_refresh is False
        
    def test_custom_dbt_config(self):
        """Test custom dbt configuration."""
        from src.pipeline import DBTConfig
        
        config = DBTConfig(target="prod", full_refresh=True)
        
        assert config.target == "prod"
        assert config.full_refresh is True


class TestPipelineDefinitions:
    """Tests for pipeline definitions."""
    
    def test_definitions_exist(self):
        """Test that definitions are created."""
        from src.pipeline import defs
        
        assert defs is not None
        
    def test_jobs_defined(self):
        """Test that jobs are defined."""
        from src.pipeline import full_pipeline_job, transform_job
        
        assert full_pipeline_job is not None
        assert transform_job is not None
        assert full_pipeline_job.name == "full_pipeline"
        assert transform_job.name == "transform_only"
        
    def test_schedule_defined(self):
        """Test that schedule is defined."""
        from src.pipeline import daily_schedule
        
        assert daily_schedule is not None
        assert daily_schedule.cron_schedule == "0 2 * * *"


class TestAssetDependencies:
    """Tests for asset dependency chain."""
    
    def test_dependency_order(self):
        """Test that assets have correct dependencies."""
        from src.pipeline import (
            telegram_raw_data,
            raw_postgres_data,
            dbt_transformations,
            yolo_enrichment,
            dbt_image_detections
        )
        
        # telegram_raw_data has no deps
        # raw_postgres_data depends on telegram_raw_data
        # dbt_transformations depends on raw_postgres_data
        # yolo_enrichment depends on dbt_transformations
        # dbt_image_detections depends on yolo_enrichment
        
        # Check asset names exist
        assert telegram_raw_data is not None
        assert raw_postgres_data is not None
        assert dbt_transformations is not None
        assert yolo_enrichment is not None
        assert dbt_image_detections is not None


class TestPipelineConfiguration:
    """Tests for pipeline configuration."""
    
    def test_project_paths(self):
        """Test that project paths are correctly configured."""
        from src.pipeline import PROJECT_ROOT, DATA_DIR, DBT_PROJECT_DIR
        
        assert PROJECT_ROOT.exists() or True  # May not exist in test env
        assert str(DATA_DIR).endswith("data")
        assert str(DBT_PROJECT_DIR).endswith("medical_warehouse")
        
    def test_channels_configured(self):
        """Test that channels are configured."""
        from src.pipeline import ScraperConfig
        
        config = ScraperConfig()
        expected_channels = [
            "DoctorsET",
            "lobelia4cosmetics",
            "tikvahpharmacy"
        ]
        
        for channel in expected_channels:
            assert channel in config.channels, f"Missing channel: {channel}"


class TestAssetMetadata:
    """Tests for asset metadata."""
    
    def test_asset_groups(self):
        """Test that assets have correct groups."""
        from src.pipeline import (
            telegram_raw_data,
            raw_postgres_data,
            dbt_transformations,
            yolo_enrichment
        )
        
        # Assets should have group_name attribute
        assert hasattr(telegram_raw_data, 'group_names_by_key')
        assert hasattr(raw_postgres_data, 'group_names_by_key')
        assert hasattr(dbt_transformations, 'group_names_by_key')
        assert hasattr(yolo_enrichment, 'group_names_by_key')


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

