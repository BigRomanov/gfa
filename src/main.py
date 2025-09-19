#!/usr/bin/env python3
import sys
import argparse
from pathlib import Path

# Add src to path to allow imports
sys.path.insert(0, str(Path(__file__).parent))

from aggregator import ForumAggregator


def main():
    """Main entry point for the forum aggregator."""
    parser = argparse.ArgumentParser(description='Discourse Forum Aggregator')
    parser.add_argument('--fetch', action='store_true', help='Fetch new posts from forums')
    parser.add_argument('--search', action='store_true', help='Search for keywords across forums')
    parser.add_argument('--show', action='store_true', help='Show posts from database')
    parser.add_argument('--show-keyword', type=str, help='Show posts found by specific keyword (convenience shortcut)')
    parser.add_argument('--stats', action='store_true', help='Show database statistics')
    parser.add_argument('--limit', type=int, default=10, help='Number of posts to display (default: 10)')
    parser.add_argument('--forum', type=str, help='Filter posts by forum name')
    parser.add_argument('--filter', type=str, help='Filter posts by acquisition method (latest, keyword, keyword:specific)')
    parser.add_argument('--keyword', type=str, help='Ad hoc keyword(s) to search (comma-separated for multiple)')

    args = parser.parse_args()

    aggregator = ForumAggregator()

    # Handle --show-keyword shortcut
    if args.show_keyword:
        print(f"Loading posts for keyword '{args.show_keyword}'...\n")
        posts = aggregator.get_posts_from_db(
            limit=args.limit,
            forum_name=args.forum,
            filter_type=f"keyword:{args.show_keyword}"
        )

        if posts:
            print(f"Posts found with keyword '{args.show_keyword}':\n")
            aggregator.display_posts(posts, limit=args.limit)
        else:
            print(f"No posts found for keyword '{args.show_keyword}'. Try searching first with:")
            print(f"  python src/main.py --search --keyword '{args.show_keyword}'")
        return

    # Default action if no flags provided
    if not any([args.fetch, args.search, args.show, args.stats]):
        args.fetch = True
        args.show = True

    if args.search:
        # Determine which keywords to use
        if args.keyword:
            # Use ad hoc keywords from command line
            keywords = [k.strip() for k in args.keyword.split(',')]
            print(f"Ad hoc keywords: {', '.join(keywords)}")
        else:
            # Use configured keywords
            if not aggregator.keywords:
                print("No keywords configured. Please add keywords to config/forums.yaml or use --keyword")
                return
            keywords = aggregator.keywords
            print(f"Configured keywords: {', '.join(keywords)}")

        # Search for keywords across all forums
        posts = aggregator.search_keywords_all_forums(keywords=keywords, limit_per_keyword=args.limit, save_to_db=True)

        if args.show and posts:
            # Display search results
            aggregator.display_posts(posts, limit=args.limit)

    elif args.fetch:
        if not aggregator.forums:
            print("No forums configured. Please add forums to config/forums.yaml")
            return

        print(f"Configured forums: {', '.join([f.name for f in aggregator.forums])}")
        print("Fetching latest posts...\n")

        # Fetch posts from all forums and save to database
        posts = aggregator.fetch_all_posts(posts_per_forum=args.limit, save_to_db=True)

        if args.show and posts:
            # Display fetched results
            aggregator.display_posts(posts, limit=args.limit)

    elif args.show:
        # Show posts from database
        print("Loading posts from database...\n")
        if args.filter:
            print(f"Filter: {args.filter}\n")

        posts = aggregator.get_posts_from_db(limit=args.limit, forum_name=args.forum, filter_type=args.filter)

        if posts:
            aggregator.display_posts(posts, limit=args.limit)
        else:
            print("No posts found in database. Run with --fetch or --search to get new posts.")

    if args.stats:
        aggregator.show_stats()


if __name__ == "__main__":
    main()