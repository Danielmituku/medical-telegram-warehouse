"""
Telegram Scraper for Ethiopian Medical Business Channels

This module provides functionality to scrape messages and images from
public Telegram channels related to Ethiopian medical businesses.
"""

import os
import json
import asyncio
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Any, Optional

from telethon import TelegramClient
from telethon.tl.types import Message, MessageMediaPhoto
from telethon.errors import FloodWaitError, ChannelPrivateError
from dotenv import load_dotenv
from loguru import logger

# Load environment variables
load_dotenv()

# Configure logging
LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)
logger.add(
    LOG_DIR / "scraper_{time}.log",
    rotation="1 day",
    retention="7 days",
    level="INFO",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}"
)

# Telegram API credentials
API_ID = os.getenv("TELEGRAM_API_ID")
API_HASH = os.getenv("TELEGRAM_API_HASH")
PHONE = os.getenv("TELEGRAM_PHONE")

# Data paths
DATA_DIR = Path("data/raw")
MESSAGES_DIR = DATA_DIR / "telegram_messages"
IMAGES_DIR = DATA_DIR / "images"

# Channels to scrape
CHANNELS = [
    "DoctorsET",           # CheMed Telegram Channel
    "lobelia4cosmetics",   # Lobelia Cosmetics
    "tikvahpharmacy",   # Tikvah Pharma - trying without 'pharma' suffix
    "yaboraboraET",        # Additional medical channel
    "kenaboraET",          # Additional medical channel
]


