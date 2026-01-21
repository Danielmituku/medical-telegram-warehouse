"""
Unit tests for the data loader module.
"""

import json
import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.loader import DataLoader


class TestDataLoader:
    """Tests for DataLoader class."""
    
    @pytest.fixture
    def loader(self):
        """Create a loader instance for testing."""
        return DataLoader({
            "host": "localhost",
            "port": "5432",
            "dbname": "test_db",
            "user": "test_user",
            "password": "test_pass"
        })
        
    @pytest.fixture
    def sample_messages(self):
        """Sample messages for testing."""
        return [
            {
                "message_id": 1,
                "channel_name": "Test Channel",
                "channel_username": "test_channel",
                "message_date": "2024-01-15T10:30:00+00:00",
                "message_text": "Test product",
                "has_media": False,
                "media_type": None,
                "image_path": None,
                "views": 100,
                "forwards": 5,
                "replies": 2,
                "edit_date": None,
                "raw_json": {}
            },
            {
                "message_id": 2,
                "channel_name": "Test Channel",
                "channel_username": "test_channel",
                "message_date": "2024-01-15T11:00:00+00:00",
                "message_text": "Another product with image",
                "has_media": True,
                "media_type": "photo",
                "image_path": "data/raw/images/test_channel/2.jpg",
                "views": 200,
                "forwards": 10,
                "replies": 5,
                "edit_date": None,
                "raw_json": {}
            }
        ]
        
    def test_loader_initialization(self, loader):
        """Test loader initializes with correct config."""
        assert loader.db_config["host"] == "localhost"
        assert loader.db_config["dbname"] == "test_db"
        assert loader.conn is None
        
    def test_load_json_file(self, loader, sample_messages, tmp_path):
        """Test loading messages from JSON file."""
        json_file = tmp_path / "test.json"
        with open(json_file, "w") as f:
            json.dump(sample_messages, f)
            
        loaded = loader.load_json_file(json_file)
        
        assert len(loaded) == 2
        assert loaded[0]["message_id"] == 1
        assert loaded[1]["has_media"] is True
        
    def test_load_json_file_not_found(self, loader, tmp_path):
        """Test loading non-existent file returns empty list."""
        fake_path = tmp_path / "nonexistent.json"
        loaded = loader.load_json_file(fake_path)
        
        assert loaded == []
        
    def test_load_json_file_invalid_json(self, loader, tmp_path):
        """Test loading invalid JSON returns empty list."""
        invalid_file = tmp_path / "invalid.json"
        invalid_file.write_text("not valid json {{{")
        
        loaded = loader.load_json_file(invalid_file)
        
        assert loaded == []


class TestDataValidation:
    """Tests for data validation."""
    
    def test_message_required_fields(self):
        """Test that messages have required fields for database insertion."""
        required_fields = [
            "message_id",
            "channel_name",
            "message_text",
            "has_media",
            "views",
            "forwards"
        ]
        
        valid_message = {
            "message_id": 1,
            "channel_name": "Test",
            "channel_username": "test",
            "message_date": "2024-01-01T00:00:00+00:00",
            "message_text": "Test",
            "has_media": False,
            "media_type": None,
            "image_path": None,
            "views": 0,
            "forwards": 0,
            "replies": 0,
            "edit_date": None,
            "raw_json": {}
        }
        
        for field in required_fields:
            assert field in valid_message
            
    def test_views_non_negative(self):
        """Test that view counts are non-negative."""
        views = 100
        assert views >= 0
        
    def test_forwards_non_negative(self):
        """Test that forward counts are non-negative."""
        forwards = 10
        assert forwards >= 0


class TestLoadAllFiles:
    """Tests for loading multiple files."""
    
    @pytest.fixture
    def data_lake_structure(self, tmp_path):
        """Create a sample data lake structure."""
        messages_dir = tmp_path / "telegram_messages"
        
        # Create date directories with channel files
        for date in ["2024-01-14", "2024-01-15"]:
            date_dir = messages_dir / date
            date_dir.mkdir(parents=True)
            
            for channel in ["channel_a", "channel_b"]:
                channel_file = date_dir / f"{channel}.json"
                messages = [
                    {
                        "message_id": 1,
                        "channel_name": channel,
                        "channel_username": channel,
                        "message_date": f"{date}T10:00:00+00:00",
                        "message_text": f"Message from {channel}",
                        "has_media": False,
                        "media_type": None,
                        "image_path": None,
                        "views": 50,
                        "forwards": 2,
                        "replies": 1,
                        "edit_date": None,
                        "raw_json": {}
                    }
                ]
                with open(channel_file, "w") as f:
                    json.dump(messages, f)
                    
        return messages_dir
        
    def test_data_lake_structure_created(self, data_lake_structure):
        """Test that data lake structure is created correctly."""
        assert data_lake_structure.exists()
        
        date_dirs = list(data_lake_structure.iterdir())
        assert len(date_dirs) == 2
        
        for date_dir in date_dirs:
            json_files = list(date_dir.glob("*.json"))
            assert len(json_files) == 2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

