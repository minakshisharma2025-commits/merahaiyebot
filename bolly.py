"""
=============================================================================
BOLLYFLIX BOT v3.0 - COMPLETE INTEGRATED VERSION
=============================================================================
Complete Bot | Movies + Series | ENI's Ultra Bypass | File Forward
Strong Detection | Season-wise Links | Timer Nuke | Full Integration
=============================================================================

FEATURES:
- Movie & Series Search on BollyFlix
- Smart Content Detection (Movie vs Series)
- Season-wise Download Links
- Multiple Quality Options (480p/720p/1080p/4K)
- ENI's Ultra Bypass (Timer Nuke - 10 sec bypass!)
- OzoLinks → FastDL → GDFlix → Telegram Link
- Telegram File Intercept via Pyrogram Userbot
- Auto Forward to User + Database Channel
- Owner Authentication System
- User Management (Ban/Unban)
- Broadcast Feature
- Statistics & Analytics
- Rate Limiting & Anti-Spam

=============================================================================
"""

import os
import re
import json
import time
import base64
import asyncio
import requests
import hashlib
from bs4 import BeautifulSoup
from typing import Optional, Dict, List, Tuple, Any
from datetime import datetime, timedelta
from urllib.parse import urlparse, parse_qs
from concurrent.futures import ThreadPoolExecutor

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters,
    ContextTypes
)

# =============================================================================
# CONFIGURATION
# =============================================================================

# Bot Config
BOT_TOKEN = "8288006414:AAFKp7r91Zh5XtYxD0hxDGYJ2jU5iqIircQ"
BOT_NAME = "BollyFlix Bot"
BOT_USERNAME = "BollyFlixBot"

# Owner Config
OWNER_IDS = [7899148519]  # Your Telegram ID
ADMIN_PASSWORD = "ajjubhai"

# Pyrogram Config (For Userbot)
API_ID = " 11745176"  # Your API ID
API_HASH = "04bfe15f858b8389d393a217f929daea"  # Your API Hash
SESSION_NAME = "bollyflix_userbot"

# Database Channel (For file backup)
DATABASE_CHANNEL_ID = "me"  # Channel ID or "me" for Saved Messages

# Search Config
MAX_SEARCH_RESULTS = 10
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
    "Referer": "https://bollyflix.do/",
}

# Bypass Config
BYPASS_TIMEOUT = 30
BOT_RESPONSE_TIMEOUT = 60
MAX_RETRIES = 3
RETRY_DELAY = 2

# Chrome Paths
CHROME_PATHS = [
    "/usr/bin/google-chrome",
    "/usr/bin/chromium-browser",
    "/usr/bin/chromium",
    "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
    "C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe",
]

# Messages
WELCOME_MESSAGE = """🎬 **Welcome to BollyFlix Bot!**

👋 Hello {name}!
🆔 Your ID: `{user_id}`

📥 **How to use:**
1. Type any movie/series name
2. Select from results
3. Choose quality
4. Get download link!

🎯 **Start searching now!**
👇 Type a movie or series name:"""

OWNER_LOGIN_MESSAGE = """🔐 **Owner Authentication Required**

Please enter your admin password:"""

LOGIN_SUCCESS_MESSAGE = """✅ **Login Successful!**

Welcome back, Owner! 👑
You now have full access to admin features."""

LOGIN_FAILED_MESSAGE = """❌ **Wrong Password!**

Attempt {attempt}/3
Please try again:"""

ERROR_GENERIC = "❌ Something went wrong! Please try again."
ERROR_SESSION_EXPIRED = "❌ Session expired! Please search again."
ERROR_BYPASS_FAILED = "❌ Bypass failed! Try again or use manual link."


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def is_owner(user_id: int) -> bool:
    """Check if user is owner"""
    return user_id in OWNER_IDS


def get_chrome_path() -> Optional[str]:
    """Find Chrome/Chromium binary path"""
    for path in CHROME_PATHS:
        if os.path.exists(path):
            return path
    return None


def format_size(size_bytes: int) -> str:
    """Convert bytes to human readable format"""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"


# =============================================================================
# LOGGING SYSTEM
# =============================================================================

class Logger:
    """Simple logging system"""
    
    @staticmethod
    def log(emoji: str, msg: str):
        timestamp = datetime.now().strftime("%H:%M:%S")
        print(f"[{timestamp}] {emoji} {msg}")
    
    @staticmethod
    def info(msg): Logger.log("ℹ️", msg)
    
    @staticmethod
    def success(msg): Logger.log("✅", msg)
    
    @staticmethod
    def error(msg): Logger.log("❌", msg)
    
    @staticmethod
    def warning(msg): Logger.log("⚠️", msg)
    
    @staticmethod
    def debug(msg): Logger.log("🔍", msg)
    
    @staticmethod
    def working(msg): Logger.log("⚡", msg)
    
    @staticmethod
    def waiting(msg): Logger.log("⏳", msg)


# Create global logger
log_info = Logger.info
log_success = Logger.success
log_error = Logger.error
log_warning = Logger.warning
log_debug = Logger.debug
log_working = Logger.working
log_waiting = Logger.waiting
log_failed = Logger.error


# =============================================================================
# SIMPLE DATABASE (In-Memory + File)
# =============================================================================

class SimpleDatabase:
    """Simple database for user data"""
    
    def __init__(self, filename: str = "bollyflix_data.json"):
        self.filename = filename
        self.data = {
            "users": {},
            "searches": [],
            "downloads": [],
            "cache": {},
            "stats": {
                "total_searches": 0,
                "total_downloads": 0
            }
        }
        self.load()
    
    def load(self):
        """Load data from file"""
        try:
            if os.path.exists(self.filename):
                with open(self.filename, 'r') as f:
                    self.data = json.load(f)
        except:
            pass
    
    def save(self):
        """Save data to file"""
        try:
            with open(self.filename, 'w') as f:
                json.dump(self.data, f, indent=2, default=str)
        except Exception as e:
            log_error(f"Database save error: {e}")
    
    def add_user(self, user_id: int, username: str = None, first_name: str = None):
        """Add or update user"""
        user_id_str = str(user_id)
        if user_id_str not in self.data["users"]:
            self.data["users"][user_id_str] = {
                "user_id": user_id,
                "username": username,
                "first_name": first_name,
                "joined": datetime.now().isoformat(),
                "searches": 0,
                "downloads": 0,
                "banned": False
            }
        else:
            self.data["users"][user_id_str]["username"] = username
            self.data["users"][user_id_str]["first_name"] = first_name
        self.save()
    
    def is_banned(self, user_id: int) -> bool:
        """Check if user is banned"""
        user_id_str = str(user_id)
        if user_id_str in self.data["users"]:
            return self.data["users"][user_id_str].get("banned", False)
        return False
    
    def ban_user(self, user_id: int) -> bool:
        """Ban a user"""
        user_id_str = str(user_id)
        if user_id_str in self.data["users"]:
            self.data["users"][user_id_str]["banned"] = True
            self.save()
            return True
        return False
    
    def unban_user(self, user_id: int) -> bool:
        """Unban a user"""
        user_id_str = str(user_id)
        if user_id_str in self.data["users"]:
            self.data["users"][user_id_str]["banned"] = False
            self.save()
            return True
        return False
    
    def increment_searches(self, user_id: int):
        """Increment user search count"""
        user_id_str = str(user_id)
        if user_id_str in self.data["users"]:
            self.data["users"][user_id_str]["searches"] = self.data["users"][user_id_str].get("searches", 0) + 1
        self.data["stats"]["total_searches"] += 1
        self.save()
    
    def increment_downloads(self, user_id: int):
        """Increment user download count"""
        user_id_str = str(user_id)
        if user_id_str in self.data["users"]:
            self.data["users"][user_id_str]["downloads"] = self.data["users"][user_id_str].get("downloads", 0) + 1
        self.data["stats"]["total_downloads"] += 1
        self.save()
    
    def add_search(self, user_id: int, query: str, results_count: int):
        """Log a search"""
        self.data["searches"].append({
            "user_id": user_id,
            "query": query,
            "results": results_count,
            "time": datetime.now().isoformat()
        })
        # Keep only last 1000 searches
        if len(self.data["searches"]) > 1000:
            self.data["searches"] = self.data["searches"][-1000:]
        self.save()
    
    def add_download(self, user_id: int, title: str, quality: str, content_type: str = "movie"):
        """Log a download"""
        self.data["downloads"].append({
            "user_id": user_id,
            "title": title,
            "quality": quality,
            "type": content_type,
            "time": datetime.now().isoformat()
        })
        # Keep only last 1000 downloads
        if len(self.data["downloads"]) > 1000:
            self.data["downloads"] = self.data["downloads"][-1000:]
        self.save()
    
    def get_cache(self, key: str) -> Optional[str]:
        """Get cached URL"""
        cached = self.data["cache"].get(key)
        if cached:
            # Check if expired (24 hours)
            cached_time = datetime.fromisoformat(cached.get("time", "2000-01-01"))
            if datetime.now() - cached_time < timedelta(hours=24):
                return cached.get("url")
        return None
    
    def set_cache(self, key: str, url: str):
        """Cache a URL"""
        self.data["cache"][key] = {
            "url": url,
            "time": datetime.now().isoformat()
        }
        self.save()
    
    def get_stats(self) -> Dict:
        """Get statistics"""
        return {
            "users": {
                "total": len(self.data["users"]),
                "active_24h": sum(1 for u in self.data["users"].values() if not u.get("banned", False))
            },
            "searches": {
                "total": self.data["stats"]["total_searches"]
            },
            "downloads": {
                "total": self.data["stats"]["total_downloads"]
            },
            "cache": {
                "total": len(self.data["cache"])
            }
        }
    
    def get_all_users(self) -> List[Dict]:
        """Get all users"""
        return [{"user_id": int(k), **v} for k, v in self.data["users"].items()]