class TelegramScraper:
    """Scraper for Telegram medical channels."""
    
    def __init__(self, api_id: str, api_hash: str, phone: str):
        """
        Initialize the Telegram scraper.
        
        Args:
            api_id: Telegram API ID
            api_hash: Telegram API Hash
            phone: Phone number for authentication
        """
        self.api_id = api_id
        self.api_hash = api_hash
        self.phone = phone
        self.client: Optional[TelegramClient] = None
        
        # Create directories
        MESSAGES_DIR.mkdir(parents=True, exist_ok=True)
        IMAGES_DIR.mkdir(parents=True, exist_ok=True)
        
    async def connect(self) -> None:
        """Connect to Telegram."""
        self.client = TelegramClient("session", self.api_id, self.api_hash)
        await self.client.start(phone=self.phone)
        logger.info("Connected to Telegram successfully")
        
    async def disconnect(self) -> None:
        """Disconnect from Telegram."""
        if self.client:
            await self.client.disconnect()
            logger.info("Disconnected from Telegram")
            
    async def scrape_channel(
        self, 
        channel_username: str, 
        limit: int = 1000,
        offset_date: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """
        Scrape messages from a Telegram channel.
        
        Args:
            channel_username: Username of the channel (without @)
            limit: Maximum number of messages to scrape
            offset_date: Only get messages before this date
            
        Returns:
            List of message dictionaries
        """
        messages_data = []
        
        try:
            entity = await self.client.get_entity(channel_username)
            channel_name = getattr(entity, 'title', channel_username)
            
            logger.info(f"Scraping channel: {channel_name} (@{channel_username})")
            
            async for message in self.client.iter_messages(
                entity, 
                limit=limit,
                offset_date=offset_date
            ):
                if message is None:
                    continue
                    
                msg_data = await self._process_message(message, channel_username, channel_name)
                if msg_data:
                    messages_data.append(msg_data)
                    
                # Rate limiting
                await asyncio.sleep(0.1)
                
            logger.info(f"Scraped {len(messages_data)} messages from {channel_name}")
            
        except ChannelPrivateError:
            logger.error(f"Channel {channel_username} is private or doesn't exist")
        except FloodWaitError as e:
            logger.warning(f"Rate limited. Waiting {e.seconds} seconds...")
            await asyncio.sleep(e.seconds)
        except Exception as e:
            logger.error(f"Error scraping {channel_username}: {str(e)}")
            
        return messages_data
    
    async def _process_message(
        self, 
        message: Message, 
        channel_username: str,
        channel_name: str
    ) -> Optional[Dict[str, Any]]:
        """
        Process a single message and extract relevant data.
        
        Args:
            message: Telegram message object
            channel_username: Username of the channel
            channel_name: Display name of the channel
            
        Returns:
            Dictionary with message data or None if processing fails
        """
        try:
            has_media = message.media is not None
            media_type = None
            image_path = None
            
            # Check for photo media
            if isinstance(message.media, MessageMediaPhoto):
                media_type = "photo"
                image_path = await self._download_image(
                    message, 
                    channel_username
                )
                
            msg_data = {
                "message_id": message.id,
                "channel_username": channel_username,
                "channel_name": channel_name,
                "message_date": message.date.isoformat() if message.date else None,
                "message_text": message.text or "",
                "has_media": has_media,
                "media_type": media_type,
                "image_path": str(image_path) if image_path else None,
                "views": message.views or 0,
                "forwards": message.forwards or 0,
                "replies": message.replies.replies if message.replies else 0,
                "edit_date": message.edit_date.isoformat() if message.edit_date else None,
                "raw_json": {
                    "peer_id": str(message.peer_id) if message.peer_id else None,
                    "grouped_id": message.grouped_id,
                    "post": message.post,
                }
            }
            
            return msg_data
            
        except Exception as e:
            logger.error(f"Error processing message {message.id}: {str(e)}")
            return None
            
    async def _download_image(
        self, 
        message: Message, 
        channel_username: str
    ) -> Optional[Path]:
        """
        Download image from a message.
        
        Args:
            message: Telegram message with photo
            channel_username: Username of the channel
            
        Returns:
            Path to downloaded image or None
        """
        try:
            channel_images_dir = IMAGES_DIR / channel_username
            channel_images_dir.mkdir(parents=True, exist_ok=True)
            
            file_path = channel_images_dir / f"{message.id}.jpg"
            
            if not file_path.exists():
                await self.client.download_media(
                    message,
                    file=str(file_path)
                )
                logger.debug(f"Downloaded image: {file_path}")
                
            return file_path
            
        except Exception as e:
            logger.error(f"Error downloading image for message {message.id}: {str(e)}")
            return None
            
    def save_to_json(
        self, 
        messages: List[Dict[str, Any]], 
        channel_username: str,
        date_str: Optional[str] = None
    ) -> Path:
        """
        Save scraped messages to JSON file in data lake structure.
        
        Args:
            messages: List of message dictionaries
            channel_username: Username of the channel
            date_str: Date string for partitioning (YYYY-MM-DD)
            
        Returns:
            Path to saved JSON file
        """
        if date_str is None:
            date_str = datetime.now().strftime("%Y-%m-%d")
            
        date_dir = MESSAGES_DIR / date_str
        date_dir.mkdir(parents=True, exist_ok=True)
        
        file_path = date_dir / f"{channel_username}.json"
        
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(messages, f, ensure_ascii=False, indent=2)
            
        logger.info(f"Saved {len(messages)} messages to {file_path}")
        return file_path


async def main():
    """Main function to run the scraper."""
    logger.info("=" * 50)
    logger.info("Starting Telegram Scraper")
    logger.info("=" * 50)
    
    # Validate credentials
    if not all([API_ID, API_HASH, PHONE]):
        logger.error("Missing Telegram API credentials. Please check your .env file.")
        logger.error("Required: TELEGRAM_API_ID, TELEGRAM_API_HASH, TELEGRAM_PHONE")
        return
        
    scraper = TelegramScraper(API_ID, API_HASH, PHONE)
    
    try:
        await scraper.connect()
        
        # Scrape each channel
        for channel in CHANNELS:
            logger.info(f"Processing channel: {channel}")
            
            messages = await scraper.scrape_channel(
                channel_username=channel,
                limit=500,  # Adjust based on needs
            )
            
            if messages:
                scraper.save_to_json(messages, channel)
            else:
                logger.warning(f"No messages scraped from {channel}")
                
            # Wait between channels to avoid rate limiting
            await asyncio.sleep(2)
            
    finally:
        await scraper.disconnect()
        
    logger.info("=" * 50)
    logger.info("Scraping completed!")
    logger.info("=" * 50)


if __name__ == "__main__":
    asyncio.run(main())

