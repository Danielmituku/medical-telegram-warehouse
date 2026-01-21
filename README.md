# Medical Telegram Warehouse

> An end-to-end data pipeline for Ethiopian medical business insights from Telegram channels.

[![Python 3.11](https://img.shields.io/badge/python-3.11-blue.svg)](https://www.python.org/downloads/)
[![dbt](https://img.shields.io/badge/dbt-1.7-orange.svg)](https://www.getdbt.com/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109-green.svg)](https://fastapi.tiangolo.com/)

## 📋 Overview

This project builds a robust data platform that generates actionable insights about Ethiopian medical businesses using data scraped from public Telegram channels. It implements a modern ELT (Extract, Load, Transform) framework with:

- **Data Extraction**: Telegram scraping using Telethon
- **Data Lake**: Raw JSON storage with partitioned structure
- **Data Warehouse**: PostgreSQL with dimensional modeling (Star Schema)
- **Transformation**: dbt for data cleaning and modeling
- **Enrichment**: YOLOv8 for image object detection
- **API**: FastAPI for analytical endpoints
- **Orchestration**: Dagster for pipeline automation

## 🏗️ Architecture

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

## 📁 Project Structure

```
medical-telegram-warehouse/
├── .github/workflows/      # CI/CD pipelines
├── api/                    # FastAPI application
│   ├── main.py            # API endpoints
│   ├── database.py        # DB connection
│   └── schemas.py         # Pydantic models
├── data/
│   └── raw/               # Data lake
│       ├── telegram_messages/  # JSON files (YYYY-MM-DD/channel.json)
│       └── images/            # Downloaded images
├── medical_warehouse/     # dbt project
│   ├── models/
│   │   ├── staging/       # Cleaned raw data
│   │   └── marts/         # Star schema (facts & dimensions)
│   └── tests/             # Data quality tests
├── src/
│   ├── scraper.py         # Telegram scraper
│   ├── loader.py          # Raw to PostgreSQL loader
│   ├── yolo_detect.py     # Object detection
│   └── pipeline.py        # Dagster orchestration
├── notebooks/             # Analysis notebooks
├── tests/                 # Unit tests
├── docker-compose.yml     # Container orchestration
└── requirements.txt       # Python dependencies
```

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- Docker & Docker Compose
- Telegram API credentials ([my.telegram.org](https://my.telegram.org))

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/medical-telegram-warehouse.git
   cd medical-telegram-warehouse
   ```

2. **Set up environment**
   ```bash
   cp .env.example .env
   # Edit .env with your credentials
   ```

3. **Install dependencies**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

4. **Start services with Docker**
   ```bash
   docker-compose up -d postgres
   ```

### Running the Pipeline

1. **Scrape Telegram data**
   ```bash
   python src/scraper.py
   ```

2. **Load to PostgreSQL**
   ```bash
   python src/loader.py
   ```

3. **Run dbt transformations**
   ```bash
   cd medical_warehouse
   dbt run
   dbt test
   ```

4. **Run YOLO detection**
   ```bash
   python src/yolo_detect.py
   ```

5. **Start the API**
   ```bash
   uvicorn api.main:app --reload
   ```

6. **Or use Dagster for full orchestration**
   ```bash
   dagster dev -f src/pipeline.py
   ```

## 📊 Data Model (Star Schema)

### Dimension Tables

- **dim_channels**: Channel metadata (name, type, stats)
- **dim_dates**: Date dimension for time analysis

### Fact Tables

- **fct_messages**: Core message facts with metrics
- **fct_image_detections**: YOLO detection results

## 🔌 API Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /api/reports/top-products` | Most mentioned products |
| `GET /api/channels/{name}/activity` | Channel activity stats |
| `GET /api/search/messages` | Search messages by keyword |
| `GET /api/reports/visual-content` | Image usage statistics |

## 📈 Business Questions Answered

1. **Top 10 most frequently mentioned medical products/drugs**
2. **Price/availability variations across channels**
3. **Channels with most visual content**
4. **Daily/weekly posting volume trends**

## 🧪 Testing

```bash
# Run unit tests
pytest tests/

# Run dbt tests
cd medical_warehouse && dbt test
```

## 📝 License

This project is for educational purposes as part of 10 Academy's training program.

## 👥 Contributors

- Daniel Mituku - Data Engineer