# Create global database
db = SimpleDatabase()


# =============================================================================
# USER SESSION STORAGE
# =============================================================================

user_sessions: Dict[int, dict] = {}
owner_login_status: Dict[int, bool] = {}
login_attempts: Dict[int, int] = {}
MAX_LOGIN_ATTEMPTS = 3


# =============================================================================
# TITLE CLEANING FUNCTIONS
# =============================================================================

def clean_title(title: str) -> str:
    """
    Clean movie/series title - Keep only Name + Year
    Remove all junk like quality, codec, source info
    """
    if not title:
        return "Unknown"
    
    # Patterns to remove
    patterns_to_remove = [
        r'Download\s*',
        r'Free\s*Download\s*',
        r'Direct\s*Download\s*',
        r'Dual\s*Audio.*',
        r'Hindi\s*Dubbed.*',
        r'Hindi\s*-\s*English.*',
        r'\{.*?\}',
        r'\[.*?\]',
        r'Hindi\s*Movie.*',
        r'Telugu\s*Movie.*',
        r'Tamil\s*Movie.*',
        r'Malayalam\s*Movie.*',
        r'Kannada\s*Movie.*',
        r'South\s*Movie.*',
        r'Bollywood\s*Movie.*',
        r'Hollywood\s*Movie.*',
        r'Movie\s*\d+p.*',
        r'\d+p\s*\|.*',
        r'\d+p\s*HD.*',
        r'\d+p\s*Full.*',
        r'WEB-?HDRip.*',
        r'WEB-?DL.*',
        r'WEB-?Rip.*',
        r'BluRay.*',
        r'BRRip.*',
        r'HDRip.*',
        r'DVDRip.*',
        r'DVDScr.*',
        r'HDTC.*',
        r'HDCAM.*',
        r'CAMRip.*',
        r'PreDVD.*',
        r'x264.*',
        r'x265.*',
        r'HEVC.*',
        r'10bit.*',
        r'AAC.*',
        r'DD5\.1.*',
        r'DDP5\.1.*',
        r'Atmos.*',
        r'ESub.*',
        r'ESubs.*',
        r'MSub.*',
        r'AMZN.*',
        r'Amazon.*',
        r'NF\s.*',
        r'Netflix.*',
        r'DSNP.*',
        r'Disney\+.*',
        r'Hotstar.*',
        r'ZEE5.*',
        r'SonyLiv.*',
        r'Voot.*',
        r'MX\s*Player.*',
        r'JioCinema.*',
        r'\s+WEB\s*-?\s*DL.*',
        r'\s+HDR.*',
        r'\|\s*\d+p.*',
        r'\(\s*\d+p\s*\).*',
        r'-\s*\d+p.*',
        r'UnRated.*',
        r'Extended.*',
        r'Director.*Cut.*',
        r'Remastered.*',
    ]
    
    cleaned = title
    for pattern in patterns_to_remove:
        cleaned = re.sub(pattern, '', cleaned, flags=re.IGNORECASE)
    
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    cleaned = re.sub(r'[\|\-\–\—\:\;]+\s*$', '', cleaned).strip()
    cleaned = re.sub(r'\s*\d{3,4}p\s*$', '', cleaned, flags=re.IGNORECASE).strip()
    
    return cleaned if cleaned else title


def extract_year(title: str, page_content: str = "") -> str:
    """Extract year from title or content"""
    year_match = re.search(r'\((\d{4})\)', title)
    if year_match:
        year = year_match.group(1)
        if 1900 <= int(year) <= 2030:
            return year
    
    year_match = re.search(r'\b(20\d{2}|19\d{2})\b', title)
    if year_match:
        return year_match.group(1)
    
    if page_content:
        year_match = re.search(r'(?:Release|Year|Released)[:\s]*(\d{4})', page_content, re.I)
        if year_match:
            year = year_match.group(1)
            if 1900 <= int(year) <= 2030:
                return year
    
    return "N/A"


def extract_rating(soup, page_content: str) -> str:
    """Extract IMDB rating"""
    rating_span = soup.find("span", id="imdb_rating")
    if rating_span:
        rating = rating_span.get_text().strip()
        if rating:
            return rating
    
    meta_rating = soup.find("meta", {"itemprop": "ratingValue"})
    if meta_rating:
        rating = meta_rating.get("content", "")
        if rating:
            return rating
    
    rating_match = re.search(r'IMDB[:\s]*Rating[:\s]*(\d+\.?\d*)', page_content, re.I)
    if rating_match:
        return rating_match.group(1)
    
    rating_match = re.search(r'Rating[:\s]*(\d+\.?\d*)\s*/\s*10', page_content, re.I)
    if rating_match:
        return rating_match.group(1)
    
    return "7.5"


def extract_genre(page_content: str) -> str:
    """Extract genre from content"""
    genre_patterns = [
        r'Genre[s]?[:\s]*([A-Za-z,\s\-&]+?)(?:\n|Movie|Quality|Director|Release|Star|Year|Rating)',
        r'Genre[s]?[:\s]*([A-Za-z,\s\-&]+?)(?:\|)',
        r'Category[:\s]*([A-Za-z,\s\-&]+?)(?:\n)',
    ]
    
    for pattern in genre_patterns:
        match = re.search(pattern, page_content, re.I)
        if match:
            genre = match.group(1).strip()
            genre = re.sub(r'\s+', ' ', genre)
            genres = [g.strip().title() for g in genre.split(',') if g.strip() and len(g.strip()) > 2]
            if genres:
                return ', '.join(genres[:3])
    
    return "N/A"


def extract_duration(page_content: str) -> str:
    """Extract duration from content"""
    duration_patterns = [
        r'(?:Runtime|Duration|Time)[:\s]*(\d+\s*(?:hr?|hour)?\s*\d*\s*(?:min)?)',
        r'(\d{1,2}h\s*\d{1,2}m)',
        r'(\d+\s*min)',
        r'Duration[:\s]*(\d+)',
    ]
    
    for pattern in duration_patterns:
        match = re.search(pattern, page_content, re.I)
        if match:
            duration = match.group(1).strip()
            if duration:
                return duration
    
    return "N/A"


def generate_stars(rating) -> str:
    """Generate star rating display"""
    try:
        if isinstance(rating, str):
            rating = float(rating.replace('/10', '').strip())
        rating = max(1, min(10, rating))
        full_stars = int(rating)
        half_star = (rating - full_stars) >= 0.5
        stars = '⭐' * full_stars
        if half_star and full_stars < 10:
            stars += '✨'
        return stars
    except:
        return '⭐⭐⭐⭐⭐⭐⭐'


# =============================================================================
# CONTENT TYPE DETECTION
# =============================================================================

def is_series_content(title: str, page_content: str = "") -> bool:
    """Detect if content is a Series/Web Series/Anime Series"""
    if not title:
        return False
    
    full_text = (title + " " + page_content).lower()
    
    # Exact series phrases
    exact_series_phrases = [
        'web series', 'webseries', 'web-series',
        'tv series', 'tvseries', 'tv-series',
        'tv show', 'tvshow',
        'anime series', 'animated series',
        'mini series', 'miniseries', 'mini-series',
        'complete series', 'complete season',
        'complete all season', 'all seasons', 'all season',
        'full series', 'full season',
    ]
    
    for phrase in exact_series_phrases:
        if phrase in full_text:
            return True
    
    # Multi-season patterns
    multi_season_patterns = [
        r's0?1\s*[&\-–to]+\s*s0?[2-9]',
        r's0?1\s*,\s*s0?2',
        r'season\s*1\s*[&\-–to]+\s*season\s*[2-9]',
        r'season\s*1\s*,\s*season\s*2',
        r'\bs0?1\b.*\bs0?2\b.*\bs0?3\b',
        r'\bseason\s*1\b.*\bseason\s*2\b',
    ]
    
    for pattern in multi_season_patterns:
        if re.search(pattern, full_text, re.IGNORECASE):
            return True
    
    # Count unique seasons
    season_pattern = r'(?:\bs0?(\d{1,2})\b|season\s*(\d{1,2}))'
    matches = re.findall(season_pattern, full_text, re.IGNORECASE)
    unique_seasons = set()
    for match in matches:
        season_num = match[0] or match[1]
        if season_num:
            unique_seasons.add(int(season_num))
    
    if len(unique_seasons) >= 2:
        return True
    
    # Episode patterns
    episode_patterns = [
        r'all\s*episodes?',
        r'complete\s*episodes?',
        r'\d+\s*episodes?',
        r'episode\s*\d+\s*[-–to]+\s*\d+',
        r'ep\s*\d+\s*[-–to]+\s*ep\s*\d+',
        r's\d+e\d+',
        r'e0?1\s*[-–]\s*e\d+',
    ]
    
    for pattern in episode_patterns:
        if re.search(pattern, full_text, re.IGNORECASE):
            return True
    
    return False


