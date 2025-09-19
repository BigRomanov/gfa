import yaml
from typing import List, Optional
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

from models import Forum, Post
from client import DiscourseClient
from database import Database


class ForumAggregator:
    def __init__(self, config_path: str = "config/forums.yaml", db_path: str = "data/forum_posts.db"):
        self.config_path = Path(config_path)
        self.forums = self._load_forums()
        self.db = Database(db_path)

    def _load_forums(self) -> List[Forum]:
        """Load forum configurations from YAML file."""
        try:
            with open(self.config_path, 'r') as f:
                config = yaml.safe_load(f)
                forums = []
                for forum_config in config.get('forums', []):
                    forum = Forum(
                        name=forum_config['name'],
                        url=forum_config['url'],
                        api_key=forum_config.get('api_key')
                    )
                    forums.append(forum)
                return forums
        except Exception as e:
            print(f"Error loading forum configuration: {e}")
            return []

    def fetch_all_posts(self, posts_per_forum: int = 10, save_to_db: bool = True) -> List[Post]:
        """Fetch posts from all configured forums concurrently."""
        all_posts = []

        with ThreadPoolExecutor(max_workers=5) as executor:
            # Submit all tasks
            future_to_forum = {}
            for forum in self.forums:
                client = DiscourseClient(forum)
                future = executor.submit(client.get_latest_posts, posts_per_forum)
                future_to_forum[future] = forum

            # Collect results
            for future in as_completed(future_to_forum):
                forum = future_to_forum[future]
                try:
                    posts = future.result(timeout=60)
                    all_posts.extend(posts)

                    if save_to_db and posts:
                        new_posts = self.db.save_posts(posts, forum)
                        print(f"✓ Fetched {len(posts)} posts from {forum.name} ({new_posts} new)")
                    else:
                        print(f"✓ Fetched {len(posts)} posts from {forum.name}")
                except Exception as e:
                    print(f"✗ Failed to fetch posts from {forum.name}: {e}")

        # Sort by timestamp (newest first)
        all_posts.sort(key=lambda p: p.timestamp, reverse=True)
        return all_posts

    def display_posts(self, posts: List[Post], limit: Optional[int] = None):
        """Display posts in a formatted manner."""
        posts_to_show = posts[:limit] if limit else posts

        print(f"\n{'='*80}")
        print(f"LATEST POSTS FROM {len(self.forums)} FORUM(S)")
        print(f"{'='*80}\n")

        for i, post in enumerate(posts_to_show, 1):
            print(f"{i}. {post}")
            if i < len(posts_to_show):
                print(f"{'-'*40}")

        print(f"\n{'='*80}")
        print(f"Total posts fetched: {len(posts)}")
        if limit and limit < len(posts):
            print(f"Showing top {limit} posts")
        print(f"{'='*80}")

    def get_posts_from_db(self, limit: int = 10, forum_name: Optional[str] = None) -> List[Post]:
        """Get posts from database."""
        db_posts = self.db.get_latest_posts(limit, forum_name)
        posts = []

        for row in db_posts:
            post = Post(
                id=row['id'],
                title=row['title'],
                author=row['author'],
                author_avatar=row['author_avatar'],
                timestamp=row['timestamp'],
                content_preview=row['content_preview'],
                url=row['url'],
                forum_name=row['forum_name'],
                forum_url=row['forum_url'],
                reply_count=row['reply_count'],
                like_count=row['like_count']
            )
            posts.append(post)

        return posts

    def show_stats(self):
        """Display database statistics."""
        stats = self.db.get_forum_stats()
        print(f"\n{'='*60}")
        print("DATABASE STATISTICS")
        print(f"{'='*60}")
        print(f"Total Forums: {stats['total_forums']}")
        print(f"Total Posts: {stats['total_posts']}")
        print(f"Database Size: {stats['database_size'] / 1024:.1f} KB")

        if stats['latest_fetch']:
            print(f"\nLatest Fetch:")
            print(f"  Forum: {stats['latest_fetch']['name']}")
            print(f"  Time: {stats['latest_fetch']['fetched_at']}")

        print(f"{'='*60}")