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

## Future Enhancements (Out of Scope for MVP)
- Database storage for historical data
- Web interface for viewing aggregated posts
- Email notifications for new posts
- Filtering by categories/tags
- Full-text search across forums
- RSS/Atom feed generation