"""
FastAPI Application for Medical Telegram Warehouse

This module provides REST API endpoints for querying the data warehouse
and retrieving analytical insights.
"""

import os
import re
from datetime import datetime
from typing import List, Optional
from collections import Counter

from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from api.database import get_db, check_database_connection
from api.schemas import (
    HealthCheck,
    ChannelStats,
    ChannelActivity,
    MessageDetail,
    MessageSearchResult,
    TopProductsResponse,
    ProductMention,
    VisualContentResponse,
    ImageCategoryStats,
    ChannelVisualStats,
)

# =============================================================================
# Application Setup
# =============================================================================

app = FastAPI(
    title="Medical Telegram Warehouse API",
    description="""
    REST API for accessing analytical insights from Ethiopian medical business
    Telegram channels.
    
    ## Features
    
    * **Top Products**: Find most frequently mentioned medical products
    * **Channel Activity**: Analyze posting patterns and engagement
    * **Message Search**: Search messages by keyword
    * **Visual Content**: Statistics about image usage and categories
    
    ## Data Sources
    
    Data is scraped from public Telegram channels including:
    - DoctorsET (CheMed)
    - Lobelia Cosmetics
    - Tikvah Pharma
    - And more...
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =============================================================================
# Health Check Endpoints
# =============================================================================

@app.get("/", tags=["Health"])
async def root():
    """Root endpoint with API information."""
    return {
        "name": "Medical Telegram Warehouse API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }


@app.get("/health", response_model=HealthCheck, tags=["Health"])
async def health_check():
    """
    Check API and database health status.
    """
    db_status = "connected" if check_database_connection() else "disconnected"
    return HealthCheck(
        status="healthy" if db_status == "connected" else "unhealthy",
        database=db_status,
        timestamp=datetime.now()
    )


# =============================================================================
# Endpoint 1: Top Products
# =============================================================================

@app.get(
    "/api/reports/top-products",
    response_model=TopProductsResponse,
    tags=["Reports"],
    summary="Get most frequently mentioned products"
)
async def get_top_products(
    limit: int = Query(default=10, ge=1, le=100, description="Number of products to return"),
    db: Session = Depends(get_db)
):
    """
    Returns the most frequently mentioned terms/products across all channels.
    
    This endpoint analyzes message text to find common product-related terms
    including drug names, medical products, and health-related keywords.
    """
    try:
        # Query all messages
        query = text("""
            SELECT 
                message_text,
                channel_name,
                view_count
            FROM marts.fct_messages
            WHERE message_text IS NOT NULL 
              AND message_text != ''
        """)
        
        result = db.execute(query)
        messages = result.fetchall()
        
        if not messages:
            return TopProductsResponse(total_products=0, products=[])
        
        # Common medical/product terms to look for
        # This is a simplified approach - in production, you'd use NLP
        medical_keywords = [
            'vitamin', 'cream', 'lotion', 'serum', 'oil', 'soap', 'shampoo',
            'tablet', 'capsule', 'syrup', 'injection', 'medicine', 'drug',
            'paracetamol', 'amoxicillin', 'antibiotic', 'pain', 'relief',
            'skin', 'hair', 'face', 'body', 'health', 'supplement',
            'organic', 'natural', 'herbal', 'moisturizer', 'sunscreen',
            'pharmaceutical', 'cosmetic', 'beauty', 'treatment'
        ]
        
        # Count term occurrences
        term_data = {}
        
        for msg in messages:
            text_lower = msg.message_text.lower() if msg.message_text else ""
            channel = msg.channel_name
            views = msg.view_count or 0
            
            for term in medical_keywords:
                if term in text_lower:
                    if term not in term_data:
                        term_data[term] = {
                            'count': 0,
                            'channels': set(),
                            'total_views': 0
                        }
                    term_data[term]['count'] += 1
                    term_data[term]['channels'].add(channel)
                    term_data[term]['total_views'] += views
        
        # Sort by count and get top N
        sorted_terms = sorted(
            term_data.items(),
            key=lambda x: x[1]['count'],
            reverse=True
        )[:limit]
        
        products = [
            ProductMention(
                term=term,
                mention_count=data['count'],
                channels=len(data['channels']),
                avg_views=round(data['total_views'] / data['count'], 2) if data['count'] > 0 else 0
            )
            for term, data in sorted_terms
        ]
        
        return TopProductsResponse(
            total_products=len(term_data),
            products=products
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")


# =============================================================================
# Endpoint 2: Channel Activity
# =============================================================================

@app.get(
    "/api/channels/{channel_name}/activity",
    response_model=ChannelActivity,
    tags=["Channels"],
    summary="Get channel posting activity and trends"
)
async def get_channel_activity(
    channel_name: str,
    db: Session = Depends(get_db)
):
    """
    Returns posting activity and trends for a specific channel.
    
    Includes:
    - Total posts, views, and forwards
    - Average engagement metrics
    - Daily posting activity
    - Hourly distribution of posts
    """
    try:
        # Get channel basic stats
        stats_query = text("""
            SELECT 
                channel_name,
                channel_type,
                total_posts,
                avg_views,
                total_images
            FROM marts.dim_channels
            WHERE channel_name ILIKE :channel_name
               OR channel_username ILIKE :channel_name
            LIMIT 1
        """)
        
        result = db.execute(stats_query, {"channel_name": f"%{channel_name}%"})
        channel = result.fetchone()
        
        if not channel:
            raise HTTPException(status_code=404, detail=f"Channel '{channel_name}' not found")
        
        # Get message aggregates
        agg_query = text("""
            SELECT 
                COUNT(*) as total_posts,
                COALESCE(SUM(view_count), 0) as total_views,
                COALESCE(SUM(forward_count), 0) as total_forwards,
                COALESCE(AVG(view_count), 0) as avg_views,
                COALESCE(AVG(forward_count), 0) as avg_forwards,
                SUM(CASE WHEN has_media THEN 1 ELSE 0 END) as posts_with_media,
                SUM(CASE WHEN has_image THEN 1 ELSE 0 END) as posts_with_images
            FROM marts.fct_messages
            WHERE channel_name ILIKE :channel_name
        """)
        
        agg_result = db.execute(agg_query, {"channel_name": f"%{channel_name}%"})
        agg = agg_result.fetchone()
        
        # Get daily activity (last 30 days)
        daily_query = text("""
            SELECT 
                message_date::date as post_date,
                COUNT(*) as post_count,
                COALESCE(SUM(view_count), 0) as total_views
            FROM marts.fct_messages
            WHERE channel_name ILIKE :channel_name
              AND message_date >= CURRENT_DATE - INTERVAL '30 days'
            GROUP BY message_date::date
            ORDER BY post_date DESC
        """)
        
        daily_result = db.execute(daily_query, {"channel_name": f"%{channel_name}%"})
        daily_activity = [
            {"date": str(row.post_date), "posts": row.post_count, "views": row.total_views}
            for row in daily_result.fetchall()
        ]
        
        # Get hourly distribution
        hourly_query = text("""
            SELECT 
                post_hour,
                COUNT(*) as post_count
            FROM marts.fct_messages
            WHERE channel_name ILIKE :channel_name
            GROUP BY post_hour
            ORDER BY post_hour
        """)
        
        hourly_result = db.execute(hourly_query, {"channel_name": f"%{channel_name}%"})
        hourly_dist = [
            {"hour": row.post_hour, "posts": row.post_count}
            for row in hourly_result.fetchall()
        ]
        
        return ChannelActivity(
            channel_name=channel.channel_name,
            channel_type=channel.channel_type,
            total_posts=agg.total_posts or 0,
            total_views=int(agg.total_views or 0),
            total_forwards=int(agg.total_forwards or 0),
            avg_views_per_post=round(float(agg.avg_views or 0), 2),
            avg_forwards_per_post=round(float(agg.avg_forwards or 0), 2),
            posts_with_media=int(agg.posts_with_media or 0),
            posts_with_images=int(agg.posts_with_images or 0),
            daily_activity=daily_activity,
            hourly_distribution=hourly_dist
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")


# =============================================================================
# Endpoint 3: Message Search
# =============================================================================

@app.get(
    "/api/search/messages",
    response_model=MessageSearchResult,
    tags=["Search"],
    summary="Search messages by keyword"
)
async def search_messages(
    query: str = Query(..., min_length=2, description="Search keyword"),
    limit: int = Query(default=20, ge=1, le=100, description="Maximum results"),
    channel: Optional[str] = Query(default=None, description="Filter by channel"),
    db: Session = Depends(get_db)
):
    """
    Searches for messages containing a specific keyword.
    
    Supports:
    - Full-text search in message content
    - Optional channel filtering
    - Results ordered by relevance (view count)
    """
    try:
        # Build query based on filters
        base_query = """
            SELECT 
                message_id,
                channel_name,
                message_timestamp as message_date,
                message_text,
                message_length,
                view_count,
                forward_count,
                reply_count,
                has_media,
                has_image
            FROM marts.fct_messages
            WHERE message_text ILIKE :search_term
        """
        
        params = {"search_term": f"%{query}%", "limit": limit}
        
        if channel:
            base_query += " AND channel_name ILIKE :channel"
            params["channel"] = f"%{channel}%"
            
        base_query += " ORDER BY view_count DESC NULLS LAST LIMIT :limit"
        
        result = db.execute(text(base_query), params)
        messages = result.fetchall()
        
        # Get total count
        count_query = """
            SELECT COUNT(*) as total
            FROM marts.fct_messages
            WHERE message_text ILIKE :search_term
        """
        if channel:
            count_query += " AND channel_name ILIKE :channel"
            
        count_result = db.execute(text(count_query), params)
        total = count_result.fetchone().total
        
        return MessageSearchResult(
            total_results=total,
            query=query,
            messages=[
                MessageDetail(
                    message_id=msg.message_id,
                    channel_name=msg.channel_name,
                    message_date=msg.message_date,
                    message_text=msg.message_text[:500] if msg.message_text else None,  # Truncate
                    message_length=msg.message_length or 0,
                    view_count=msg.view_count or 0,
                    forward_count=msg.forward_count or 0,
                    reply_count=msg.reply_count or 0,
                    has_media=msg.has_media or False,
                    has_image=msg.has_image or False
                )
                for msg in messages
            ]
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")


# =============================================================================
# Endpoint 4: Visual Content Stats
# =============================================================================

@app.get(
    "/api/reports/visual-content",
    response_model=VisualContentResponse,
    tags=["Reports"],
    summary="Get statistics about image usage"
)
async def get_visual_content_stats(
    db: Session = Depends(get_db)
):
    """
    Returns statistics about image usage across channels.
    
    Includes:
    - Total images analyzed
    - Category distribution (promotional, product_display, lifestyle, other)
    - Stats by channel
    - Correlation between image categories and views
    """
    try:
        # Get overall image counts
        total_query = text("""
            SELECT 
                COUNT(DISTINCT CONCAT(message_id, channel_name)) as total_images,
                COUNT(DISTINCT CASE WHEN has_image THEN CONCAT(message_id, channel_name) END) as messages_with_images
            FROM marts.fct_messages
            WHERE has_image = true
        """)
        
        total_result = db.execute(total_query)
        totals = total_result.fetchone()
        
        # Get category distribution from YOLO detections
        category_query = text("""
            SELECT 
                COALESCE(image_category, 'unknown') as category,
                COUNT(DISTINCT CONCAT(message_id, channel_name)) as count
            FROM marts.fct_image_detections
            GROUP BY image_category
            ORDER BY count DESC
        """)
        
        try:
            cat_result = db.execute(category_query)
            categories = cat_result.fetchall()
        except:
            categories = []
        
        total_categorized = sum(c.count for c in categories) if categories else 1
        
        category_stats = [
            ImageCategoryStats(
                category=cat.category,
                count=cat.count,
                percentage=round(cat.count / total_categorized * 100, 2) if total_categorized > 0 else 0,
                avg_views=0  # Will be calculated below
            )
            for cat in categories
        ] if categories else []
        
        # Get views by category
        views_query = text("""
            SELECT 
                d.image_category,
                AVG(m.view_count) as avg_views
            FROM marts.fct_image_detections d
            JOIN marts.fct_messages m 
                ON d.message_id = m.message_id 
                AND d.channel_name = m.channel_name
            GROUP BY d.image_category
        """)
        
        try:
            views_result = db.execute(views_query)
            views_by_category = {row.image_category: float(row.avg_views or 0) for row in views_result.fetchall()}
        except:
            views_by_category = {}
        
        # Update category stats with views
        for stat in category_stats:
            stat.avg_views = round(views_by_category.get(stat.category, 0), 2)
        
        # Get stats by channel
        channel_query = text("""
            SELECT 
                channel_name,
                total_images,
                image_percentage
            FROM marts.dim_channels
            ORDER BY total_images DESC
        """)
        
        channel_result = db.execute(channel_query)
        
        channel_stats = [
            ChannelVisualStats(
                channel_name=row.channel_name,
                total_images=row.total_images or 0,
                image_percentage=float(row.image_percentage or 0),
                category_breakdown=[]
            )
            for row in channel_result.fetchall()
        ]
        
        return VisualContentResponse(
            total_images=totals.total_images or 0 if totals else 0,
            total_messages_with_images=totals.messages_with_images or 0 if totals else 0,
            category_distribution=category_stats,
            channel_stats=channel_stats,
            promotional_vs_views=views_by_category
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")


# =============================================================================
# Additional Utility Endpoints
# =============================================================================

@app.get("/api/channels", tags=["Channels"], summary="List all channels")
async def list_channels(db: Session = Depends(get_db)):
    """Get a list of all channels in the warehouse."""
    try:
        query = text("""
            SELECT 
                channel_name,
                channel_username,
                channel_type,
                total_posts,
                avg_views,
                first_post_date,
                last_post_date
            FROM marts.dim_channels
            ORDER BY total_posts DESC
        """)
        
        result = db.execute(query)
        channels = [
            {
                "channel_name": row.channel_name,
                "channel_username": row.channel_username,
                "channel_type": row.channel_type,
                "total_posts": row.total_posts,
                "avg_views": float(row.avg_views or 0),
                "first_post_date": str(row.first_post_date) if row.first_post_date else None,
                "last_post_date": str(row.last_post_date) if row.last_post_date else None
            }
            for row in result.fetchall()
        ]
        
        return {"total_channels": len(channels), "channels": channels}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")


# =============================================================================
# Main Entry Point
# =============================================================================

if __name__ == "__main__":
    import uvicorn
    
    host = os.getenv("API_HOST", "0.0.0.0")
    port = int(os.getenv("API_PORT", "8000"))
    
    uvicorn.run(app, host=host, port=port, reload=True)

