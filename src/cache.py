"""Caching system for faster responses"""
import hashlib
import json
import os
from datetime import datetime, timedelta
from typing import Optional

class ResponseCache:
    def __init__(self, cache_dir: str = "cache", ttl_hours: int = 24):
        self.cache_dir = cache_dir
        self.ttl = timedelta(hours=ttl_hours)
        os.makedirs(cache_dir, exist_ok=True)
    
    def _get_cache_key(self, query: str, file_hash: str = None) -> str:
        """Generate cache key from query and file"""
        content = f"{query}_{file_hash or 'general'}"
        return hashlib.md5(content.encode()).hexdigest()
    
    def _get_cache_path(self, cache_key: str) -> str:
        """Get cache file path"""
        return os.path.join(self.cache_dir, f"{cache_key}.json")
    
    def get(self, query: str, file_hash: str = None) -> Optional[str]:
        """Get cached response"""
        cache_key = self._get_cache_key(query, file_hash)
        cache_path = self._get_cache_path(cache_key)
        
        if not os.path.exists(cache_path):
            return None
        
        try:
            with open(cache_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Check if cache expired
            cached_time = datetime.fromisoformat(data['timestamp'])
            if datetime.now() - cached_time > self.ttl:
                os.remove(cache_path)
                return None
            
            return data['response']
        except:
            return None
    
    def set(self, query: str, response: str, file_hash: str = None):
        """Cache response"""
        cache_key = self._get_cache_key(query, file_hash)
        cache_path = self._get_cache_path(cache_key)
        
        data = {
            'query': query,
            'response': response,
            'timestamp': datetime.now().isoformat(),
            'file_hash': file_hash
        }
        
        try:
            with open(cache_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except:
            pass
    
    def clear_old(self):
        """Clear expired cache entries"""
        if not os.path.exists(self.cache_dir):
            return
        
        for filename in os.listdir(self.cache_dir):
            if not filename.endswith('.json'):
                continue
            
            filepath = os.path.join(self.cache_dir, filename)
            try:
                with open(filepath, 'r') as f:
                    data = json.load(f)
                
                cached_time = datetime.fromisoformat(data['timestamp'])
                if datetime.now() - cached_time > self.ttl:
                    os.remove(filepath)
            except:
                pass
    
    def clear_all(self):
        """Clear all cache"""
        if not os.path.exists(self.cache_dir):
            return
        
        for filename in os.listdir(self.cache_dir):
            filepath = os.path.join(self.cache_dir, filename)
            try:
                os.remove(filepath)
            except:
                pass
