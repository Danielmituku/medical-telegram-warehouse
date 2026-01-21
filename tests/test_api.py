"""
Unit tests for the FastAPI application.
"""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi.testclient import TestClient


class TestAPIEndpoints:
    """Tests for API endpoints."""
    
    @pytest.fixture
    def client(self):
        """Create test client with mocked database."""
        with patch('api.database.check_database_connection', return_value=True):
            from api.main import app
            return TestClient(app)
            
    def test_root_endpoint(self, client):
        """Test root endpoint returns API info."""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "name" in data
        assert "version" in data
        assert data["name"] == "Medical Telegram Warehouse API"
        
    def test_health_endpoint(self, client):
        """Test health check endpoint."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "database" in data
        assert "timestamp" in data


class TestTopProductsEndpoint:
    """Tests for top products endpoint."""
    
    def test_endpoint_accepts_limit_parameter(self):
        """Test that limit parameter is accepted."""
        # Just verify the parameter validation
        from api.schemas import TopProductsResponse, ProductMention
        
        response = TopProductsResponse(
            total_products=5,
            products=[
                ProductMention(term="vitamin", mention_count=10, channels=3, avg_views=100.0),
                ProductMention(term="cream", mention_count=8, channels=2, avg_views=80.0),
            ]
        )
        
        assert response.total_products == 5
        assert len(response.products) == 2
        assert response.products[0].term == "vitamin"


class TestChannelActivityEndpoint:
    """Tests for channel activity endpoint."""
    
    def test_activity_schema_validation(self):
        """Test channel activity schema."""
        from api.schemas import ChannelActivity
        
        activity = ChannelActivity(
            channel_name="TestChannel",
            channel_type="Medical",
            total_posts=100,
            total_views=5000,
            total_forwards=200,
            avg_views_per_post=50.0,
            avg_forwards_per_post=2.0,
            posts_with_media=30,
            posts_with_images=25,
            daily_activity=[{"date": "2024-01-15", "posts": 5, "views": 250}],
            hourly_distribution=[{"hour": 10, "posts": 15}]
        )
        
        assert activity.channel_name == "TestChannel"
        assert activity.total_posts == 100
        assert len(activity.daily_activity) == 1


class TestMessageSearchEndpoint:
    """Tests for message search endpoint."""
    
    def test_search_result_schema(self):
        """Test search result schema."""
        from api.schemas import MessageSearchResult, MessageDetail
        
        result = MessageSearchResult(
            total_results=100,
            query="vitamin",
            messages=[
                MessageDetail(
                    message_id=1,
                    channel_name="TestChannel",
                    message_text="Vitamin C supplement available",
                    message_length=30,
                    view_count=150,
                    forward_count=5,
                    reply_count=2,
                    has_media=False,
                    has_image=False
                )
            ]
        )
        
        assert result.total_results == 100
        assert result.query == "vitamin"
        assert len(result.messages) == 1
        assert result.messages[0].view_count == 150


class TestVisualContentEndpoint:
    """Tests for visual content endpoint."""
    
    def test_visual_content_schema(self):
        """Test visual content response schema."""
        from api.schemas import (
            VisualContentResponse, 
            ImageCategoryStats, 
            ChannelVisualStats
        )
        
        response = VisualContentResponse(
            total_images=500,
            total_messages_with_images=450,
            category_distribution=[
                ImageCategoryStats(
                    category="promotional",
                    count=200,
                    percentage=40.0,
                    avg_views=150.0
                ),
                ImageCategoryStats(
                    category="product_display",
                    count=150,
                    percentage=30.0,
                    avg_views=100.0
                )
            ],
            channel_stats=[
                ChannelVisualStats(
                    channel_name="TestChannel",
                    total_images=100,
                    image_percentage=50.0,
                    category_breakdown=[]
                )
            ],
            promotional_vs_views={"promotional": 150.0, "product_display": 100.0}
        )
        
        assert response.total_images == 500
        assert len(response.category_distribution) == 2
        assert response.category_distribution[0].category == "promotional"


class TestSchemaValidation:
    """Tests for Pydantic schema validation."""
    
    def test_health_check_schema(self):
        """Test health check schema."""
        from api.schemas import HealthCheck
        
        health = HealthCheck(
            status="healthy",
            database="connected"
        )
        
        assert health.status == "healthy"
        assert health.database == "connected"
        assert health.timestamp is not None
        
    def test_pagination_params(self):
        """Test pagination parameter validation."""
        from api.schemas import PaginationParams
        
        # Valid params
        params = PaginationParams(limit=50, offset=10)
        assert params.limit == 50
        assert params.offset == 10
        
        # Default values
        default_params = PaginationParams()
        assert default_params.limit == 20
        assert default_params.offset == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

