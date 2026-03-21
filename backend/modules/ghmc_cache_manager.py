"""
GHMC Data Cache Manager
Caches GHMC data locally to reduce API calls and improve performance
"""
import logging
import json
import pickle
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional
import threading

logger = logging.getLogger(__name__)

class GHMCCacheManager:
    """Manages caching of GHMC data"""
    
    def __init__(self, cache_dir: str = 'cache', cache_duration_minutes: int = 60):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        self.cache_duration = timedelta(minutes=cache_duration_minutes)
        self.lock = threading.Lock()
        
        logger.info(f"Cache manager initialized: {self.cache_dir}")
    
    def get_cache_file(self, key: str) -> Path:
        """Get cache file path for a key"""
        return self.cache_dir / f"{key}.pkl"
    
    def get_cache_metadata_file(self, key: str) -> Path:
        """Get cache metadata file path"""
        return self.cache_dir / f"{key}_metadata.json"
    
    def set_cache(self, key: str, data: any, expires_in: Optional[timedelta] = None) -> bool:
        """
        Store data in cache
        
        Args:
            key: Cache key
            data: Data to cache
            expires_in: Custom expiration time
        """
        with self.lock:
            try:
                cache_file = self.get_cache_file(key)
                metadata_file = self.get_cache_metadata_file(key)
                
                # Store data
                with open(cache_file, 'wb') as f:
                    pickle.dump(data, f)
                
                # Store metadata
                metadata = {
                    'created_at': datetime.now().isoformat(),
                    'expires_at': (datetime.now() + (expires_in or self.cache_duration)).isoformat(),
                    'data_type': str(type(data).__name__),
                    'size_bytes': len(pickle.dumps(data))
                }
                
                with open(metadata_file, 'w') as f:
                    json.dump(metadata, f)
                
                logger.info(f"✅ Cached {key}: {metadata['size_bytes']} bytes")
                return True
                
            except Exception as e:
                logger.error(f"Error caching {key}: {str(e)}")
                return False
    
    def get_cache(self, key: str) -> Optional[any]:
        """
        Retrieve data from cache if not expired
        
        Args:
            key: Cache key
            
        Returns:
            Cached data or None if expired/not found
        """
        with self.lock:
            try:
                cache_file = self.get_cache_file(key)
                metadata_file = self.get_cache_metadata_file(key)
                
                # Check if files exist
                if not cache_file.exists() or not metadata_file.exists():
                    logger.debug(f"Cache miss for {key}")
                    return None
                
                # Check expiration
                with open(metadata_file, 'r') as f:
                    metadata = json.load(f)
                
                expires_at = datetime.fromisoformat(metadata['expires_at'])
                
                if datetime.now() > expires_at:
                    logger.info(f"Cache expired for {key}")
                    self.clear_cache(key)
                    return None
                
                # Retrieve data
                with open(cache_file, 'rb') as f:
                    data = pickle.load(f)
                
                logger.debug(f"✅ Cache hit for {key}")
                return data
                
            except Exception as e:
                logger.error(f"Error retrieving cache for {key}: {str(e)}")
                return None
    
    def clear_cache(self, key: str) -> bool:
        """Clear specific cache entry"""
        with self.lock:
            try:
                cache_file = self.get_cache_file(key)
                metadata_file = self.get_cache_metadata_file(key)
                
                if cache_file.exists():
                    cache_file.unlink()
                if metadata_file.exists():
                    metadata_file.unlink()
                
                logger.info(f"Cleared cache for {key}")
                return True
                
            except Exception as e:
                logger.error(f"Error clearing cache for {key}: {str(e)}")
                return False
    
    def clear_all_cache(self) -> bool:
        """Clear all cache"""
        with self.lock:
            try:
                for file in self.cache_dir.glob("*.pkl"):
                    file.unlink()
                for file in self.cache_dir.glob("*_metadata.json"):
                    file.unlink()
                
                logger.info("Cleared all cache")
                return True
                
            except Exception as e:
                logger.error(f"Error clearing all cache: {str(e)}")
                return False
    
    def get_cache_stats(self) -> Dict:
        """Get cache statistics"""
        try:
            cache_files = list(self.cache_dir.glob("*.pkl"))
            total_size = sum(f.stat().st_size for f in cache_files)
            
            return {
                'total_entries': len(cache_files),
                'total_size_mb': total_size / (1024 * 1024),
                'cache_directory': str(self.cache_dir)
            }
        except Exception as e:
            logger.error(f"Error getting cache stats: {str(e)}")
            return {}