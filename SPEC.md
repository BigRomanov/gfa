# Project Specification: Discourse Forum Aggregator

## Overview
A Python application that aggregates the latest posts from multiple Discourse forum instances using the Discourse API.

## Functional Requirements

### Core Features
1. **Forum Management**
   - Maintain a configurable list of Discourse forum URLs
   - Support multiple forum instances simultaneously
   - Handle authentication for each forum (if required)

2. **Post Retrieval**
   - Fetch the 10 most recent posts from each forum
   - Use the Discourse API as defined in `openapi.json`
   - Handle API rate limiting and errors gracefully

3. **Data Processing**
   - Parse and normalize post data from different forums
   - Extract key information: title, author, timestamp, content preview, URL
   - Handle different API response formats if they vary

### Output Format
- Aggregate all posts into a unified structure
- Sort posts by timestamp (most recent first)
- Include source forum identification for each post

## Technical Requirements

### Technology Stack
- **Language**: Python 3.8+
- **HTTP Client**: requests or httpx
- **API Specification**: OpenAPI 3.0 (provided in `openapi.json`)
- **Configuration**: YAML or JSON for forum list management

### Project Structure
```
gfa/
├── SPEC.md
├── CLAUDE.md
├── README.md
├── openapi.json
├── requirements.txt
├── config/
│   └── forums.yaml        # List of forum configurations
├── src/
│   ├── __init__.py
│   ├── main.py           # Entry point
│   ├── client.py         # Discourse API client
│   ├── aggregator.py     # Post aggregation logic
│   └── models.py         # Data models
└── tests/
    └── test_*.py
```

### Configuration Format
```yaml
forums:
  - name: "Forum 1"
    url: "https://forum1.example.com"
    api_key: "optional_api_key"
  - name: "Forum 2"
    url: "https://forum2.example.com"
    api_key: "optional_api_key"
```

### Data Models

#### Post
- `id`: Unique identifier
- `title`: Post title
- `author`: Author username
- `author_avatar`: Avatar URL (optional)
- `timestamp`: Creation timestamp
- `content_preview`: First 200 characters of content
- `url`: Direct link to post
- `forum_name`: Source forum name
- `forum_url`: Source forum base URL
- `reply_count`: Number of replies
- `like_count`: Number of likes

## API Integration

### Discourse API Endpoints
Based on the OpenAPI specification:
- `/latest.json` - Get latest posts
- `/posts/{id}.json` - Get specific post details
- Authentication via API key in headers

### Error Handling
- Network timeouts
- Invalid API responses
- Rate limiting (429 responses)
- Authentication failures (401/403)
- Forum unavailability (500/503)

## Performance Requirements
- Support concurrent API requests to multiple forums
- Implement caching to reduce API calls
- Timeout for individual API calls: 30 seconds
- Total execution time for all forums: < 2 minutes

## Keyword Search Feature

### Overview
Enable searching for posts across all configured forums using a list of keywords. Posts found via keyword search will be tracked separately from regular "latest posts" fetches.

### Requirements

#### Configuration
- Global keywords list in `config/forums.yaml`
- Keywords apply to all forums (not forum-specific at this stage)
- Support for multiple keywords

#### Search Implementation
- Search each forum for each keyword using Discourse search API
- Fetch up to 10 latest posts per keyword
- Combine results from all keyword searches
- Remove duplicates (same post found by multiple keywords)

#### Data Tracking
- Track acquisition method for each post:
  - `latest` - Post fetched via latest posts endpoint
  - `keyword:{keyword}` - Post found via keyword search
- Store acquisition metadata in database
- Enable filtering posts by acquisition method

#### Database Schema Changes
- Add `acquisition_method` field to posts table
- Add `acquisition_keyword` field to track which keyword found the post
- Add `keywords_searches` table to log search operations

#### API Integration
- Use Discourse `/search.json` endpoint
- Parameters: `q={keyword}`, `order=latest`
- Handle search-specific response format
- Respect rate limits for search API

### Configuration Format
```yaml
forums:
  - name: "Forum Name"
    url: "https://forum.example.com"
    api_key: ""

keywords:
  - "governance"
  - "proposal"
  - "security"
  - "audit"
```

### CLI Commands
```bash
# Search all forums for configured keywords
python src/main.py --search

# Search for a specific keyword (ad hoc)
python src/main.py --search --keyword "DeFi"

# Search for multiple ad hoc keywords
python src/main.py --search --keyword "DeFi,lending,staking"

# Show posts found by keyword
python src/main.py --show --filter keyword

# Show posts found by specific keyword (using filter)
python src/main.py --show --filter keyword:governance

# Show posts for specific keyword (convenience shortcut)
python src/main.py --show-keyword governance

# Show only latest posts (not from search)
python src/main.py --show --filter latest
```

### Ad Hoc Keyword Search
- Use `--keyword` parameter with `--search` to search for specific keywords without modifying config
- Supports comma-separated keywords for multiple searches
- Ad hoc searches are saved to database with acquisition tracking
- Useful for testing and one-time searches

## Future Enhancements (Out of Scope for MVP)
- Database storage for historical data ✓ (Implemented)
- Web interface for viewing aggregated posts
- Email notifications for new posts
- Filtering by categories/tags
- Full-text search across forums ✓ (Partially implemented via keywords)
- RSS/Atom feed generation
- Per-forum keyword configuration
- Keyword aliases and variations
- Boolean search operators (AND, OR, NOT)