# GFA - Get Forum Articles (Discourse Forum Aggregator)

A Python application that aggregates the latest posts from multiple Discourse forum instances.

## Features

- Fetches the 10 most recent posts from each configured Discourse forum
- Supports multiple forum instances
- Unified data format for posts from different forums
- Configurable via YAML

## Installation

1. Clone the repository
2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Configuration

Edit `config/forums.yaml` to add your Discourse forum instances:

```yaml
forums:
  - name: "Your Forum Name"
    url: "https://your-discourse-forum.com"
    api_key: "optional_api_key"
```

## Usage

```bash
python src/main.py
```

## Project Structure

- `src/` - Main application code
- `config/` - Configuration files
- `tests/` - Unit tests
- `openapi.json` - Discourse API specification

## Requirements

- Python 3.8+
- See `requirements.txt` for package dependencies