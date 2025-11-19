"""
Simple SQLite cache for EVE item names and volumes
"""
import sqlite3
import asyncio
from typing import Dict, List, Optional
from pathlib import Path


class ItemCache:
    """Cache for EVE item type names and volumes"""

    def __init__(self, db_path: str = "eve_items.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        """Initialize the database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS items (
                type_id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                volume REAL,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_name ON items(name)
        """)

        conn.commit()
        conn.close()

    def get_name(self, type_id: int) -> Optional[str]:
        """Get item name from cache"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("SELECT name FROM items WHERE type_id = ?", (type_id,))
        result = cursor.fetchone()

        conn.close()
        return result[0] if result else None

    def get_volume(self, type_id: int) -> Optional[float]:
        """Get item volume from cache"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("SELECT volume FROM items WHERE type_id = ?", (type_id,))
        result = cursor.fetchone()

        conn.close()
        return result[0] if result else None

    def get_names_batch(self, type_ids: List[int]) -> Dict[int, str]:
        """Get multiple item names from cache"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        placeholders = ','.join('?' * len(type_ids))
        cursor.execute(
            f"SELECT type_id, name FROM items WHERE type_id IN ({placeholders})",
            type_ids
        )

        results = {row[0]: row[1] for row in cursor.fetchall()}
        conn.close()
        return results

    def get_volumes_batch(self, type_ids: List[int]) -> Dict[int, float]:
        """Get multiple item volumes from cache"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        placeholders = ','.join('?' * len(type_ids))
        cursor.execute(
            f"SELECT type_id, volume FROM items WHERE type_id IN ({placeholders}) AND volume IS NOT NULL",
            type_ids
        )

        results = {row[0]: row[1] for row in cursor.fetchall()}
        conn.close()
        return results

    def store_name(self, type_id: int, name: str):
        """Store item name in cache"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            INSERT OR REPLACE INTO items (type_id, name, volume)
            VALUES (?, ?, (SELECT volume FROM items WHERE type_id = ?))
        """, (type_id, name, type_id))

        conn.commit()
        conn.close()

    def store_volume(self, type_id: int, volume: float):
        """Store item volume in cache"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            INSERT OR REPLACE INTO items (type_id, name, volume)
            VALUES (?, (SELECT name FROM items WHERE type_id = ?), ?)
        """, (type_id, type_id, volume))

        conn.commit()
        conn.close()

    def store_names_batch(self, items: Dict[int, str]):
        """Store multiple item names"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        for type_id, name in items.items():
            cursor.execute("""
                INSERT OR REPLACE INTO items (type_id, name, volume)
                VALUES (?, ?, (SELECT volume FROM items WHERE type_id = ?))
            """, (type_id, name, type_id))

        conn.commit()
        conn.close()

    def store_volumes_batch(self, volumes: Dict[int, float]):
        """Store multiple item volumes"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        for type_id, volume in volumes.items():
            cursor.execute("""
                INSERT OR REPLACE INTO items (type_id, name, volume)
                VALUES (?, (SELECT name FROM items WHERE type_id = ?), ?)
            """, (type_id, type_id, volume))

        conn.commit()
        conn.close()

    def get_cache_stats(self) -> Dict:
        """Get cache statistics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM items WHERE name IS NOT NULL")
        name_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM items WHERE volume IS NOT NULL")
        volume_count = cursor.fetchone()[0]

        conn.close()

        return {
            "cached_names": name_count,
            "cached_volumes": volume_count,
        }