def is_definitely_movie(title: str, page_content: str = "") -> bool:
    """Check if content is DEFINITELY a movie"""
    full_text = (title + " " + page_content).lower()
    
    movie_indicators = [
        'full movie', 'movie download', 'hindi movie',
        'english movie', 'bollywood movie', 'hollywood movie',
        'south movie', 'telugu movie', 'tamil movie',
        'malayalam movie', 'kannada movie', 'punjabi movie',
        'marathi movie', 'bhojpuri movie', 'dual audio movie',
        'dubbed movie', 'hd movie', '(movie)', '[movie]',
    ]
    
    for indicator in movie_indicators:
        if indicator in full_text:
            return True
    
    return False


def detect_content_type(title: str, page_content: str = "") -> str:
    """Main function to detect content type"""
    if is_definitely_movie(title, page_content):
        return 'movie'
    if is_series_content(title, page_content):
        return 'series'
    return 'movie'


# =============================================================================
# SEASON & QUALITY EXTRACTION
# =============================================================================

def extract_seasons_from_page(soup, page_content: str) -> Dict[str, Dict[str, str]]:
    """Extract season-wise download links from page"""
    seasons_data = {}
    content_div = soup.find("div", class_="entry-content") or soup
    
    quality_patterns = {
        "480p": [r'480p'],
        "720p": [r'720p(?!\s*\(?10)', r'720p\s*hd'],
        "720p 10bit": [r'720p\s*\(?10\s*bit\)?', r'720p\s*10bit'],
        "1080p": [r'1080p(?!\s*\(?10)(?!\s*hq)', r'1080p\s*hd', r'1080p\s*full\s*hd'],
        "1080p 10bit": [r'1080p\s*\(?10\s*bit\)?', r'1080p\s*10bit'],
        "1080p HQ": [r'1080p\s*hq'],
        "2160p": [r'2160p', r'4k', r'uhd'],
    }
    
    season_pattern = r'[Ss](\d{1,2})|[Ss]eason\s*(\d{1,2})'
    current_season = None
    current_quality = None
    
    all_elements = content_div.find_all(['h2', 'h3', 'h4', 'h5', 'p', 'div', 'a', 'span', 'strong', 'b'])
    
    for element in all_elements:
        text = element.get_text().strip()
        if not text:
            continue
        
        text_lower = text.lower()
        
        season_match = re.search(season_pattern, text, re.IGNORECASE)
        if season_match:
            season_num = int(season_match.group(1) or season_match.group(2))
            current_season = f"S{season_num:02d}"
        
        for quality_name, patterns in quality_patterns.items():
            for pattern in patterns:
                if re.search(pattern, text_lower):
                    current_quality = quality_name
                    break
        
        if element.name == 'a':
            href = element.get('href', '')
            download_domains = [
                'ozolinks', 'ouo.io', 'ouo.press',
                'gdflix', 'gdrive', 'gdtot',
                'hubcloud', 'hubdrive',
                'filepress', 'filebee',
                'links4u', 'link4u',
                'shrinkme', 'shorte',
                'droplink', 'dropgalaxy',
                'indishare', 'linkvertise',
                'link.', 'go.',
            ]
            
            is_download_link = any(domain in href.lower() for domain in download_domains)
            
            if is_download_link and href:
                link_text = text
                link_season_match = re.search(season_pattern, link_text, re.IGNORECASE)
                
                if link_season_match:
                    season_num = int(link_season_match.group(1) or link_season_match.group(2))
                    link_season = f"S{season_num:02d}"
                elif current_season:
                    link_season = current_season
                else:
                    link_season = "S01"
                
                link_quality = None
                for quality_name, patterns in quality_patterns.items():
                    for pattern in patterns:
                        if re.search(pattern, link_text.lower()):
                            link_quality = quality_name
                            break
                    if link_quality:
                        break
                
                if not link_quality:
                    link_quality = current_quality or "720p"
                
                if link_season not in seasons_data:
                    seasons_data[link_season] = {}
                
                seasons_data[link_season][link_quality] = href
    
    return seasons_data


def extract_movie_links(soup, page_content: str) -> Dict[str, str]:
    """Extract quality-wise download links for movies"""
    quality_links = {}
    content_div = soup.find("div", class_="entry-content") or soup
    
    quality_patterns = {
        "480p": r'480p',
        "720p": r'720p',
        "1080p": r'1080p',
        "2160p": r'(?:2160p|4k)',
    }
    
    current_quality = "720p"
    
    for element in content_div.find_all(['h2', 'h3', 'h4', 'h5', 'p', 'a', 'strong', 'span', 'div']):
        text = element.get_text().strip()
        if not text:
            continue
        
        for quality, pattern in quality_patterns.items():
            if re.search(pattern, text, re.IGNORECASE):
                current_quality = quality
                break
        
        if element.name == 'a':
            href = element.get('href', '')
            download_domains = [
                'ozolinks', 'ouo.', 'gdflix', 'gdrive', 'hubcloud',
                'filepress', 'links', 'droplink', 'link.',
            ]
            
            is_download_link = any(domain in href.lower() for domain in download_domains)
            
            if is_download_link and href:
                link_quality = current_quality
                for quality, pattern in quality_patterns.items():
                    if re.search(pattern, text, re.IGNORECASE):
                        link_quality = quality
                        break
                
                if link_quality not in quality_links:
                    quality_links[link_quality] = href
    
    if not quality_links:
        quality_links["720p"] = ""
    
    return quality_links


def sort_qualities(qualities: List[str]) -> List[str]:
    """Sort qualities in order: 480p → 720p → 1080p → 2160p"""
    priority = ["480p", "720p", "720p 10bit", "1080p", "1080p 10bit", "1080p HQ", "2160p", "4K"]
    
    def get_priority(q):
        q_clean = q.strip().lower()
        for i, p in enumerate(priority):
            if p.lower() in q_clean or q_clean in p.lower():
                return i
        return 99
    
    return sorted(qualities, key=get_priority)


def get_seasons_list(seasons_data: Dict) -> List[str]:
    """Get sorted list of seasons"""
    return sorted(seasons_data.keys(), key=lambda x: int(re.search(r'\d+', x).group() if re.search(r'\d+', x) else 0))


# =============================================================================
# SCRAPER FUNCTIONS
# =============================================================================

def search_bollyflix(query: str) -> List[dict]:
    """Search movies/series on BollyFlix"""
    try:
        log_info(f"Searching: {query}")
        
        fake_headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
            "Referer": "https://bollyflix.do/",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Sec-Fetch-User": "?1"
        }
        
        url = f"https://bollyflix.do/?s={query.replace(' ', '+')}"
        response = requests.get(url, headers=fake_headers, timeout=20)
        response.encoding = response.apparent_encoding
        
        if response.status_code != 200:
            log_error(f"Search failed: HTTP {response.status_code}")
            return []
        
        soup = BeautifulSoup(response.content, "html.parser")
        results = []
        articles = soup.find_all("article", limit=MAX_SEARCH_RESULTS)
        
        if not articles:
            if "Cloudflare" in response.text or "Attention Required" in response.text:
                log_error("Bot is being blocked by Cloudflare")
            else:
                log_warning(f"No results found for '{query}'")
        
        for article in articles:
            try:
                title_tag = article.find("h2") or article.find("h3") or article.find("h4")
                link_tag = article.find("a", href=True)
                
                if not (title_tag and link_tag):
                    continue
                
                article_url = link_tag.get("href", "")
                if not article_url:
                    continue
                
                raw_title = title_tag.get_text().strip()
                
                poster = ""
                img_tag = article.find("img")
                
                if img_tag:
                    poster = (
                        img_tag.get("data-src", "") or
                        img_tag.get("data-lazy-src", "") or
                        img_tag.get("src", "")
                    )
                    
                    if not poster:
                        srcset = img_tag.get("srcset", "")
                        if srcset:
                            poster = srcset.split(",")[0].split(" ")[0]
                
                if not poster:
                    for div in article.find_all(["div", "figure", "a"]):
                        style = div.get("style", "")
                        if "url(" in style:
                            match = re.search(r'url\(["\']?([^"\')\s]+)', style)
                            if match:
                                poster = match.group(1)
                                break
                
                if poster and poster.startswith("//"):
                    poster = "https:" + poster
                
                results.append({
                    "title": raw_title,
                    "clean_title": clean_title(raw_title),
                    "url": article_url,
                    "poster": poster
                })
                
            except Exception as e:
                log_warning(f"Parse article error: {e}")
                continue
        
        log_info(f"Search complete: {len(results)} results")
        return results
        
    except requests.exceptions.Timeout:
        log_error("Search timeout!")
        return []
    except Exception as e:
        log_error(f"Search error: {e}")
        return []


