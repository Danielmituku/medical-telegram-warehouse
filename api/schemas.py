"""
Pydantic schemas for API request/response validation.
"""

from datetime import datetime, date
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


# =============================================================================
# Base Schemas
# =============================================================================

class HealthCheck(BaseModel):
    """Health check response schema."""
    status: str = Field(..., description="API status")
    database: str = Field(..., description="Database connection status")
    timestamp: datetime = Field(default_factory=datetime.now)


# =============================================================================
# Channel Schemas
# =============================================================================

class ChannelBase(BaseModel):
    """Base channel schema."""
    channel_name: str = Field(..., description="Name of the Telegram channel")
    channel_username: Optional[str] = Field(None, description="Channel username")
    channel_type: str = Field(..., description="Type of channel")


class ChannelStats(ChannelBase):
    """Channel statistics schema."""
    total_posts: int = Field(..., description="Total number of posts")
    avg_views: float = Field(..., description="Average views per post")
    total_images: int = Field(..., description="Total posts with images")
    image_percentage: float = Field(..., description="Percentage of posts with images")
    first_post_date: Optional[date] = Field(None, description="Date of first post")
    last_post_date: Optional[date] = Field(None, description="Date of last post")
    
    class Config:
        from_attributes = True


class ChannelActivity(BaseModel):
    """Channel activity response schema."""
    channel_name: str
    channel_type: str
    total_posts: int
    total_views: int
    total_forwards: int
    avg_views_per_post: float
    avg_forwards_per_post: float
    posts_with_media: int
    posts_with_images: int
    daily_activity: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Daily posting activity"
    )
    hourly_distribution: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Posts by hour of day"
    )


# =============================================================================
# Message Schemas
# =============================================================================

class MessageBase(BaseModel):
    """Base message schema."""
    message_id: int = Field(..., description="Telegram message ID")
    channel_name: str = Field(..., description="Channel name")
    message_date: Optional[datetime] = Field(None, description="Message timestamp")
    message_text: Optional[str] = Field(None, description="Message content")


class MessageDetail(MessageBase):
    """Detailed message schema."""
    message_length: int = Field(0, description="Character count")
    view_count: int = Field(0, description="Number of views")
    forward_count: int = Field(0, description="Number of forwards")
    reply_count: int = Field(0, description="Number of replies")
    has_media: bool = Field(False, description="Has media attached")
    has_image: bool = Field(False, description="Has image attached")
    
    class Config:
        from_attributes = True


class MessageSearchResult(BaseModel):
    """Message search result schema."""
    total_results: int = Field(..., description="Total matching results")
    query: str = Field(..., description="Search query")
    messages: List[MessageDetail] = Field(
        default_factory=list,
        description="Matching messages"
    )


# =============================================================================
# Product Schemas
# =============================================================================

class ProductMention(BaseModel):
    """Product mention schema."""
    term: str = Field(..., description="Product term or keyword")
    mention_count: int = Field(..., description="Number of mentions")
    channels: int = Field(..., description="Number of channels mentioning")
    avg_views: float = Field(..., description="Average views on posts with this term")


class TopProductsResponse(BaseModel):
    """Top products endpoint response."""
    total_products: int = Field(..., description="Total unique products found")
    products: List[ProductMention] = Field(
        default_factory=list,
        description="Top mentioned products"
    )


# =============================================================================
# Visual Content Schemas
# =============================================================================

class ImageCategoryStats(BaseModel):
    """Image category statistics."""
    category: str = Field(..., description="Image category")
    count: int = Field(..., description="Number of images")
    percentage: float = Field(..., description="Percentage of total")
    avg_views: float = Field(..., description="Average views")


class ChannelVisualStats(BaseModel):
    """Channel visual content statistics."""
    channel_name: str
    total_images: int
    image_percentage: float
    category_breakdown: List[ImageCategoryStats]


class VisualContentResponse(BaseModel):
    """Visual content endpoint response."""
    total_images: int = Field(..., description="Total images analyzed")
    total_messages_with_images: int = Field(..., description="Messages with images")
    category_distribution: List[ImageCategoryStats] = Field(
        default_factory=list,
        description="Distribution by category"
    )
    channel_stats: List[ChannelVisualStats] = Field(
        default_factory=list,
        description="Stats by channel"
    )
    promotional_vs_views: Dict[str, float] = Field(
        default_factory=dict,
        description="Average views by image category"
    )


# =============================================================================
# Pagination Schemas
# =============================================================================

class PaginationParams(BaseModel):
    """Pagination parameters."""
    limit: int = Field(default=20, ge=1, le=100, description="Results per page")
    offset: int = Field(default=0, ge=0, description="Results to skip")


class PaginatedResponse(BaseModel):
    """Generic paginated response."""
    total: int = Field(..., description="Total results")
    limit: int = Field(..., description="Results per page")
    offset: int = Field(..., description="Results skipped")
    has_more: bool = Field(..., description="More results available")

