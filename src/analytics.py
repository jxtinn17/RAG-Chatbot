"""Analytics and metrics tracking"""
import json
import os
from datetime import datetime, timedelta
from collections import defaultdict
from typing import Dict, List

class Analytics:
    def __init__(self, data_file: str = "analytics_data.json"):
        self.data_file = data_file
        self.data = self._load_data()
    
    def _load_data(self) -> Dict:
        """Load analytics data from file"""
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r') as f:
                    return json.load(f)
            except:
                pass
        
        return {
            "total_queries": 0,
            "total_files": 0,
            "queries_by_date": {},
            "files_by_type": {},
            "response_times": [],
            "popular_queries": [],
            "error_count": 0,
            "cache_hits": 0,
            "cache_misses": 0
        }
    
    def _save_data(self):
        """Save analytics data to file"""
        try:
            with open(self.data_file, 'w') as f:
                json.dump(self.data, f, indent=2)
        except:
            pass
    
    def track_query(self, query: str, response_time: float, cached: bool = False):
        """Track a query"""
        self.data["total_queries"] += 1
        
        # Track by date
        today = datetime.now().strftime("%Y-%m-%d")
        if today not in self.data["queries_by_date"]:
            self.data["queries_by_date"][today] = 0
        self.data["queries_by_date"][today] += 1
        
        # Track response time
        self.data["response_times"].append(response_time)
        if len(self.data["response_times"]) > 1000:
            self.data["response_times"] = self.data["response_times"][-1000:]
        
        # Track cache
        if cached:
            self.data["cache_hits"] += 1
        else:
            self.data["cache_misses"] += 1
        
        # Track popular queries
        query_lower = query.lower()[:100]
        found = False
        for item in self.data["popular_queries"]:
            if item["query"] == query_lower:
                item["count"] += 1
                found = True
                break
        
        if not found:
            self.data["popular_queries"].append({"query": query_lower, "count": 1})
        
        # Keep top 50 popular queries
        self.data["popular_queries"].sort(key=lambda x: x["count"], reverse=True)
        self.data["popular_queries"] = self.data["popular_queries"][:50]
        
        self._save_data()
    
    def track_file_upload(self, file_type: str):
        """Track file upload"""
        self.data["total_files"] += 1
        
        if file_type not in self.data["files_by_type"]:
            self.data["files_by_type"][file_type] = 0
        self.data["files_by_type"][file_type] += 1
        
        self._save_data()
    
    def track_error(self):
        """Track an error"""
        self.data["error_count"] += 1
        self._save_data()
    
    def get_stats(self) -> Dict:
        """Get analytics statistics"""
        response_times = self.data["response_times"]
        avg_response_time = sum(response_times) / len(response_times) if response_times else 0
        
        cache_total = self.data["cache_hits"] + self.data["cache_misses"]
        cache_hit_rate = (self.data["cache_hits"] / cache_total * 100) if cache_total > 0 else 0
        
        # Get queries in last 7 days
        today = datetime.now()
        last_7_days = [(today - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(7)]
        queries_last_7_days = sum(
            self.data["queries_by_date"].get(date, 0) for date in last_7_days
        )
        
        return {
            "total_queries": self.data["total_queries"],
            "total_files": self.data["total_files"],
            "queries_last_7_days": queries_last_7_days,
            "avg_response_time": round(avg_response_time, 2),
            "cache_hit_rate": round(cache_hit_rate, 1),
            "error_count": self.data["error_count"],
            "files_by_type": self.data["files_by_type"],
            "top_queries": self.data["popular_queries"][:10],
            "queries_by_date": self.data["queries_by_date"]
        }
    
    def get_dashboard_data(self) -> Dict:
        """Get formatted data for dashboard"""
        stats = self.get_stats()
        
        return {
            "overview": {
                "total_queries": stats["total_queries"],
                "total_files": stats["total_files"],
                "avg_response_time": f"{stats['avg_response_time']}s",
                "cache_hit_rate": f"{stats['cache_hit_rate']}%",
                "error_rate": f"{(stats['error_count'] / max(stats['total_queries'], 1) * 100):.1f}%"
            },
            "recent_activity": {
                "queries_last_7_days": stats["queries_last_7_days"],
                "queries_by_date": stats["queries_by_date"]
            },
            "file_types": stats["files_by_type"],
            "popular_queries": stats["top_queries"]
        }
    
    def reset_stats(self):
        """Reset all statistics"""
        self.data = {
            "total_queries": 0,
            "total_files": 0,
            "queries_by_date": {},
            "files_by_type": {},
            "response_times": [],
            "popular_queries": [],
            "error_count": 0,
            "cache_hits": 0,
            "cache_misses": 0
        }
        self._save_data()
