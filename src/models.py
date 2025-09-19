from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class Post:
    id: str
    title: str
    author: str
    author_avatar: Optional[str]
    timestamp: datetime
    content_preview: str
    url: str
    forum_name: str
    forum_url: str
    reply_count: int
    like_count: int

    def __str__(self):
        return (
            f"[{self.forum_name}] {self.title}\n"
            f"  Author: {self.author}\n"
            f"  Posted: {self.timestamp.strftime('%Y-%m-%d %H:%M')}\n"
            f"  Replies: {self.reply_count}, Likes: {self.like_count}\n"
            f"  URL: {self.url}\n"
            f"  Preview: {self.content_preview[:100]}..."
        )


@dataclass
class Forum:
    name: str
    url: str
    api_key: Optional[str] = None

    @property
    def base_url(self) -> str:
        return self.url.rstrip('/')

    def get_latest_endpoint(self) -> str:
        return f"{self.base_url}/latest.json"