def scrape_content(url: str, poster_from_search: str = "") -> Optional[dict]:
    """Scrape movie/series details from BollyFlix page"""
    try:
        log_info(f"Scraping: {url[:60]}...")
        
        fake_headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Referer": "https://bollyflix.do/",
        }
        
        response = requests.get(url, headers=fake_headers, timeout=20)
        response.encoding = response.apparent_encoding
        
        if response.status_code != 200:
            log_error(f"Scrape failed: HTTP {response.status_code}")
            return None
        
        soup = BeautifulSoup(response.content, "html.parser")
        page_text = soup.get_text()
        
        content = {
            "url": url,
            "title": "",
            "clean_title": "",
            "year": "N/A",
            "genre": "N/A",
            "duration": "N/A",
            "rating": "7.5",
            "poster": poster_from_search,
            "is_series": False,
            "seasons": {},
            "qualities": [],
            "download_links": {}
        }
        
        title_tag = (
            soup.find("h1", class_="entry-title") or
            soup.find("h1", class_="title") or
            soup.find("h1")
        )
        
        if title_tag:
            raw_title = title_tag.get_text().strip()
            content["title"] = raw_title
            content["clean_title"] = clean_title(raw_title)
        else:
            content["clean_title"] = "Unknown Title"
        
        if not content["poster"]:
            featured = soup.find("div", class_="featured-image") or soup.find("div", class_="post-thumbnail")
            if featured:
                img = featured.find("img")
                if img:
                    content["poster"] = img.get("data-src", "") or img.get("src", "")
            
            if not content["poster"]:
                og_image = soup.find("meta", property="og:image")
                if og_image:
                    content["poster"] = og_image.get("content", "")
        
        if content["poster"] and content["poster"].startswith("//"):
            content["poster"] = "https:" + content["poster"]
        
        content["year"] = extract_year(content["title"], page_text)
        content["rating"] = extract_rating(soup, page_text)
        content["genre"] = extract_genre(page_text)
        content["duration"] = extract_duration(page_text)
        
        content_type = detect_content_type(content["title"], page_text)
        content["is_series"] = (content_type == "series")
        
        if content["is_series"]:
            content["seasons"] = extract_seasons_from_page(soup, page_text)
            all_qualities = set()
            for season_data in content["seasons"].values():
                all_qualities.update(season_data.keys())
            content["qualities"] = sort_qualities(list(all_qualities))
            log_info(f"Series: {content['clean_title']} | Seasons: {list(content['seasons'].keys())}")
        else:
            content["download_links"] = extract_movie_links(soup, page_text)
            content["qualities"] = sort_qualities(list(content["download_links"].keys()))
            log_info(f"Movie: {content['clean_title']} | Qualities: {content['qualities']}")
        
        if not content["qualities"]:
            content["qualities"] = ["720p"]
            if not content["is_series"]:
                content["download_links"]["720p"] = url
        
        return content
        
    except requests.exceptions.Timeout:
        log_error("Scrape timeout!")
        return None
    except Exception as e:
        log_error(f"Scrape error: {e}")
        return None


# =============================================================================
# ENI's ULTRA BYPASS SYSTEM (INTEGRATED)
# =============================================================================

# Check for undetected_chromedriver
UC_AVAILABLE = False
try:
    import undetected_chromedriver as uc
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    UC_AVAILABLE = True
    log_success("undetected_chromedriver ready")
except ImportError:
    log_warning("undetected_chromedriver not installed - bypass will use fallback")

# Check for Pyrogram
PYROGRAM_AVAILABLE = False
try:
    from pyrogram import Client
    from pyrogram.errors import FloodWait
    from pyrogram.types import Message
    PYROGRAM_AVAILABLE = True
    log_success("pyrogram ready")
except ImportError:
    log_warning("pyrogram not installed - file intercept disabled")


class OzolinksNuker:
    """
    OzoLinks Bypass using Timer Nuke + LocalStorage Extract
    Speed: ~10 seconds (vs 30-60 seconds normal)
    """
    
    def __init__(self):
        self.driver = None
    
    def _create_browser(self):
        """Create stealth browser instance"""
        if not UC_AVAILABLE:
            return None
        
        options = uc.ChromeOptions()
        
        chrome_path = get_chrome_path()
        if chrome_path:
            options.binary_location = chrome_path
            log_info(f"Using Chrome: {chrome_path}")
        
        # Speed optimizations
        options.add_argument('--headless=new')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-gpu')
        options.add_argument('--blink-settings=imagesEnabled=false')
        options.add_argument('--disable-extensions')
        options.add_argument('--disable-notifications')
        options.add_argument('--window-size=1920,1080')
        options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
        
        try:
            return uc.Chrome(options=options)
        except Exception as e:
            log_error(f"Browser creation failed: {e}")
            return None
    
    def bypass(self, url: str) -> Optional[str]:
        """Bypass OzoLinks and return FastDL/GDFlix URL"""
        if not UC_AVAILABLE:
            log_error("Chrome driver not available!")
            return None
        
        start_time = time.time()
        log_working("STAGE 1: OzoLinks Bypass (Timer Nuke)")
        log_info(f"URL: {url[:60]}...")
        
        try:
            self.driver = self._create_browser()
            if not self.driver:
                return None
            
            # Load page
            log_waiting("Loading OzoLinks page...")
            self.driver.get(url)
            time.sleep(2)
            
            # Wait for redirect
            for _ in range(30):
                current = self.driver.current_url
                if "ozolinks" not in current.lower():
                    log_info(f"Redirected to: {current[:50]}...")
                    break
                time.sleep(0.1)
            
            # TIMER NUKE - The magic!
            log_working("🔥 NUKING TIMER...")
            self.driver.execute_script("""
                // Kill all timers instantly
                for(var i=1; i<99999; i++) {
                    try { clearInterval(i); } catch(e) {}
                    try { clearTimeout(i); } catch(e) {}
                }
                
                // Force timer variables to 0
                var timerVars = ['countdown', 'timer', 'seconds', 'timeLeft', 'count', 'sec', 'time'];
                timerVars.forEach(function(v) {
                    try { window[v] = 0; } catch(e) {}
                    try { eval(v + ' = 0'); } catch(e) {}
                });
                
                // Force generator functions
                var genFuncs = ['wpsafegenerate', 'wpsafehuman', 'wpgenlink', 'generateLink', 'showLink', 'getLink'];
                genFuncs.forEach(function(f) {
                    try { if(typeof window[f] === 'function') window[f](); } catch(e) {}
                });
                
                // Click verification buttons
                var btnTexts = ['continue', 'verify', 'get link', 'click here', 'proceed', 'i am human'];
                document.querySelectorAll('button, a, input[type="button"], input[type="submit"], img').forEach(function(el) {
                    var text = (el.innerText || el.value || el.alt || '').toLowerCase();
                    btnTexts.forEach(function(t) {
                        if(text.includes(t)) {
                            try { el.click(); } catch(e) {}
                        }
                    });
                });
            """)
            
            time.sleep(1)
            
            # Extract URL from localStorage
            log_waiting("Extracting from localStorage...")
            final_url = None
            
            for _ in range(50):
                # Method 1: soralinklite key
                try:
                    data = self.driver.execute_script("return localStorage.getItem('soralinklite');")
                    if data:
                        vault = json.loads(data)
                        for key in vault:
                            if isinstance(vault[key], dict) and 'link' in vault[key]:
                                final_url = base64.b64decode(vault[key]['link']).decode()
                                break
                except:
                    pass
                
                # Method 2: Check current URL
                if not final_url:
                    current = self.driver.current_url
                    if any(x in current.lower() for x in ['fastdl', 'gdflix', 'hubcloud', 'filepress']):
                        final_url = current
                
                # Method 3: Check page links
                if not final_url:
                    try:
                        links = self.driver.execute_script("""
                            var l=[]; document.querySelectorAll('a').forEach(function(a){
                                if(a.href && (a.href.includes('fastdl')||a.href.includes('gdflix')||a.href.includes('hubcloud')))
                                    l.push(a.href);
                            }); return l;
                        """)
                        if links:
                            final_url = links[0]
                    except:
                        pass
                
                if final_url:
                    break
                time.sleep(0.1)
            
            elapsed = round(time.time() - start_time, 2)
            
            if final_url:
                log_success(f"Stage 1 complete in {elapsed}s")
                log_info(f"Got URL: {final_url[:60]}...")
                return final_url
            else:
                log_error(f"Failed to extract URL after {elapsed}s")
                return None
                
        except Exception as e:
            log_error(f"OzoLinks bypass error: {e}")
            return None
        finally:
            if self.driver:
                try:
                    self.driver.quit()
                except:
                    pass


