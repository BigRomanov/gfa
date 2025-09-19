import requests
from typing import List, Optional, Dict, Any, Set
from datetime import datetime
import html2text
import time
from models import Forum, Post


class DiscourseClient:
    def __init__(self, forum: Forum, timeout: int = 30):
        self.forum = forum
        self.timeout = timeout
        self.session = requests.Session()

        if forum.api_key:
            self.session.headers.update({
                'Api-Key': forum.api_key,
                'Api-Username': 'system'
            })

    def get_latest_posts(self, limit: int = 10) -> List[Post]:
        """Fetch the latest posts from the forum."""
        try:
            url = self.forum.get_latest_endpoint()
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()

            data = response.json()
            posts = []

            # Extract topics and posts
            topic_list = data.get('topic_list', {})
            topics = topic_list.get('topics', [])[:limit]
            users = data.get('users', [])

            # Create user lookup dict
            user_dict = {user['id']: user for user in users}

            for topic in topics:
                post = self._parse_topic_to_post(topic, user_dict)
                if post:
                    posts.append(post)

            return posts

        except requests.RequestException as e:
            print(f"Error fetching posts from {self.forum.name}: {e}")
            return []
        except Exception as e:
            print(f"Unexpected error processing posts from {self.forum.name}: {e}")
            return []

    def _parse_topic_to_post(self, topic: Dict[str, Any], user_dict: Dict[int, Dict]) -> Optional[Post]:
        """Parse a Discourse topic into a Post object."""
        try:
            # Get author info
            poster_ids = topic.get('posters', [])
            author_id = poster_ids[0]['user_id'] if poster_ids else None
            author_info = user_dict.get(author_id, {}) if author_id else {}

            # Parse content preview
            excerpt = topic.get('excerpt', '')
            if excerpt:
                # Convert HTML to text for cleaner preview
                h = html2text.HTML2Text()
                h.ignore_links = True
                h.ignore_images = True
                content_preview = h.handle(excerpt).strip()[:200]
            else:
                content_preview = topic.get('title', '')[:200]

            # Parse timestamp
            created_at = topic.get('created_at', '')
            timestamp = datetime.fromisoformat(created_at.replace('Z', '+00:00')) if created_at else datetime.now()

            # Build post URL
            post_url = f"{self.forum.base_url}/t/{topic.get('slug', '')}/{topic.get('id', '')}"

            return Post(
                id=str(topic.get('id', '')),
                title=topic.get('title', 'Untitled'),
                author=author_info.get('username', 'Unknown'),
                author_avatar=f"{self.forum.base_url}{author_info.get('avatar_template', '').replace('{size}', '45')}" if author_info.get('avatar_template') else None,
                timestamp=timestamp,
                content_preview=content_preview,
                url=post_url,
                forum_name=self.forum.name,
                forum_url=self.forum.url,
                reply_count=topic.get('posts_count', 0) - 1,  # Subtract original post
                like_count=topic.get('like_count', 0)
            )

        except Exception as e:
            print(f"Error parsing topic {topic.get('id')}: {e}")
            return None

    def search_posts(self, keyword: str, limit: int = 10) -> List[Post]:
        """Search for posts containing a keyword."""
        try:
            url = f"{self.forum.base_url}/search.json"
            params = {
                'q': keyword,
                'order': 'latest'
            }

            response = self.session.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()

            data = response.json()
            posts = []
            seen_ids = set()

            # Extract topics from search results
            topics = data.get('topics', [])[:limit]
            posts_data = data.get('posts', [])

            # Create user lookup dict
            users = data.get('users', [])
            user_dict = {user['id']: user for user in users}

            # Process topics from search results
            for topic in topics:
                if topic['id'] not in seen_ids:
                    post = self._parse_search_topic_to_post(topic, posts_data, user_dict)
                    if post:
                        posts.append(post)
                        seen_ids.add(topic['id'])

            return posts[:limit]

        except requests.RequestException as e:
            print(f"Error searching posts for '{keyword}' in {self.forum.name}: {e}")
            return []
        except Exception as e:
            print(f"Unexpected error searching posts for '{keyword}' in {self.forum.name}: {e}")
            return []

    def _parse_search_topic_to_post(self, topic: Dict[str, Any], posts_data: List[Dict], user_dict: Dict[int, Dict]) -> Optional[Post]:
        """Parse a search result topic into a Post object."""
        try:
            # Find the first post of this topic
            topic_post = None
            for post in posts_data:
                if post.get('topic_id') == topic['id']:
                    topic_post = post
                    break

            # Get author info
            author_id = topic.get('created_by_id') or (topic_post.get('user_id') if topic_post else None)
            author_info = user_dict.get(author_id, {}) if author_id else {}

            # Parse content preview
            if topic_post and topic_post.get('blurb'):
                content_preview = topic_post['blurb'][:200]
            else:
                content_preview = topic.get('title', '')[:200]

            # Parse timestamp
            created_at = topic.get('created_at', '')
            timestamp = datetime.fromisoformat(created_at.replace('Z', '+00:00')) if created_at else datetime.now()

            # Build post URL
            post_url = f"{self.forum.base_url}/t/{topic.get('slug', '')}/{topic.get('id', '')}"

            return Post(
                id=str(topic.get('id', '')),
                title=topic.get('title', 'Untitled'),
                author=author_info.get('username', 'Unknown'),
                author_avatar=f"{self.forum.base_url}{author_info.get('avatar_template', '').replace('{size}', '45')}" if author_info.get('avatar_template') else None,
                timestamp=timestamp,
                content_preview=content_preview,
                url=post_url,
                forum_name=self.forum.name,
                forum_url=self.forum.url,
                reply_count=topic.get('posts_count', 1) - 1,
                like_count=topic.get('like_count', 0)
            )

        except Exception as e:
            print(f"Error parsing search topic {topic.get('id')}: {e}")
            return None

    def search_all_keywords(self, keywords: List[str], limit_per_keyword: int = 10) -> Dict[str, List[Post]]:
        """Search for multiple keywords and return results grouped by keyword."""
        results = {}

        for keyword in keywords:
            print(f"  Searching for '{keyword}' in {self.forum.name}...")
            posts = self.search_posts(keyword, limit_per_keyword)
            results[keyword] = posts

            # Add a small delay to avoid rate limiting
            time.sleep(0.5)

        return results