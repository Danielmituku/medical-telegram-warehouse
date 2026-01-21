"""
Unit tests for YOLO detection module.
"""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.yolo_detect import YOLODetector


class TestYOLODetector:
    """Tests for YOLODetector class."""
    
    @pytest.fixture
    def detector(self):
        """Create a detector instance for testing."""
        return YOLODetector(model_name="yolov8n.pt")
        
    def test_detector_initialization(self, detector):
        """Test detector initializes correctly."""
        assert detector.model_name == "yolov8n.pt"
        assert detector.model is None
        assert detector.class_names == {}
        
    def test_categorize_image_promotional(self, detector):
        """Test image categorization - promotional."""
        detections = [
            {"class_name": "person", "confidence": 0.9},
            {"class_name": "bottle", "confidence": 0.8}
        ]
        
        category = detector.categorize_image(detections)
        assert category == "promotional"
        
    def test_categorize_image_product_display(self, detector):
        """Test image categorization - product display."""
        detections = [
            {"class_name": "bottle", "confidence": 0.9},
            {"class_name": "cup", "confidence": 0.7}
        ]
        
        category = detector.categorize_image(detections)
        assert category == "product_display"
        
    def test_categorize_image_lifestyle(self, detector):
        """Test image categorization - lifestyle."""
        detections = [
            {"class_name": "person", "confidence": 0.9},
            {"class_name": "chair", "confidence": 0.7}
        ]
        
        category = detector.categorize_image(detections)
        assert category == "lifestyle"
        
    def test_categorize_image_other(self, detector):
        """Test image categorization - other."""
        detections = [
            {"class_name": "car", "confidence": 0.9},
            {"class_name": "dog", "confidence": 0.7}
        ]
        
        category = detector.categorize_image(detections)
        assert category == "other"
        
    def test_categorize_image_empty(self, detector):
        """Test image categorization with no detections."""
        category = detector.categorize_image([])
        assert category == "other"
        

class TestCategoryStatistics:
    """Tests for statistics calculation."""
    
    @pytest.fixture
    def detector(self):
        """Create a detector instance."""
        return YOLODetector()
        
    @pytest.fixture
    def sample_results(self):
        """Sample detection results."""
        return [
            {
                "message_id": "1",
                "channel_name": "channel_a",
                "image_category": "promotional",
                "detected_class": "person"
            },
            {
                "message_id": "1",
                "channel_name": "channel_a",
                "image_category": "promotional",
                "detected_class": "bottle"
            },
            {
                "message_id": "2",
                "channel_name": "channel_a",
                "image_category": "product_display",
                "detected_class": "bottle"
            },
            {
                "message_id": "3",
                "channel_name": "channel_b",
                "image_category": "lifestyle",
                "detected_class": "person"
            }
        ]
        
    def test_get_category_statistics(self, detector, sample_results):
        """Test statistics calculation."""
        stats = detector.get_category_statistics(sample_results)
        
        assert stats["total_images"] == 3
        assert stats["category_distribution"]["promotional"] == 1
        assert stats["category_distribution"]["product_display"] == 1
        assert stats["category_distribution"]["lifestyle"] == 1
        
    def test_get_category_statistics_empty(self, detector):
        """Test statistics with no results."""
        stats = detector.get_category_statistics([])
        assert stats == {}


class TestImageCategoryRules:
    """Tests for image categorization business rules."""
    
    def test_promotional_requires_person_and_product(self):
        """Promotional images must have both person and product."""
        detector = YOLODetector()
        
        # Person + bottle = promotional
        result = detector.categorize_image([
            {"class_name": "person", "confidence": 0.9},
            {"class_name": "bottle", "confidence": 0.8}
        ])
        assert result == "promotional"
        
        # Person + cup = promotional
        result = detector.categorize_image([
            {"class_name": "person", "confidence": 0.9},
            {"class_name": "cup", "confidence": 0.8}
        ])
        assert result == "promotional"
        
    def test_product_display_no_person(self):
        """Product display should not have person."""
        detector = YOLODetector()
        
        # Just bottle = product_display
        result = detector.categorize_image([
            {"class_name": "bottle", "confidence": 0.9}
        ])
        assert result == "product_display"
        
    def test_lifestyle_person_no_product(self):
        """Lifestyle has person but no product."""
        detector = YOLODetector()
        
        # Just person = lifestyle
        result = detector.categorize_image([
            {"class_name": "person", "confidence": 0.9}
        ])
        assert result == "lifestyle"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