class ChainExtractor:
    """Extract Telegram link from FastDL/GDFlix"""
    
    def __init__(self):
        self.driver = None
    
    def _create_browser(self):
        if not UC_AVAILABLE:
            return None
        
        options = uc.ChromeOptions()
        chrome_path = get_chrome_path()
        if chrome_path:
            options.binary_location = chrome_path
        
        options.add_argument('--headless=new')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--blink-settings=imagesEnabled=false')
        options.add_argument('--window-size=1920,1080')
        
        try:
            return uc.Chrome(options=options)
        except:
            return None
    
    def extract(self, url: str) -> Optional[str]:
        """Extract Telegram link from FastDL/GDFlix"""
        if not UC_AVAILABLE:
            return None
        
        start_time = time.time()
        log_working("STAGE 2: Extracting Telegram Link")
        log_info(f"URL: {url[:60]}...")
        
        try:
            self.driver = self._create_browser()
            if not self.driver:
                return None
            
            self.driver.get(url)
            time.sleep(2)
            
            telegram_link = None
            
            for attempt in range(3):
                log_waiting(f"Attempt {attempt + 1}: Scanning...")
                
                # Find telegram links
                try:
                    links = self.driver.execute_script("""
                        var tg=[];
                        document.querySelectorAll('a').forEach(function(a){
                            if(a.href && a.href.includes('t.me') && a.href.includes('start='))
                                tg.push(a.href);
                            if(a.href && a.href.includes('filesgram.site'))
                                tg.push(a.href);
                        });
                        // Check source
                        var m=document.body.innerHTML.match(/https?:\\/\\/t\\.me\\/[^"'\\s]+start=[^"'\\s]+/g);
                        if(m) tg=tg.concat(m);
                        return [...new Set(tg)];
                    """)
                    
                    if links:
                        telegram_link = links[0]
                        # Convert filesgram
                        if 'filesgram' in telegram_link:
                            s = re.search(r'start=([^&]+)', telegram_link)
                            b = re.search(r'bot=([^&]+)', telegram_link)
                            if s and b:
                                telegram_link = f"https://t.me/{b.group(1)}?start={s.group(1)}"
                        break
                except:
                    pass
                
                # Click buttons
                try:
                    self.driver.execute_script("""
                        document.querySelectorAll('a,button').forEach(function(el){
                            var t=(el.innerText||'').toLowerCase();
                            if(t.includes('download')||t.includes('telegram')||t.includes('get')||t.includes('fast'))
                                try{el.click();}catch(e){}
                        });
                    """)
                except:
                    pass
                
                time.sleep(2)
            
            elapsed = round(time.time() - start_time, 2)
            
            if telegram_link:
                log_success(f"Stage 2 complete in {elapsed}s")
                log_info(f"Telegram Link: {telegram_link}")
                return telegram_link
            else:
                log_warning("No Telegram link found")
                return None
                
        except Exception as e:
            log_error(f"Chain extraction error: {e}")
            return None
        finally:
            if self.driver:
                try:
                    self.driver.quit()
                except:
                    pass


class TelegramInterceptor:
    """Intercept file from Telegram bot using Pyrogram"""
    
    def __init__(self):
        self.client: Optional[Client] = None
        self.initialized = False
    
    async def initialize(self) -> bool:
        if not PYROGRAM_AVAILABLE:
            log_error("Pyrogram not installed!")
            return False
        
        if self.initialized:
            return True
        
        try:
            log_working("Initializing Telegram userbot...")
            self.client = Client(SESSION_NAME, api_id=API_ID, api_hash=API_HASH)
            await self.client.start()
            me = await self.client.get_me()
            log_success(f"Logged in as: {me.first_name}")
            self.initialized = True
            return True
        except Exception as e:
            log_error(f"Telegram init error: {e}")
            return False
    
    async def intercept(self, telegram_link: str) -> Optional[Dict]:
        """Send /start to bot and intercept file"""
        log_working("STAGE 3: Telegram File Intercept")
        
        # Parse link
        match = re.search(r't\.me/([^/?]+)\?start=([^&\s]+)', telegram_link)
        if not match:
            log_error("Invalid Telegram link!")
            return None
        
        bot = match.group(1)
        start_param = match.group(2)
        
        log_info(f"Bot: @{bot}")
        log_info(f"Param: {start_param[:30]}...")
        
        try:
            # Send start command
            log_waiting(f"Sending /start to @{bot}...")
            await self.client.send_message(bot, f"/start {start_param}")
            
            # Wait for file
            log_waiting("Waiting for file...")
            start_time = time.time()
            
            while time.time() - start_time < BOT_RESPONSE_TIMEOUT:
                try:
                    async for msg in self.client.get_chat_history(bot, limit=5):
                        if msg.document or msg.video or msg.audio:
                            if msg.date and (time.time() - msg.date.timestamp()) < 120:
                                file_info = self._get_file_info(msg)
                                if file_info:
                                    log_success("File intercepted!")
                                    return file_info
                except FloodWait as e:
                    await asyncio.sleep(e.value)
                except:
                    pass
                
                await asyncio.sleep(2)
            
            log_error("Timeout waiting for file!")
            return None
            
        except Exception as e:
            log_error(f"Intercept error: {e}")
            return None
    
    def _get_file_info(self, msg) -> Optional[Dict]:
        """Extract file info from message"""
        try:
            info = {'message': msg, 'message_id': msg.id, 'chat_id': msg.chat.id}
            
            if msg.document:
                info['file_type'] = 'document'
                info['file_name'] = msg.document.file_name or 'file'
                info['file_size'] = msg.document.file_size or 0
                info['file_id'] = msg.document.file_id
            elif msg.video:
                info['file_type'] = 'video'
                info['file_name'] = msg.video.file_name or 'video.mp4'
                info['file_size'] = msg.video.file_size or 0
                info['file_id'] = msg.video.file_id
            elif msg.audio:
                info['file_type'] = 'audio'
                info['file_name'] = msg.audio.file_name or 'audio.mp3'
                info['file_size'] = msg.audio.file_size or 0
                info['file_id'] = msg.audio.file_id
            else:
                return None
            
            info['size_human'] = format_size(info['file_size'])
            log_info(f"File: {info['file_name']} ({info['size_human']})")
            return info
        except:
            return None
    
    async def forward_to_user(self, file_info: Dict, user_id: int, caption: str = None) -> bool:
        """Forward file to user"""
        try:
            msg = file_info.get('message')
            if not msg:
                return False
            
            if caption:
                await self.client.copy_message(
                    chat_id=user_id,
                    from_chat_id=msg.chat.id,
                    message_id=msg.id,
                    caption=caption
                )
            else:
                await self.client.forward_messages(
                    chat_id=user_id,
                    from_chat_id=msg.chat.id,
                    message_ids=msg.id
                )
            
            log_success(f"File sent to user {user_id}")
            return True
        except Exception as e:
            log_error(f"Forward error: {e}")
            return False
    
    async def save_to_database(self, file_info: Dict) -> bool:
        """Save file to database channel"""
        try:
            msg = file_info.get('message')
            if not msg:
                return False
            
            await msg.forward(DATABASE_CHANNEL_ID)
            log_success("Saved to database!")
            return True
        except Exception as e:
            log_error(f"Database save error: {e}")
            return False
    
    async def close(self):
        if self.client:
            try:
                await self.client.stop()
            except:
                pass


# Global bypass instances
ozolinks_nuker = OzolinksNuker()
chain_extractor = ChainExtractor()
telegram_interceptor = TelegramInterceptor()


def full_bypass_with_retry(url: str, max_retries: int = MAX_RETRIES) -> Dict[str, Any]:
    """
    Main bypass function - called from bot handlers
    
    Returns:
        {
            'success': bool,
            'telegram_link': str or None,
            'gdflix_url': str or None,
            'fastdl_url': str or None,
            'error': str or None
        }
    """
    result = {
        'success': False,
        'telegram_link': None,
        'gdflix_url': None,
        'fastdl_url': None,
        'error': None
    }
    
    # Check cache first
    cache_key = hashlib.md5(url.encode()).hexdigest()[:16]
    cached = db.get_cache(cache_key)
    if cached:
        log_success(f"Cache hit! Using cached URL")
        result['success'] = True
        if 't.me' in cached:
            result['telegram_link'] = cached
        elif 'gdflix' in cached.lower():
            result['gdflix_url'] = cached
        else:
            result['fastdl_url'] = cached
        return result
    
    for attempt in range(max_retries):
        log_info(f"Bypass attempt {attempt + 1}/{max_retries}")
        
        try:
            current_url = url
            
            # Stage 1: OzoLinks bypass
            if 'ozolinks' in url.lower() or 'ouo' in url.lower():
                fastdl = ozolinks_nuker.bypass(url)
                
                if fastdl:
                    result['fastdl_url'] = fastdl
                    current_url = fastdl
                    
                    if 'gdflix' in fastdl.lower():
                        result['gdflix_url'] = fastdl
                else:
                    continue  # Retry
            
            # Stage 2: Extract Telegram link
            if 't.me' not in current_url.lower():
                tg_link = chain_extractor.extract(current_url)
                
                if tg_link:
                    result['telegram_link'] = tg_link
                    result['success'] = True
                    
                    # Cache the result
                    db.set_cache(cache_key, tg_link)
                    return result
                else:
                    # Return fastdl/gdflix as fallback
                    if result['gdflix_url'] or result['fastdl_url']:
                        result['success'] = True
                        db.set_cache(cache_key, result['gdflix_url'] or result['fastdl_url'])
                        return result
            else:
                result['telegram_link'] = current_url
                result['success'] = True
                return result
            
            # Direct FastDL/GDFlix URL
            if any(x in url.lower() for x in ['fastdl', 'gdflix', 'hubcloud']):
                if 'gdflix' in url.lower():
                    result['gdflix_url'] = url
                else:
                    result['fastdl_url'] = url
                
                tg_link = chain_extractor.extract(url)
                if tg_link:
                    result['telegram_link'] = tg_link
                
                result['success'] = True
                return result
                
        except Exception as e:
            result['error'] = str(e)
            log_error(f"Attempt {attempt + 1} failed: {e}")
        
        if attempt < max_retries - 1:
            time.sleep(RETRY_DELAY)
    
    result['error'] = "All bypass attempts failed"
    return result


