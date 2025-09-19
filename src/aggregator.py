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
        self.keywords = self._load_keywords()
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

    def _load_keywords(self) -> List[str]:
        """Load keywords from YAML file."""
        try:
            with open(self.config_path, 'r') as f:
                config = yaml.safe_load(f)
                return config.get('keywords', [])
        except Exception as e:
            print(f"Error loading keywords: {e}")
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

    def search_keywords_all_forums(self, keywords: Optional[List[str]] = None, limit_per_keyword: int = 10, save_to_db: bool = True) -> List[Post]:
        """Search for keywords across all forums."""
        # Use provided keywords or fall back to configured ones
        search_keywords = keywords if keywords is not None else self.keywords

        if not search_keywords:
            print("No keywords provided or configured. Please add keywords to config/forums.yaml or use --keyword")
            return []

        print(f"Searching for {len(search_keywords)} keywords across {len(self.forums)} forums...")
        all_posts = []
        seen_post_ids = set()

        with ThreadPoolExecutor(max_workers=3) as executor:
            # Submit search tasks for each forum
            future_to_forum = {}
            for forum in self.forums:
                client = DiscourseClient(forum)
                future = executor.submit(client.search_all_keywords, search_keywords, limit_per_keyword)
                future_to_forum[future] = forum

            # Collect results
            for future in as_completed(future_to_forum):
                forum = future_to_forum[future]
                try:
                    keyword_results = future.result(timeout=120)

                    for keyword, posts in keyword_results.items():
                        unique_posts = []
                        for post in posts:
                            post_key = f"{forum.name}:{post.id}"
                            if post_key not in seen_post_ids:
                                unique_posts.append(post)
                                seen_post_ids.add(post_key)

                        if save_to_db and unique_posts:
                            new_posts = self.db.save_posts(unique_posts, forum, acquisition_method='keyword', keyword=keyword)
                            print(f"✓ Found {len(unique_posts)} posts for '{keyword}' in {forum.name} ({new_posts} new)")

                        all_posts.extend(unique_posts)

                except Exception as e:
                    print(f"✗ Failed to search keywords in {forum.name}: {e}")

        # Sort by timestamp (newest first)
        all_posts.sort(key=lambda p: p.timestamp, reverse=True)
        return all_posts

    def get_posts_from_db(self, limit: int = 10, forum_name: Optional[str] = None, filter_type: Optional[str] = None) -> List[Post]:
        """Get posts from database with optional filtering."""
        db_posts = self.db.get_latest_posts(limit, forum_name, filter_type)