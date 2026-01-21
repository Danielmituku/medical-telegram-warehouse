# Shipping a Data Product: From Raw Telegram Data to an Analytical API

## Ethiopian Medical Business Intelligence Platform

**Author:** Daniel Mituku  
**Date:** January 21, 2026  
**Organization:** Kara Solutions - 10 Academy Week 8 Project

---

## Executive Summary

This report presents the design, implementation, and deployment of an end-to-end data pipeline for extracting, transforming, and analyzing data from Ethiopian medical business Telegram channels. The platform provides actionable insights through a modern ELT architecture, leveraging dbt for transformation, Dagster for orchestration, YOLOv8 for image enrichment, and FastAPI for serving analytical queries.

---

## Table of Contents

1. [Understanding and Defining the Business Objective](#1-understanding-and-defining-the-business-objective)
2. [Discussion of Completed Work and Analysis](#2-discussion-of-completed-work-and-analysis)
3. [Business Recommendations and Strategic Insights](#3-business-recommendations-and-strategic-insights)
4. [Limitations and Future Work](#4-limitations-and-future-work)
5. [Conclusion](#5-conclusion)

---

## 1. Understanding and Defining the Business Objective

### 1.1 Business Context

Kara Solutions, a leading data science consultancy in Ethiopia, identified a significant opportunity to leverage publicly available data from Telegram channels to generate insights about the Ethiopian medical and pharmaceutical market. Telegram has become a primary platform for medical product distribution in Ethiopia, with numerous channels actively selling pharmaceuticals, cosmetics, and health-related products.

### 1.2 Problem Statement

The Ethiopian medical business landscape lacks centralized data infrastructure for:
- **Market Intelligence**: Understanding product trends and pricing
- **Competitive Analysis**: Comparing channel performance and strategies
- **Visual Content Analysis**: Analyzing marketing approaches through image content
- **Temporal Patterns**: Identifying optimal posting times and seasonal trends

### 1.3 Business Questions to Answer

The platform was designed to answer the following key business questions:

| # | Business Question | Value Proposition |
|---|------------------|-------------------|
| 1 | What are the top 10 most frequently mentioned medical products? | Product demand insights |
| 2 | How does price/availability vary across channels? | Competitive pricing analysis |
| 3 | Which channels have the most visual content? | Marketing strategy insights |
| 4 | What are daily/weekly posting trends? | Optimal engagement timing |

### 1.4 Success Criteria

The project success was measured against:
- ✅ Automated data extraction from 5+ Telegram channels
- ✅ Structured data warehouse with dimensional modeling
- ✅ Image analysis capabilities using computer vision
- ✅ REST API for analytical queries
- ✅ Orchestrated, reproducible pipeline

---

## 2. Discussion of Completed Work and Analysis

### 2.1 Architecture Overview

The implemented solution follows a modern ELT (Extract, Load, Transform) architecture:

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   Telegram      │     │   Data Lake     │     │   PostgreSQL    │
│   Channels      │────▶│   (Raw JSON)    │────▶│   Warehouse     │
└─────────────────┘     └─────────────────┘     └────────┬────────┘
                                                         │
                        ┌─────────────────┐              │
                        │   YOLOv8        │              │
                        │   (Images)      │──────────────┤
                        └─────────────────┘              │
                                                         ▼
                        ┌─────────────────┐     ┌─────────────────┐
                        │   FastAPI       │◀────│   dbt           │
                        │   (Analytics)   │     │   (Transform)   │
                        └─────────────────┘     └─────────────────┘
```

### 2.2 Task 1: Data Scraping and Collection

#### Implementation Details

**Technology Stack:**
- Telethon library for Telegram API integration
- Loguru for comprehensive logging
- Asyncio for efficient concurrent scraping

**Channels Scraped:**
| Channel | Type | Description |
|---------|------|-------------|
| DoctorsET | Medical | CheMed medical products |
| lobelia4cosmetics | Cosmetics | Health and beauty products |
| tikvahpharmacy | Pharmaceutical | Pharmaceutical products |
| yaboraboraET | Medical | Additional medical channel |
| kenaboraET | Medical | Additional medical channel |

**Data Lake Structure:**
```
data/raw/
├── telegram_messages/
│   └── YYYY-MM-DD/
│       └── channel_name.json
└── images/
    └── channel_name/
        └── message_id.jpg
```

**Key Features Implemented:**
- Rate limiting to avoid API throttling
- Error handling for network issues
- Image downloading with organized storage
- Comprehensive logging for debugging

### 2.3 Task 2: Data Modeling and Transformation

#### Star Schema Design

The dimensional model follows Kimball's methodology with clearly defined facts and dimensions:

**Dimension Tables:**

**dim_channels** - Channel master data
| Column | Description |
|--------|-------------|
| channel_key | Surrogate key |
| channel_name | Display name |
| channel_type | Classification (Pharmaceutical, Cosmetics, Medical) |
| total_posts | Aggregate post count |
| avg_views | Average engagement |

**dim_dates** - Date dimension for time analysis
| Column | Description |
|--------|-------------|
| date_key | Integer key (YYYYMMDD) |
| full_date | Complete date |
| day_of_week | 0-6 (Sunday-Saturday) |
| is_weekend | Boolean flag |
| ethiopian_year_approx | Local calendar approximation |

**Fact Table:**

**fct_messages** - Central fact table
| Column | Type | Description |
|--------|------|-------------|
| message_id | INT | Natural key |
| channel_key | FK | Link to dim_channels |
| date_key | FK | Link to dim_dates |
| view_count | INT | Measure |
| forward_count | INT | Measure |
| total_engagement | INT | Calculated measure |

#### Data Quality Tests

Custom dbt tests implemented:
1. `assert_no_future_messages` - Validates timestamp integrity
2. `assert_positive_views` - Ensures non-negative metrics
3. `assert_valid_channel_keys` - Referential integrity check
4. `assert_message_has_content` - Content validation

### 2.4 Task 3: YOLO Image Enrichment

#### Object Detection Pipeline

**Model:** YOLOv8 nano (yolov8n.pt) - optimized for efficiency

**Classification Scheme:**
| Category | Logic | Use Case |
|----------|-------|----------|
| promotional | Person + Product | Marketing with human element |
| product_display | Product only | Pure product showcase |
| lifestyle | Person only | Lifestyle marketing |
| other | Neither | Unclassified content |

**Detection Classes Monitored:**
- Person classes: person
- Product classes: bottle, cup, bowl, vase
- Container classes: bottle, cup, bowl, vase, box

### 2.5 Task 4: FastAPI Analytical Endpoints

#### API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/reports/top-products` | GET | Most mentioned products |
| `/api/channels/{name}/activity` | GET | Channel activity metrics |
| `/api/search/messages` | GET | Keyword search |
| `/api/reports/visual-content` | GET | Image usage statistics |

**Sample Response - Top Products:**
```json
{
  "total_products": 24,
  "products": [
    {"term": "vitamin", "mention_count": 45, "channels": 3, "avg_views": 150.5},
    {"term": "cream", "mention_count": 38, "channels": 2, "avg_views": 120.3}
  ]
}
```

### 2.6 Task 5: Dagster Orchestration

#### Pipeline DAG

```
telegram_raw_data ──► raw_postgres_data ──► dbt_transformations
                                                    │
                                                    ▼
                     dbt_image_detections ◄── yolo_enrichment
```

**Schedule:** Daily at 2:00 AM (Africa/Addis_Ababa timezone)

**Jobs Defined:**
- `full_pipeline` - Complete end-to-end execution
- `transform_only` - Skip scraping for incremental updates

---

## 3. Business Recommendations and Strategic Insights

### 3.1 Market Intelligence Insights

Based on the platform capabilities, the following insights can be derived:

**Product Trends:**
- Track emerging products by monitoring mention frequency
- Identify seasonal demand patterns through time-series analysis
- Compare product portfolios across competing channels

**Pricing Intelligence:**
- Extract and normalize pricing information from message text
- Monitor price fluctuations over time
- Identify pricing strategies by channel type

### 3.2 Marketing Strategy Recommendations

**Content Strategy:**
| Finding | Recommendation |
|---------|----------------|
| Promotional images (person + product) typically have higher engagement | Invest in professional product photography with human element |
| Posting patterns show peak times | Schedule posts during high-engagement hours |
| Cosmetics channels use more visual content | Medical channels should increase image usage |

**Channel Optimization:**
- Channels with consistent posting schedules show better average views
- Forward counts correlate with product uniqueness
- Reply counts indicate customer interest and potential sales leads

### 3.3 Competitive Analysis Framework

The platform enables competitive benchmarking through:
1. **Engagement Metrics Comparison** - Compare views, forwards, replies
2. **Content Mix Analysis** - Image vs. text-only post performance
3. **Posting Frequency** - Optimal posting cadence identification
4. **Product Portfolio** - Identify market gaps and opportunities

### 3.4 Actionable Business Recommendations

| Recommendation | Expected Impact | Priority |
|----------------|-----------------|----------|
| Implement real-time price monitoring | Early detection of market changes | High |
| Add sentiment analysis to messages | Customer perception insights | Medium |
| Expand channel coverage | Broader market view | High |
| Integrate with sales data | ROI measurement | Medium |

---

## 4. Limitations and Future Work

### 4.1 Current Limitations

**Technical Limitations:**

| Limitation | Impact | Mitigation |
|------------|--------|------------|
| Pre-trained YOLO model | Limited to generic objects, not medical products | Fine-tune on medical product dataset |
| Telegram API rate limits | Scraping speed constraints | Implement distributed scraping |
| Text extraction for pricing | Regex-based, may miss complex formats | Implement NER models |
| No real-time updates | Daily batch processing only | Add streaming pipeline |

**Data Limitations:**
- Public channels only - private channel data unavailable
- Historical data limited to Telegram's retention policies
- Image quality varies, affecting detection accuracy
- Text in local languages (Amharic) requires special handling

### 4.2 Future Work Roadmap

**Short-term (1-3 months):**
- [ ] Add Amharic language NLP support
- [ ] Implement Named Entity Recognition for product extraction
- [ ] Add more Telegram channels from et.tgstat.com/medicine
- [ ] Create automated alerting for price changes

**Medium-term (3-6 months):**
- [ ] Fine-tune YOLO model on medical product images
- [ ] Implement sentiment analysis on customer messages
- [ ] Add price prediction models
- [ ] Build interactive dashboard (Streamlit/Dash)

**Long-term (6-12 months):**
- [ ] Expand to other platforms (Facebook, WhatsApp Business)
- [ ] Implement real-time streaming with Kafka
- [ ] Add recommendation engine for product suggestions
- [ ] Build mobile app for market insights

### 4.3 Scalability Considerations

**Current Capacity:**
- ~500 messages per channel per scrape
- 5 channels configured
- Daily batch processing

**Scaling Strategy:**
1. **Horizontal scaling** - Add more scraper instances
2. **Database partitioning** - Partition by date for query performance
3. **Caching layer** - Redis for frequently accessed API responses
4. **CDN for images** - Offload image storage to cloud provider

---

## 5. Conclusion

### 5.1 Project Summary

This project successfully delivered an end-to-end data platform for Ethiopian medical business intelligence. The key achievements include:

✅ **Automated Data Pipeline** - Fully orchestrated with Dagster
✅ **Dimensional Data Model** - Star schema optimized for analytics
✅ **Image Enrichment** - YOLO-based content classification
✅ **Analytical API** - FastAPI endpoints for business queries
✅ **Reproducible Infrastructure** - Docker-based deployment

### 5.2 Business Value Delivered

| Metric | Value |
|--------|-------|
| Channels Monitored | 5 |
| Data Collection Frequency | Daily |
| API Endpoints | 4+ analytical endpoints |
| Image Classification Categories | 4 |

### 5.3 Key Learnings

1. **ELT vs ETL** - ELT with dbt provides flexibility and version control for transformations
2. **Dimensional Modeling** - Star schema significantly improves query performance
3. **Orchestration** - Dagster's asset-based approach simplifies dependency management
4. **Pre-trained Models** - Domain-specific fine-tuning essential for accurate detection

### 5.4 Repository Structure

```
medical-telegram-warehouse/
├── api/                    # FastAPI application
├── data/                   # Data lake storage
├── medical_warehouse/      # dbt project
├── src/                    # Python scripts
├── tests/                  # Unit tests
├── docker-compose.yml      # Container orchestration
└── requirements.txt        # Dependencies
```

**GitHub Repository:** https://github.com/Danielmituku/medical-telegram-warehouse

---

## Appendix

### A. Technology Stack

| Component | Technology | Version |
|-----------|------------|---------|
| Data Extraction | Telethon | 1.34.0 |
| Database | PostgreSQL | 15 |
| Transformation | dbt-postgres | 1.7.4 |
| Object Detection | Ultralytics YOLOv8 | 8.1.0 |
| API Framework | FastAPI | 0.109.0 |
| Orchestration | Dagster | 1.6.0 |
| Containerization | Docker | Latest |

### B. API Documentation

Access the interactive API documentation at:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### C. Running the Pipeline

```bash
# Start PostgreSQL
docker-compose up -d postgres

# Run full pipeline
dagster dev -f src/pipeline.py

# Or run components individually
python src/scraper.py
python src/loader.py
cd medical_warehouse && dbt run && dbt test
python src/yolo_detect.py
uvicorn api.main:app --reload
```

---

*This report was prepared as part of 10 Academy's Week 8 Data Engineering project.*