# =============================================================================
# BOT HANDLERS
# =============================================================================

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command"""
    user = update.effective_user
    user_id = user.id
    
    log_info(f"User {user_id} started bot")
    
    # Add user to database
    db.add_user(user_id, user.username, user.first_name)
    
    # Clear session
    user_sessions.pop(user_id, None)
    
    # Check owner login
    if is_owner(user_id):
        if not owner_login_status.get(user_id, False):
            user_sessions[user_id] = {"state": "awaiting_login"}
            login_attempts[user_id] = 0
            await update.message.reply_text(OWNER_LOGIN_MESSAGE)
            return
    
    welcome_text = WELCOME_MESSAGE.format(name=user.first_name, user_id=user_id)
    await update.message.reply_text(welcome_text, parse_mode="Markdown")


async def handle_login(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """Handle owner password login"""
    user_id = update.effective_user.id
    password = update.message.text.strip()
    
    try:
        await update.message.delete()
    except:
        pass
    
    if password == ADMIN_PASSWORD:
        owner_login_status[user_id] = True
        user_sessions.pop(user_id, None)
        login_attempts.pop(user_id, None)
        
        log_success(f"Owner {user_id} logged in!")
        
        await context.bot.send_message(chat_id=update.effective_chat.id, text=LOGIN_SUCCESS_MESSAGE)
        
        welcome_text = WELCOME_MESSAGE.format(name=update.effective_user.first_name, user_id=user_id)
        await context.bot.send_message(chat_id=update.effective_chat.id, text=welcome_text, parse_mode="Markdown")
        
        return True
    else:
        attempts = login_attempts.get(user_id, 0) + 1
        login_attempts[user_id] = attempts
        
        if attempts >= MAX_LOGIN_ATTEMPTS:
            owner_login_status[user_id] = False
            user_sessions.pop(user_id, None)
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text="🚫 Too many failed attempts!\n\nPlease try again later with /start"
            )
            log_failed(f"Owner {user_id} failed login after {attempts} attempts!")
            return False
        
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=LOGIN_FAILED_MESSAGE.format(attempt=attempts)
        )
        return False


async def search_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle movie/series search"""
    query = update.message.text.strip()
    user_id = update.effective_user.id
    
    # Check owner login
    if is_owner(user_id) and not owner_login_status.get(user_id, False):
        session = user_sessions.get(user_id, {})
        if session.get("state") == "awaiting_login":
            await handle_login(update, context)
            return
    
    # Check banned
    if db.is_banned(user_id):
        await update.message.reply_text("🚫 You are banned from using this bot!")
        return
    
    if len(query) < 2:
        await update.message.reply_text("❌ Too short! Type at least 2 characters.")
        return
    
    if query.isdigit():
        await number_handler(update, context)
        return
    
    db.increment_searches(user_id)
    db.add_search(user_id, query, 0)
    
    msg = await update.message.reply_text(f"🔍 Searching: {query}...")
    
    results = search_bollyflix(query)
    
    if not results:
        await msg.edit_text(f"❌ No results for: {query}\n\n👇 Try another name:")
        return
    
    user_sessions[user_id] = {
        "results": results,
        "query": query,
        "state": "select_content"
    }
    
    text = f"""🔍 **SEARCH RESULTS**

🔎 Query: `{query}`
📊 Found: {len(results)} results

"""
    
    for i, r in enumerate(results[:8], 1):
        title = r['clean_title'][:45]
        text += f"🎬 **{i}.** {title}\n\n"
    
    text += f"\n👇 **Type number (1-{min(len(results), 8)}) to select:**"
    
    await msg.edit_text(text, parse_mode="Markdown")


async def show_content_info(update: Update, context: ContextTypes.DEFAULT_TYPE, url: str, poster: str, is_callback: bool = False):
    """Show movie or series info with poster"""
    if is_callback:
        query = update.callback_query
        user_id = query.from_user.id
        chat_id = query.message.chat_id
        msg = await context.bot.send_message(chat_id=chat_id, text="⏳ Loading details...")
    else:
        user_id = update.effective_user.id
        chat_id = update.effective_chat.id
        msg = await update.message.reply_text("⏳ Loading details...")
    
    content = scrape_content(url, poster)
    
    if not content:
        await msg.edit_text("❌ Failed to load content! Please try again.")
        return
    
    user_sessions[user_id] = {"content": content, "state": "confirm_download"}
    
    if content["is_series"]:
        seasons_list = get_seasons_list(content["seasons"])
        seasons_count = len(seasons_list)
        seasons_display = ", ".join(seasons_list) if seasons_count <= 5 else f"{seasons_list[0]} - {seasons_list[-1]}"
        
        all_qualities = set()
        for season_data in content["seasons"].values():
            all_qualities.update(season_data.keys())
        quality_display = " | ".join(sort_qualities(list(all_qualities)))
        
        caption = f"""📺 **{content['clean_title']}**

📊 **Series Info:**
├ 📅 Year: {content['year']}
├ 🎭 Genre: {content['genre']}
├ ⭐ Rating: {content['rating']}/10
├ 📁 Seasons: {seasons_count}
└ 🎬 Available: {seasons_display}

📊 **Quality:** {quality_display}

👇 **Click to continue:**"""
    else:
        stars = generate_stars(content['rating'])
        quality_display = " | ".join(content['qualities']) if content['qualities'] else "720p"
        
        caption = f"""🎬 **{content['clean_title']}**

📊 **Movie Info:**
├ 📅 Year: {content['year']}
├ 🎭 Genre: {content['genre']}
├ ⏱️ Duration: {content['duration']}
├ ⭐ Rating: {content['rating']}/10 {stars}
└ 📊 Quality: {quality_display}

👇 **Click to continue:**"""
    
    keyboard = [
        [InlineKeyboardButton("✅ Yes, Download", callback_data="confirm_yes")],
        [InlineKeyboardButton("❌ Cancel", callback_data="cancel")]
    ]
    
    await msg.delete()
    
    if poster:
        try:
            await context.bot.send_photo(
                chat_id=chat_id,
                photo=poster,
                caption=caption,
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode="Markdown"
            )
        except:
            await context.bot.send_message(
                chat_id=chat_id,
                text=caption,
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode="Markdown"
            )
    else:
        await context.bot.send_message(
            chat_id=chat_id,
            text=caption,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="Markdown"
        )


async def show_movie_quality_buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show quality selection buttons for movie"""
    query = update.callback_query
    user_id = query.from_user.id
    
    if user_id not in user_sessions or "content" not in user_sessions[user_id]:
        await query.answer(ERROR_SESSION_EXPIRED, show_alert=True)
        return
    
    content = user_sessions[user_id]["content"]
    user_sessions[user_id]["state"] = "select_quality"
    
    keyboard = []
    quality_icons = {"480p": "📱", "720p": "💻", "720p 10bit": "💻", "1080p": "🖥️", "1080p 10bit": "🖥️", "1080p HQ": "🖥️", "2160p": "📺", "4K": "📺"}
    
    for quality in content["qualities"]:
        icon = quality_icons.get(quality, "📥")
        keyboard.append([InlineKeyboardButton(f"{icon} {quality}", callback_data=f"movie_quality_{quality}")])
    
    keyboard.append([InlineKeyboardButton("❌ Cancel", callback_data="cancel")])
    
    caption = f"""🎬 **{content['clean_title']}**

📥 **Select Quality:**

