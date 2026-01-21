-- Initialize Medical Warehouse Database
-- This script runs automatically when PostgreSQL container starts

-- Create schemas
CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS marts;

-- Create raw telegram messages table
CREATE TABLE IF NOT EXISTS raw.telegram_messages (
    id SERIAL PRIMARY KEY,
    message_id BIGINT NOT NULL,
    channel_name VARCHAR(255) NOT NULL,
    channel_username VARCHAR(255),
    message_date TIMESTAMP WITH TIME ZONE,
    message_text TEXT,
    has_media BOOLEAN DEFAULT FALSE,
    media_type VARCHAR(50),
    image_path VARCHAR(500),
    views INTEGER DEFAULT 0,
    forwards INTEGER DEFAULT 0,
    replies INTEGER DEFAULT 0,
    edit_date TIMESTAMP WITH TIME ZONE,
    raw_json JSONB,
    scraped_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(channel_name, message_id)
);

-- Create index for faster queries
CREATE INDEX IF NOT EXISTS idx_telegram_messages_channel 
    ON raw.telegram_messages(channel_name);
CREATE INDEX IF NOT EXISTS idx_telegram_messages_date 
    ON raw.telegram_messages(message_date);
CREATE INDEX IF NOT EXISTS idx_telegram_messages_has_media 
    ON raw.telegram_messages(has_media);

-- Create YOLO detection results table
CREATE TABLE IF NOT EXISTS raw.yolo_detections (
    id SERIAL PRIMARY KEY,
    message_id BIGINT NOT NULL,
    channel_name VARCHAR(255) NOT NULL,
    image_path VARCHAR(500),
    detected_class VARCHAR(100),
    confidence FLOAT,
    bbox_x1 FLOAT,
    bbox_y1 FLOAT,
    bbox_x2 FLOAT,
    bbox_y2 FLOAT,
    image_category VARCHAR(50),
    detected_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_yolo_detections_message 
    ON raw.yolo_detections(channel_name, message_id);

-- Grant permissions
GRANT ALL PRIVILEGES ON SCHEMA raw TO postgres;
GRANT ALL PRIVILEGES ON SCHEMA staging TO postgres;
GRANT ALL PRIVILEGES ON SCHEMA marts TO postgres;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA raw TO postgres;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA raw TO postgres;

-- Log initialization
DO $$
BEGIN
    RAISE NOTICE 'Medical Warehouse database initialized successfully!';
END $$;

