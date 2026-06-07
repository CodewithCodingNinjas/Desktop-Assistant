"""
News Service - Fetch latest news headlines
"""
import requests
from typing import List, Dict, Optional
import logging
from datetime import datetime
import xml.etree.ElementTree as ET

logger = logging.getLogger(__name__)


class NewsService:
    """Fetch news from various sources"""
    
    # Free RSS feeds (no API key needed)
    RSS_FEEDS = {
        'general': 'https://rss.nytimes.com/services/xml/rss/nyt/HomePage.xml',
        'world': 'https://rss.nytimes.com/services/xml/rss/nyt/World.xml',
        'technology': 'https://rss.nytimes.com/services/xml/rss/nyt/Technology.xml',
        'science': 'https://rss.nytimes.com/services/xml/rss/nyt/Science.xml',
        'business': 'https://rss.nytimes.com/services/xml/rss/nyt/Business.xml',
        'sports': 'https://rss.nytimes.com/services/xml/rss/nyt/Sports.xml',
        'health': 'https://rss.nytimes.com/services/xml/rss/nyt/Health.xml',
        'bbc': 'http://feeds.bbci.co.uk/news/rss.xml',
        'bbc_tech': 'http://feeds.bbci.co.uk/news/technology/rss.xml',
        'bbc_world': 'http://feeds.bbci.co.uk/news/world/rss.xml',
    }
    
    # Alternative: Google News RSS
    GOOGLE_NEWS_BASE = 'https://news.google.com/rss'
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize news service
        
        Args:
            api_key: Optional NewsAPI key for more sources
        """
        self.api_key = api_key
        self.cache = {}
        self.cache_time = {}
        self.cache_duration = 300  # 5 minutes
    
    def get_headlines(self, category: str = 'general', count: int = 5) -> List[Dict]:
        """
        Get top news headlines
        
        Args:
            category: News category (general, technology, sports, etc.)
            count: Number of headlines to fetch
            
        Returns:
            List of news items with title, description, source
        """
        # Check cache
        cache_key = f"headlines_{category}"
        if self._is_cache_valid(cache_key):
            return self.cache[cache_key][:count]
        
        # Try RSS feeds first (free)
        news = self._fetch_rss(category, count * 2)  # Fetch extra for filtering
        
        if news:
            self.cache[cache_key] = news
            self.cache_time[cache_key] = datetime.now()
            return news[:count]
        
        # Fallback to NewsAPI if key provided
        if self.api_key:
            news = self._fetch_newsapi(category, count)
            if news:
                self.cache[cache_key] = news
                self.cache_time[cache_key] = datetime.now()
                return news
        
        return []
    
    def search_news(self, query: str, count: int = 5) -> List[Dict]:
        """
        Search news for a specific topic
        
        Args:
            query: Search query
            count: Number of results
            
        Returns:
            List of news items matching query
        """
        # Use Google News RSS search
        try:
            url = f"{self.GOOGLE_NEWS_BASE}/search?q={requests.utils.quote(query)}&hl=en-US&gl=US&ceid=US:en"
            response = requests.get(url, timeout=10)
            
            if response.status_code == 200:
                return self._parse_rss(response.text, count)
        except Exception as e:
            logger.error(f"News search failed: {e}")
        
        return []
    
    def get_news_summary(self, category: str = 'general') -> str:
        """
        Get a spoken summary of top headlines
        
        Args:
            category: News category
            
        Returns:
            Formatted string for TTS
        """
        headlines = self.get_headlines(category, 5)
        
        if not headlines:
            return "Sorry, I couldn't fetch the latest news right now."
        
        category_name = category.replace('_', ' ').title()
        summary = f"Here are the top {category_name} news headlines:\n\n"
        
        for i, item in enumerate(headlines, 1):
            title = item.get('title', 'Unknown')
            source = item.get('source', 'Unknown source')
            summary += f"{i}. {title}\n"
        
        return summary
    
    def _fetch_rss(self, category: str, count: int) -> List[Dict]:
        """Fetch news from RSS feed"""
        # Map category to feed
        feed_url = self.RSS_FEEDS.get(category, self.RSS_FEEDS['general'])
        
        # Also try BBC if category matches
        if category in ['technology', 'tech']:
            feed_url = self.RSS_FEEDS['bbc_tech']
        elif category == 'world':
            feed_url = self.RSS_FEEDS['bbc_world']
        
        try:
            response = requests.get(feed_url, timeout=10)
            if response.status_code == 200:
                return self._parse_rss(response.text, count)
        except Exception as e:
            logger.error(f"RSS fetch failed: {e}")
        
        return []
    
    def _parse_rss(self, xml_content: str, count: int) -> List[Dict]:
        """Parse RSS XML content"""
        news = []
        try:
            root = ET.fromstring(xml_content)
            
            # Find all items (RSS 2.0 format)
            items = root.findall('.//item')
            
            for item in items[:count]:
                title = item.find('title')
                description = item.find('description')
                link = item.find('link')
                pub_date = item.find('pubDate')
                source = item.find('source')
                
                news_item = {
                    'title': title.text if title is not None else 'No title',
                    'description': description.text if description is not None else '',
                    'link': link.text if link is not None else '',
                    'published': pub_date.text if pub_date is not None else '',
                    'source': source.text if source is not None else 'News'
                }
                
                # Clean up description (remove HTML tags)
                if news_item['description']:
                    import re
                    news_item['description'] = re.sub(r'<[^>]+>', '', news_item['description'])
                    news_item['description'] = news_item['description'][:200]
                
                news.append(news_item)
        
        except ET.ParseError as e:
            logger.error(f"RSS parse error: {e}")
        
        return news
    
    def _fetch_newsapi(self, category: str, count: int) -> List[Dict]:
        """Fetch from NewsAPI (requires API key)"""
        if not self.api_key:
            return []
        
        try:
            url = f"https://newsapi.org/v2/top-headlines"
            params = {
                'apiKey': self.api_key,
                'category': category,
                'country': 'us',
                'pageSize': count
            }
            
            response = requests.get(url, params=params, timeout=10)
            data = response.json()
            
            if data.get('status') == 'ok':
                articles = data.get('articles', [])
                return [
                    {
                        'title': a.get('title', ''),
                        'description': a.get('description', ''),
                        'link': a.get('url', ''),
                        'source': a.get('source', {}).get('name', 'News'),
                        'published': a.get('publishedAt', '')
                    }
                    for a in articles
                ]
        except Exception as e:
            logger.error(f"NewsAPI fetch failed: {e}")
        
        return []
    
    def _is_cache_valid(self, key: str) -> bool:
        """Check if cache is still valid"""
        if key not in self.cache or key not in self.cache_time:
            return False
        
        elapsed = (datetime.now() - self.cache_time[key]).total_seconds()
        return elapsed < self.cache_duration
    
    def get_available_categories(self) -> List[str]:
        """Get list of available news categories"""
        return ['general', 'technology', 'science', 'business', 'sports', 'health', 'world']
