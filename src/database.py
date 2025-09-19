import sqlite3
from datetime import datetime
from typing import List, Optional, Dict, Any
from contextlib import contextmanager
from pathlib import Path
import json

from models import Forum, Post


class Database:
    def __init__(self, db_path: str = "data/forum_posts.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_database()

    @contextmanager
    def get_connection(self):
        """Context manager for database connections."""
        conn = sqlite3.connect(self.db_path, detect_types=sqlite3.PARSE_DECLTYPES)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def _init_database(self):
        """Initialize database tables."""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Forums table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS forums (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    url TEXT UNIQUE NOT NULL,
                    api_key TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Check if posts table exists and if it needs migration
            cursor.execute("""
                SELECT sql FROM sqlite_master
                WHERE type='table' AND name='posts'
            """)
            existing_table = cursor.fetchone()

            if existing_table and 'acquisition_method' not in existing_table['sql']:
                # Table exists but needs migration
                print("Migrating database schema...")

                # Add new columns if they don't exist
                try:
                    cursor.execute("""
                        ALTER TABLE posts
                        ADD COLUMN acquisition_method TEXT DEFAULT 'latest'
                    """)
                except sqlite3.OperationalError:
                    pass  # Column already exists

                try:
                    cursor.execute("""
                        ALTER TABLE posts
                        ADD COLUMN acquisition_keyword TEXT
                    """)
                except sqlite3.OperationalError:
                    pass  # Column already exists

                print("Database migration completed.")

            # Posts table (create if not exists)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS posts (
                    id TEXT PRIMARY KEY,
                    forum_id INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    author TEXT NOT NULL,
                    author_avatar TEXT,
                    timestamp TIMESTAMP NOT NULL,
                    content_preview TEXT,
                    url TEXT NOT NULL,
                    reply_count INTEGER DEFAULT 0,
                    like_count INTEGER DEFAULT 0,
                    raw_data TEXT,
                    acquisition_method TEXT DEFAULT 'latest',
                    acquisition_keyword TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (forum_id) REFERENCES forums(id) ON DELETE CASCADE,
                    UNIQUE(id, forum_id)
                )
            """)

            # Create indexes for better query performance
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_posts_timestamp
                ON posts(timestamp DESC)
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_posts_forum_id
                ON posts(forum_id)
            """)

            # Create index for acquisition method
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_posts_acquisition
                ON posts(acquisition_method, acquisition_keyword)
            """)

            # Fetch history table to track when we fetched posts
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS fetch_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    forum_id INTEGER NOT NULL,
                    fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    post_count INTEGER DEFAULT 0,
                    success BOOLEAN DEFAULT 1,
                    error_message TEXT,
                    FOREIGN KEY (forum_id) REFERENCES forums(id) ON DELETE CASCADE
                )
            """)

            # Keyword searches table to log search operations
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS keyword_searches (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    forum_id INTEGER NOT NULL,
                    keyword TEXT NOT NULL,
                    searched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    post_count INTEGER DEFAULT 0,
                    success BOOLEAN DEFAULT 1,
                    error_message TEXT,
                    FOREIGN KEY (forum_id) REFERENCES forums(id) ON DELETE CASCADE
                )
            """)

    def upsert_forum(self, forum: Forum) -> int:
        """Insert or update a forum, return its database ID."""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Check if forum exists
            cursor.execute(
                "SELECT id FROM forums WHERE url = ?",
                (forum.url,)
            )
            result = cursor.fetchone()

            if result:
                # Update existing forum
                cursor.execute("""
                    UPDATE forums
                    SET name = ?, api_key = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE url = ?
                """, (forum.name, forum.api_key, forum.url))
                return result['id']
            else:
                # Insert new forum
                cursor.execute("""
                    INSERT INTO forums (name, url, api_key)
                    VALUES (?, ?, ?)
                """, (forum.name, forum.url, forum.api_key))
                return cursor.lastrowid

    def save_posts(self, posts: List[Post], forum: Forum, acquisition_method: str = 'latest', keyword: Optional[str] = None) -> int:
        """Save posts to database, return count of new posts saved."""
        forum_id = self.upsert_forum(forum)
        new_posts = 0

        with self.get_connection() as conn:
            cursor = conn.cursor()

            for post in posts:
                # Check if post already exists
                cursor.execute(
                    "SELECT id FROM posts WHERE id = ? AND forum_id = ?",
                    (post.id, forum_id)
                )

                if cursor.fetchone():
                    # Update existing post
                    cursor.execute("""
                        UPDATE posts
                        SET title = ?, author = ?, author_avatar = ?,
                            content_preview = ?, reply_count = ?,
                            like_count = ?, updated_at = CURRENT_TIMESTAMP
                        WHERE id = ? AND forum_id = ?
                    """, (
                        post.title, post.author, post.author_avatar,
                        post.content_preview, post.reply_count,
                        post.like_count, post.id, forum_id
                    ))
                else:
                    # Insert new post
                    cursor.execute("""
                        INSERT INTO posts (
                            id, forum_id, title, author, author_avatar,
                            timestamp, content_preview, url, reply_count,
                            like_count, acquisition_method, acquisition_keyword
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        post.id, forum_id, post.title, post.author,
                        post.author_avatar, post.timestamp, post.content_preview,
                        post.url, post.reply_count, post.like_count,
                        acquisition_method, keyword
                    ))
                    new_posts += 1

            # Log fetch history or keyword search
            if acquisition_method == 'latest':
                cursor.execute("""
                    INSERT INTO fetch_history (forum_id, post_count, success)
                    VALUES (?, ?, ?)
                """, (forum_id, len(posts), True))
            elif acquisition_method == 'keyword' and keyword:
                cursor.execute("""
                    INSERT INTO keyword_searches (forum_id, keyword, post_count, success)
                    VALUES (?, ?, ?, ?)
                """, (forum_id, keyword, len(posts), True))

        return new_posts

    def get_latest_posts(self, limit: int = 10, forum_name: Optional[str] = None, filter_type: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get latest posts from database with optional filtering."""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            base_query = """
                SELECT p.*, f.name as forum_name, f.url as forum_url
                FROM posts p
                JOIN forums f ON p.forum_id = f.id
            """

            conditions = []
            params = []

            if forum_name:
                conditions.append("f.name = ?")
                params.append(forum_name)

            if filter_type:
                if filter_type == "latest":
                    conditions.append("p.acquisition_method = 'latest'")
                elif filter_type == "keyword":
                    conditions.append("p.acquisition_method = 'keyword'")
                elif filter_type.startswith("keyword:"):
                    keyword = filter_type.split(":", 1)[1]
                    conditions.append("p.acquisition_method = 'keyword' AND p.acquisition_keyword = ?")
                    params.append(keyword)

            if conditions:
                query = f"{base_query} WHERE {' AND '.join(conditions)}"
            else:
                query = base_query

            query += " ORDER BY p.timestamp DESC LIMIT ?"
            params.append(limit)

            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]

    def get_forums(self) -> List[Dict[str, Any]]:
        """Get all forums from database."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT f.*,
                       COUNT(p.id) as post_count,
                       MAX(p.timestamp) as latest_post_time
                FROM forums f
                LEFT JOIN posts p ON f.id = p.forum_id
                GROUP BY f.id
                ORDER BY f.name
            """)
            return [dict(row) for row in cursor.fetchall()]

    def get_forum_stats(self) -> Dict[str, Any]:
        """Get database statistics."""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Total posts
            cursor.execute("SELECT COUNT(*) as count FROM posts")
            total_posts = cursor.fetchone()['count']

            # Total forums
            cursor.execute("SELECT COUNT(*) as count FROM forums")
            total_forums = cursor.fetchone()['count']

            # Latest fetch
            cursor.execute("""
                SELECT f.name, fh.fetched_at
                FROM fetch_history fh
                JOIN forums f ON fh.forum_id = f.id
                WHERE fh.success = 1
                ORDER BY fh.fetched_at DESC
                LIMIT 1
            """)
            latest_fetch = cursor.fetchone()

            return {
                'total_posts': total_posts,
                'total_forums': total_forums,
                'latest_fetch': dict(latest_fetch) if latest_fetch else None,
                'database_size': self.db_path.stat().st_size if self.db_path.exists() else 0
            }

    def clean_old_posts(self, days: int = 30):
        """Remove posts older than specified days."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                DELETE FROM posts
                WHERE timestamp < datetime('now', '-' || ? || ' days')
            """, (days,))
            return cursor.rowcount