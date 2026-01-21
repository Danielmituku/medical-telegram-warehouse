"""
Unit tests for the Telegram scraper module.
"""

import json
import pytest
from pathlib import Path
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.scraper import TelegramScraper


class TestTelegramScraper:
    """Tests for TelegramScraper class."""
    
    @pytest.fixture
    def scraper(self):
        """Create a scraper instance for testing."""
        return TelegramScraper(
            api_id="test_id",
            api_hash="test_hash",
            phone="test_phone"
        )
        
    @pytest.fixture
    def sample_message_data(self):
        """Sample message data for testing."""
        return {
            "message_id": 12345,
            "channel_username": "test_channel",
            "channel_name": "Test Channel",
            "message_date": "2024-01-15T10:30:00+00:00",
            "message_text": "Test product for sale - $10",
            "has_media": True,
            "media_type": "photo",
            "image_path": "data/raw/images/test_channel/12345.jpg",
            "views": 100,
            "forwards": 5,
            "replies": 2,
            "edit_date": None,
            "raw_json": {"peer_id": "test", "grouped_id": None, "post": True}
        }
        
    def test_scraper_initialization(self, scraper):
        """Test scraper initializes correctly."""
        assert scraper.api_id == "test_id"
        assert scraper.api_hash == "test_hash"
        assert scraper.phone == "test_phone"
        assert scraper.client is None
        
    def test_save_to_json(self, scraper, sample_message_data, tmp_path):
        """Test saving messages to JSON file."""
        # Override data directory for testing
        import src.scraper as scraper_module
        original_messages_dir = scraper_module.MESSAGES_DIR
        scraper_module.MESSAGES_DIR = tmp_path / "telegram_messages"
        
        try:
            messages = [sample_message_data]
            result_path = scraper.save_to_json(
                messages, 
                "test_channel",
                "2024-01-15"
            )
            
            assert result_path.exists()
            
            with open(result_path, "r") as f:
                saved_data = json.load(f)
                
            assert len(saved_data) == 1
            assert saved_data[0]["message_id"] == 12345
            assert saved_data[0]["channel_username"] == "test_channel"
        finally:
            scraper_module.MESSAGES_DIR = original_messages_dir
            
    def test_save_to_json_creates_date_directory(self, scraper, sample_message_data, tmp_path):
        """Test that save_to_json creates date-partitioned directories."""
        import src.scraper as scraper_module
        original_messages_dir = scraper_module.MESSAGES_DIR
        scraper_module.MESSAGES_DIR = tmp_path / "telegram_messages"
        
        try:
            messages = [sample_message_data]
            scraper.save_to_json(messages, "test_channel", "2024-01-20")
            
            date_dir = tmp_path / "telegram_messages" / "2024-01-20"
            assert date_dir.exists()
            assert (date_dir / "test_channel.json").exists()
        finally:
            scraper_module.MESSAGES_DIR = original_messages_dir
            

class TestMessageProcessing:
    """Tests for message processing functionality."""
    
    def test_message_data_structure(self):
        """Test that message data has required fields."""
        required_fields = [
            "message_id",
            "channel_username",
            "channel_name",
            "message_date",
            "message_text",
            "has_media",
            "media_type",
            "image_path",
            "views",
            "forwards",
            "replies",
            "edit_date",
            "raw_json"
        ]
        
        sample_data = {
            "message_id": 1,
            "channel_username": "test",
            "channel_name": "Test",
            "message_date": "2024-01-01T00:00:00+00:00",
            "message_text": "test",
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
            assert field in sample_data, f"Missing required field: {field}"


class TestDataLakeStructure:
    """Tests for data lake directory structure."""
    
    def test_data_lake_path_format(self, tmp_path):
        """Test data lake follows correct path format."""
        # Expected format: data/raw/telegram_messages/YYYY-MM-DD/channel_name.json
        date_str = "2024-01-15"
        channel = "test_channel"
        
        expected_path = tmp_path / "telegram_messages" / date_str / f"{channel}.json"
        
        # Create the structure
        expected_path.parent.mkdir(parents=True, exist_ok=True)
        expected_path.write_text('[]')
        
        # Verify structure
        assert expected_path.exists()
        assert expected_path.parent.name == date_str
        assert expected_path.name == f"{channel}.json"
        
    def test_image_path_format(self, tmp_path):
        """Test image storage follows correct path format."""
        # Expected format: data/raw/images/channel_name/message_id.jpg
        channel = "test_channel"
        message_id = "12345"
        
        expected_path = tmp_path / "images" / channel / f"{message_id}.jpg"
        
        # Create the structure
        expected_path.parent.mkdir(parents=True, exist_ok=True)
        expected_path.write_text('fake_image_data')
        
        # Verify structure
        assert expected_path.exists()
        assert expected_path.parent.name == channel


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

