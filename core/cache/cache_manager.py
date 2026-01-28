"""Cache manager for skill evaluation."""
import os
import json
import time
from pathlib import Path
from typing import Any, Optional


class CacheManager:
    """Cache manager for evaluation results."""
    
    def __init__(self, cache_dir: str = "cache", ttl: int = 86400):
        self.cache_dir = Path(cache_dir)
        self.ttl = ttl

        self.llm_cache_dir = self.cache_dir / "llm_cache"
        self.eval_cache_dir = self.cache_dir / "evaluation_cache"

        self.llm_cache_dir.mkdir(parents=True, exist_ok=True)
        self.eval_cache_dir.mkdir(parents=True, exist_ok=True)

        self.file_hashes = {}
    
    def get(self, key: str) -> Optional[Any]:
        """Get cached value."""
        cache_file = self._get_cache_file(key)
        
        if not cache_file.exists():
            return None
        
        if time.time() - cache_file.stat().st_mtime > self.ttl:
            return None
        
        try:
            with open(cache_file, 'r') as f:
                return json.load(f)
        except Exception:
            return None
    
    def set(self, key: str, value: Any):
        """Set cache value."""
        cache_file = self._get_cache_file(key)
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(cache_file, 'w') as f:
            json.dump(value, f, indent=2)
    
    def invalidate(self, key: str):
        """Invalidate cache entry."""
        cache_file = self._get_cache_file(key)
        if cache_file.exists():
            cache_file.unlink()
    
    def clear_all(self):
        """Clear all cache."""
        import shutil
        if self.cache_dir.exists():
            shutil.rmtree(self.cache_dir)
            self.cache_dir.mkdir(parents=True, exist_ok=True)
    
    def _get_cache_file(self, key: str) -> Path:
        """Get cache file path."""
        import hashlib

        if key.startswith("llm:"):
            cache_dir = self.llm_cache_dir
        else:
            cache_dir = self.eval_cache_dir

        hash_key = hashlib.md5(key.encode()).hexdigest()
        return cache_dir / f"{hash_key}.json"

    def calculate_file_hash(self, skill_path: str) -> str:
        """Calculate MD5 hash of SKILL.md file."""
        import hashlib
        from pathlib import Path

        skill_md = Path(skill_path) / "SKILL.md"

        if not skill_md.exists():
            return "no-file"

        content = skill_md.read_text()
        return hashlib.md5(content.encode()).hexdigest()

    def generate_cache_key_with_hash(
        self,
        key: str,
        skill_path: str,
        context: dict
    ) -> str:
        """Generate cache key including file hash for intelligent invalidation."""
        import hashlib
        import json

        file_hash = self.calculate_file_hash(skill_path)
        cache_str = f"{key}:{file_hash}"

        stable_parts = {
            "name": context.get("name", ""),
            "description": context.get("description", "")
        }
        if "prompt" in context:
            stable_parts["prompt"] = context["prompt"]

        context_str = json.dumps(stable_parts, sort_keys=True)
        final_key = hashlib.md5(context_str.encode()).hexdigest()

        return f"{cache_str}:{final_key}"

    def invalidate_skill_cache(self, skill_path: str):
        """Invalidate all cache entries for a specific skill."""
        from pathlib import Path
        import re

        skill_path_str = str(skill_path)
        pattern = re.compile(re.escape(skill_path_str) + r':.*')

        cache_files_to_remove = []

        for cache_dir in [self.llm_cache_dir, self.eval_cache_dir]:
            if cache_dir.exists():
                for cache_file in cache_dir.glob("*.json"):
                    if pattern.search(cache_file.name):
                        cache_files_to_remove.append(cache_file)

        for cache_file in cache_files_to_remove:
            cache_file.unlink()
            print(f"Invalidated cache: {cache_file.name}")

        return len(cache_files_to_remove)

    def get_cache_stats(self) -> dict:
        """Get cache statistics."""
        import os

        stats = {
            'llm_cache_count': 0,
            'llm_cache_size': 0,
            'eval_cache_count': 0,
            'eval_cache_size': 0,
            'total_count': 0,
            'total_size': 0
        }

        if self.llm_cache_dir.exists():
            for file in self.llm_cache_dir.glob("*.json"):
                stats['llm_cache_count'] += 1
                stats['llm_cache_size'] += file.stat().st_size

        if self.eval_cache_dir.exists():
            for file in self.eval_cache_dir.glob("*.json"):
                stats['eval_cache_count'] += 1
                stats['eval_cache_size'] += file.stat().st_size

        stats['total_count'] = stats['llm_cache_count'] + stats['eval_cache_count']
        stats['total_size'] = stats['llm_cache_size'] + stats['eval_cache_size']
        stats['llm_cache_size_mb'] = stats['llm_cache_size'] / (1024 * 1024)
        stats['eval_cache_size_mb'] = stats['eval_cache_size'] / (1024 * 1024)
        stats['total_size_mb'] = stats['total_size'] / (1024 * 1024)

        return stats