Choose your preferred quality below:"""
    
    try:
        if query.message.photo:
            await query.edit_message_caption(caption=caption, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
        else:
            await query.edit_message_text(text=caption, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
    except Exception as e:
        log_error(f"Edit message error: {e}")


async def show_season_buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show season selection buttons for series"""
    query = update.callback_query
    user_id = query.from_user.id
    
    if user_id not in user_sessions or "content" not in user_sessions[user_id]:
        await query.answer(ERROR_SESSION_EXPIRED, show_alert=True)
        return
    
    content = user_sessions[user_id]["content"]
    user_sessions[user_id]["state"] = "select_season"
    
    seasons_list = get_seasons_list(content["seasons"])
    
    if not seasons_list:
        await query.answer("❌ No seasons found!", show_alert=True)
        return
    
    keyboard = []
    
    if len(seasons_list) <= 6:
        for season in seasons_list:
            keyboard.append([InlineKeyboardButton(f"📁 {season}", callback_data=f"season_{season}")])
    else:
        for i in range(0, len(seasons_list), 2):
            row = [InlineKeyboardButton(f"📁 {seasons_list[i]}", callback_data=f"season_{seasons_list[i]}")]
            if i + 1 < len(seasons_list):
                row.append(InlineKeyboardButton(f"📁 {seasons_list[i+1]}", callback_data=f"season_{seasons_list[i+1]}"))
            keyboard.append(row)
    
    keyboard.append([InlineKeyboardButton("❌ Cancel", callback_data="cancel")])
    
    caption = f"""📺 **{content['clean_title']}**

📁 **Select Season:**

Choose season to download:"""
    
    try:
        if query.message.photo:
            await query.edit_message_caption(caption=caption, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
        else:
            await query.edit_message_text(text=caption, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
    except Exception as e:
        log_error(f"Edit message error: {e}")


async def show_season_quality_buttons(update: Update, context: ContextTypes.DEFAULT_TYPE, season: str):
    """Show quality buttons for selected season"""
    query = update.callback_query
    user_id = query.from_user.id
    
    if user_id not in user_sessions or "content" not in user_sessions[user_id]:
        await query.answer(ERROR_SESSION_EXPIRED, show_alert=True)
        return
    
    content = user_sessions[user_id]["content"]
    user_sessions[user_id]["state"] = "select_season_quality"
    user_sessions[user_id]["selected_season"] = season
    
    season_data = content["seasons"].get(season, {})
    qualities = sort_qualities(list(season_data.keys()))
    
    if not qualities:
        await query.answer("❌ No qualities found for this season!", show_alert=True)
        return
    
    keyboard = []
    quality_icons = {"480p": "📱", "720p": "💻", "720p 10bit": "💻", "1080p": "🖥️", "1080p 10bit": "🖥️", "1080p HQ": "🖥️", "2160p": "📺", "4K": "📺"}
    
    for quality in qualities:
        icon = quality_icons.get(quality, "📥")
        keyboard.append([InlineKeyboardButton(f"{icon} {quality}", callback_data=f"series_quality_{quality}")])
    
    keyboard.append([InlineKeyboardButton("🔙 Back to Seasons", callback_data="back_to_seasons")])
    keyboard.append([InlineKeyboardButton("❌ Cancel", callback_data="cancel")])
    
    caption = f"""📺 **{content['clean_title']}** - **{season}**

📥 **Select Quality:**

Choose quality for {season}:"""
    
    try:
        if query.message.photo:
            await query.edit_message_caption(caption=caption, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
        else:
            await query.edit_message_text(text=caption, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
    except Exception as e:
        log_error(f"Edit message error: {e}")


async def process_movie_download(update: Update, context: ContextTypes.DEFAULT_TYPE, quality: str):
    """Process movie download with ENI's Ultra Bypass"""
    query = update.callback_query
    user_id = query.from_user.id
    chat_id = query.message.chat_id
    
    if user_id not in user_sessions or "content" not in user_sessions[user_id]:
        await query.answer(ERROR_SESSION_EXPIRED, show_alert=True)
        return
    
    content = user_sessions[user_id]["content"]
    
    download_url = content["download_links"].get(quality, "")
    if not download_url:
        download_url = content["url"]
    
    db.increment_downloads(user_id)
    db.add_download(user_id, content["clean_title"], quality, "movie")
    
    try:
        await query.message.delete()
    except:
        pass
    
    # Progress message
    msg = await context.bot.send_message(
        chat_id=chat_id,
        text=f"⏳ **Fetching link...**\n\n🎬 {content['clean_title']}\n📊 Quality: {quality}",
        parse_mode="Markdown"
    )
    
    final_url = download_url
    bypass_success = False
    telegram_link = None
    
    try:
        await msg.edit_text(
            f"🔄 **Bypassing protection...**\n\n🎬 {content['clean_title']}\n📊 Quality: {quality}\n\n⚡ Using ENI's Ultra Bypass (Timer Nuke)",
            parse_mode="Markdown"
        )
        
        # Run bypass in executor
        loop = asyncio.get_event_loop()
        bypass_result = await loop.run_in_executor(None, full_bypass_with_retry, download_url)
        
        if bypass_result and bypass_result.get("success"):
            telegram_link = bypass_result.get("telegram_link")
            gdflix_url = bypass_result.get("gdflix_url")
            fastdl_url = bypass_result.get("fastdl_url")
            
            if telegram_link:
                final_url = telegram_link
                bypass_success = True
                log_success(f"Got Telegram link: {telegram_link[:50]}...")
            elif gdflix_url:
                final_url = gdflix_url
                bypass_success = True
                log_success(f"Got GDFlix URL: {gdflix_url[:50]}...")
            elif fastdl_url:
                final_url = fastdl_url
                bypass_success = True
        
        await msg.edit_text(
            f"📥 **Generating download...**\n\n🎬 {content['clean_title']}\n📊 Quality: {quality}",
            parse_mode="Markdown"
        )
        
        await asyncio.sleep(1)
        
    except Exception as e:
        log_error(f"Processing error: {e}")
    
    try:
        await msg.delete()
    except:
        pass
    
    # Validate URL
    if not final_url or not isinstance(final_url, str) or not final_url.startswith("http"):
        final_url = download_url if download_url.startswith("http") else content["url"]
    
    # Final message
    stars = generate_stars(content['rating'])
    
    if bypass_success and telegram_link:
        status_text = "✅ **DOWNLOAD READY!**"
        link_text = "📥 Get File via Telegram"
    elif bypass_success:
        status_text = "✅ **LINK READY!**"
        link_text = "📥 Download Now"
    else:
        status_text = "✅ **LINK READY!**"
        link_text = "📥 Get Download Link"
    
    final_caption = f"""{status_text}

🎬 **{content['clean_title']}**

📊 **Details:**
├ 📅 Year: {content['year']}
├ 🎭 Genre: {content['genre']}
├ ⏱️ Duration: {content['duration']}
├ ⭐ Rating: {content['rating']}/10 {stars}
└ 📊 Quality: {quality}

⚠️ Link expires in 24 hours!

🎉 **Enjoy your movie!**

👇 Type another movie name to search:"""
    
    keyboard = [[InlineKeyboardButton(link_text, url=final_url)]]
    
    if content["poster"]:
        try:
            await context.bot.send_photo(
                chat_id=chat_id,
                photo=content["poster"],
                caption=final_caption,
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode="Markdown"
            )
        except:
            await context.bot.send_message(
                chat_id=chat_id,
                text=final_caption,
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode="Markdown"
            )
    else:
        await context.bot.send_message(
            chat_id=chat_id,
            text=final_caption,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="Markdown"
        )
    
    user_sessions.pop(user_id, None)
    log_success(f"Movie download complete: {content['clean_title']} ({quality})")


async def process_series_download(update: Update, context: ContextTypes.DEFAULT_TYPE, quality: str):
    """Process series download with ENI's Ultra Bypass"""
    query = update.callback_query
    user_id = query.from_user.id
    chat_id = query.message.chat_id
    
    if user_id not in user_sessions or "content" not in user_sessions[user_id]:
        await query.answer(ERROR_SESSION_EXPIRED, show_alert=True)
        return
    
    content = user_sessions[user_id]["content"]
    season = user_sessions[user_id].get("selected_season", "S01")
    
    season_data = content["seasons"].get(season, {})
    download_url = season_data.get(quality, "")
    if not download_url:
        download_url = content["url"]
    
    db.increment_downloads(user_id)
    db.add_download(user_id, f"{content['clean_title']} {season}", quality, "series")
    
    try:
        await query.message.delete()
    except:
        pass
    
    msg = await context.bot.send_message(
        chat_id=chat_id,
        text=f"⏳ **Fetching link...**\n\n📺 {content['clean_title']}\n📁 {season}\n📊 Quality: {quality}",
        parse_mode="Markdown"
    )
    
    final_url = download_url
    bypass_success = False
    telegram_link = None
    
    try:
        await msg.edit_text(
            f"🔄 **Bypassing protection...**\n\n📺 {content['clean_title']}\n📁 {season}\n📊 Quality: {quality}\n\n⚡ Using ENI's Ultra Bypass (Timer Nuke)",
            parse_mode="Markdown"
        )
        
        loop = asyncio.get_event_loop()
        bypass_result = await loop.run_in_executor(None, full_bypass_with_retry, download_url)
        
        if bypass_result and bypass_result.get("success"):
            telegram_link = bypass_result.get("telegram_link")
            gdflix_url = bypass_result.get("gdflix_url")
            
            if telegram_link:
                final_url = telegram_link
                bypass_success = True
            elif gdflix_url:
                final_url = gdflix_url
                bypass_success = True
        
        await msg.edit_text(
            f"📥 **Generating download...**\n\n📺 {content['clean_title']}\n📁 {season}\n📊 Quality: {quality}",
            parse_mode="Markdown"
        )
        
        await asyncio.sleep(1)
        
    except Exception as e:
        log_error(f"Processing error: {e}")
    
    try:
        await msg.delete()
    except:
        pass
    
    if not final_url or not isinstance(final_url, str) or not final_url.startswith("http"):
        final_url = download_url if download_url.startswith("http") else content["url"]
    
    if bypass_success and telegram_link:
        status_text = "✅ **DOWNLOAD READY!**"
        link_text = "📥 Get File via Telegram"
    elif bypass_success:
        status_text = "✅ **LINK READY!**"
        link_text = "📥 Download Now"
    else:
        status_text = "✅ **LINK READY!**"
        link_text = "📥 Get Download Link"
    
    final_caption = f"""{status_text}

📺 **{content['clean_title']}**

📊 **Details:**
├ 📁 Season: {season}
├ 📅 Year: {content['year']}
├ 🎭 Genre: {content['genre']}
├ ⭐ Rating: {content['rating']}/10
└ 📊 Quality: {quality}

⚠️ Link expires in 24 hours!

🎉 **Enjoy watching!**

👇 Type another series name to search:"""
    
    keyboard = [[InlineKeyboardButton(link_text, url=final_url)]]
    
    if content["poster"]:
        try:
            await context.bot.send_photo(
                chat_id=chat_id,
                photo=content["poster"],
                caption=final_caption,
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode="Markdown"
            )
        except:
            await context.bot.send_message(
                chat_id=chat_id,
                text=final_caption,
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode="Markdown"
            )
    else:
        await context.bot.send_message(
            chat_id=chat_id,
            text=final_caption,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="Markdown"
        )
    
    user_sessions.pop(user_id, None)
    log_success(f"Series download complete: {content['clean_title']} {season} ({quality})")


async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle all button callbacks"""
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    data = query.data
    
    log_debug(f"Callback: {user_id} -> {data}")
    
    if data == "cancel":
        user_sessions.pop(user_id, None)
        try:
            await query.message.delete()
        except:
            pass
        await context.bot.send_message(
            chat_id=query.message.chat_id,
            text="❌ **Cancelled!**\n\n👇 Type movie/series name to search:",
            parse_mode="Markdown"
        )
        return
    
    if data == "confirm_yes":
        if user_id not in user_sessions or "content" not in user_sessions[user_id]:
            await query.answer(ERROR_SESSION_EXPIRED, show_alert=True)
            return
        
        content = user_sessions[user_id]["content"]
        
        if content["is_series"]:
            await show_season_buttons(update, context)
        else:
            await show_movie_quality_buttons(update, context)
        return
    
    if data.startswith("movie_quality_"):
        quality = data.replace("movie_quality_", "")
        await process_movie_download(update, context, quality)
        return
    
    if data.startswith("season_") and not data.startswith("season_quality"):
        season = data.replace("season_", "")
        await show_season_quality_buttons(update, context, season)
        return
    
    if data == "back_to_seasons":
        await show_season_buttons(update, context)
        return
    
    if data.startswith("series_quality_"):
        quality = data.replace("series_quality_", "")
        await process_series_download(update, context, quality)
        return


async def number_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle number selection from search results"""
    text = update.message.text.strip()
    user_id = update.effective_user.id
    
    if not text.isdigit():
        return
    
    num = int(text)
    
    if user_id not in user_sessions:
        await update.message.reply_text("❌ No active search!\n\n👇 Type movie/series name:")
        return
    
    session = user_sessions[user_id]
    
    if "results" in session:
        results = session["results"]
        
        if 1 <= num <= len(results):
            selected = results[num - 1]
            await show_content_info(update, context, selected["url"], selected.get("poster", ""))
        else:
            await update.message.reply_text(f"❌ Invalid! Type 1-{len(results)}")
        return
    
    await update.message.reply_text("❌ Invalid selection!")


async def text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Main text message router"""
    text = update.message.text.strip()
    user_id = update.effective_user.id
    
    if is_owner(user_id):
        session = user_sessions.get(user_id, {})
        if session.get("state") == "awaiting_login":
            await handle_login(update, context)
            return
    
    if text.isdigit():
        await number_handler(update, context)
    else:
        await search_handler(update, context)


# =============================================================================
# ADMIN COMMANDS
# =============================================================================

async def admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin panel command"""
    user_id = update.effective_user.id
    
    if not is_owner(user_id):
        await update.message.reply_text("❌ You are not authorized!")
        return
    
    if not owner_login_status.get(user_id, False):
        await update.message.reply_text("🔐 Please login first with /start")
        return
    
    stats = db.get_stats()
    
    admin_text = f"""🔧 **ADMIN PANEL**

👤 **Owner:** {update.effective_user.first_name}
🆔 **ID:** `{user_id}`

📊 **Bot Statistics:**

👥 **Users:**
├ Total: {stats['users']['total']}
└ Active: {stats['users']['active_24h']}

🔍 **Searches:**
└ Total: {stats['searches']['total']}

📥 **Downloads:**
└ Total: {stats['downloads']['total']}

🗄️ **Cache:**
└ Entries: {stats['cache']['total']}

⚙️ **Admin Commands:**
/stats - Detailed statistics
/broadcast - Send message to all
/ban <user_id> - Ban user
/unban <user_id> - Unban user"""
    
    await update.message.reply_text(admin_text, parse_mode="Markdown")


async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """View detailed statistics"""
    user_id = update.effective_user.id
    
    if not is_owner(user_id) or not owner_login_status.get(user_id, False):
        await update.message.reply_text("❌ Not authorized!")
        return
    
    stats = db.get_stats()
    
    stats_text = f"""📊 **DETAILED STATISTICS**

👥 **Users:**
├ Total: {stats['users']['total']}
└ Active: {stats['users']['active_24h']}

🔍 **Searches:**
└ Total: {stats['searches']['total']}

📥 **Downloads:**
└ Total: {stats['downloads']['total']}

🗄️ **Cache:**
└ Entries: {stats['cache']['total']}

⚡ **Bypass System:**
├ Chrome: {'✅' if UC_AVAILABLE else '❌'}
└ Pyrogram: {'✅' if PYROGRAM_AVAILABLE else '❌'}"""
    
    await update.message.reply_text(stats_text, parse_mode="Markdown")


async def ban_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Ban a user"""
    user_id = update.effective_user.id
    
    if not is_owner(user_id) or not owner_login_status.get(user_id, False):
        await update.message.reply_text("❌ Not authorized!")
        return
    
    args = context.args
    if not args:
        await update.message.reply_text("❌ Usage: /ban <user_id>")
        return
    
    try:
        target_id = int(args[0])
        
        if target_id in OWNER_IDS:
            await update.message.reply_text("❌ Cannot ban an owner!")
            return
        
        if db.ban_user(target_id):
            await update.message.reply_text(f"✅ User `{target_id}` banned!")
        else:
            await update.message.reply_text("❌ Failed to ban user!")
            
    except ValueError:
        await update.message.reply_text("❌ Invalid user ID!")


async def unban_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Unban a user"""
    user_id = update.effective_user.id
    
    if not is_owner(user_id) or not owner_login_status.get(user_id, False):
        await update.message.reply_text("❌ Not authorized!")
        return
    
    args = context.args
    if not args:
        await update.message.reply_text("❌ Usage: /unban <user_id>")
        return
    
    try:
        target_id = int(args[0])
        
        if db.unban_user(target_id):
            await update.message.reply_text(f"✅ User `{target_id}` unbanned!")
        else:
            await update.message.reply_text("❌ Failed to unban user!")
            
    except ValueError:
        await update.message.reply_text("❌ Invalid user ID!")


async def broadcast_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Broadcast message to all users"""
    user_id = update.effective_user.id
    
    if not is_owner(user_id) or not owner_login_status.get(user_id, False):
        await update.message.reply_text("❌ Not authorized!")
        return
    
    if not update.message.reply_to_message:
        await update.message.reply_text("❌ Reply to a message to broadcast!\n\nUsage: Reply to any message with /broadcast")
        return
    
    broadcast_msg = update.message.reply_to_message
    users = db.get_all_users()
    
    if not users:
        await update.message.reply_text("❌ No users to broadcast!")
        return
    
    status_msg = await update.message.reply_text(f"📢 Broadcasting to {len(users)} users...")
    
    success = 0
    failed = 0
    
    for user in users:
        try:
            await broadcast_msg.copy(chat_id=user['user_id'])
            success += 1
            await asyncio.sleep(0.1)
        except:
            failed += 1
    
    await status_msg.edit_text(f"📢 **Broadcast Complete!**\n\n✅ Success: {success}\n❌ Failed: {failed}")


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Help command"""
    help_text = """📖 **HELP - BollyFlix Bot**

🎯 **How to use:**

1️⃣ **Search** - Type any movie/series name
2️⃣ **Select** - Choose from search results (type number)
3️⃣ **Confirm** - Click "Yes, Download"
4️⃣ **Quality** - Select preferred quality
5️⃣ **Download** - Get your download link!

📺 **For Series:**
- Select season first
- Then select quality
- Each season has separate links

💡 **Tips:**
- Be specific with names
- Include year for better results
- Try alternate spellings

⚡ **Bypass System:**
- ENI's Ultra Bypass (Timer Nuke)
- 10 second bypass (vs 30-60 sec normal)
- Auto Telegram link extraction

🆘 **Support:** Contact owner for help"""
    
    await update.message.reply_text(help_text, parse_mode="Markdown")


async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle errors"""
    log_error(f"Bot error: {context.error}")
    
    try:
        if update and update.effective_message:
            await update.effective_message.reply_text(ERROR_GENERIC)
    except:
        pass


# =============================================================================
# BOT BUILDER & RUN
# =============================================================================

def create_bot() -> Application:
    """Create and configure the bot application"""
    log_info("Creating bot application...")
    
    app = Application.builder().token(BOT_TOKEN).build()
    
    # Command handlers
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("admin", admin_command))
    app.add_handler(CommandHandler("stats", stats_command))
    app.add_handler(CommandHandler("ban", ban_command))
    app.add_handler(CommandHandler("unban", unban_command))
    app.add_handler(CommandHandler("broadcast", broadcast_command))
    
    # Message handlers
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_handler))
    
    # Callback handler
    app.add_handler(CallbackQueryHandler(callback_handler))
    
    # Error handler
    app.add_error_handler(error_handler)
    
    log_success("Bot application created!")
    
    return app


def run_bot():
    """Start the bot"""
    print("\n" + "=" * 60)
    print(f"🎬 {BOT_NAME} v3.0")
    print("=" * 60)
    print("📦 Components:")
    print(f"  • Chrome Driver: {'✅' if UC_AVAILABLE else '❌'}")
    print(f"  • Pyrogram: {'✅' if PYROGRAM_AVAILABLE else '❌'}")
    print("=" * 60)
    
    app = create_bot()
    
    print("✅ Bot is running!")
    print("=" * 60)
    print("🔗 Send /start to your bot")
    print("=" * 60 + "\n")
    
    app.run_polling(allowed_updates=Update.ALL_TYPES)


# =============================================================================
# MAIN
# =============================================================================

if __name__ == "__main__":
    run_bot()