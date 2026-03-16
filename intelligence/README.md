# JARVIS Intelligence Module

## Overview

The `people_intel.py` module provides OSINT (Open Source Intelligence) capabilities for JARVIS, enabling public research on individuals while maintaining privacy and security.

## Features

- **DuckDuckGo Search**: Anonymous web searches without API keys
- **Google Dorking**: Advanced search queries for social media and contact info
- **Wikipedia Integration**: Encyclopedia information and summaries
- **NewsAPI Integration**: Recent news mentions and articles
- **PDF Report Generation**: Encrypted PDF reports with findings
- **SQLite Logging**: Complete audit trail of all searches
- **Rate Limiting**: 2-second delays between source requests

## Installation

Install required dependencies:
```bash
pip install -r requirements.txt
```

## Configuration

Create `.env` file in `C:/JARVIS/` with NewsAPI key:
```
NEWS_API_KEY=your_newsapi_key_here
```

## Usage

### Basic Integration

```python
from intelligence.people_intel import PeopleIntel

# Initialize with callbacks
intel = PeopleIntel(
    speak_callback=voice.speak,
    memory_callback=memory.remember
)

# Run intelligence gathering
summary, pdf = intel.run_intel("Elon Musk")
```

### Voice Command Integration

```python
# In your command handler
if "get info on" in command:
    name = command.replace("get info on", "").strip()
    intel = PeopleIntel(
        speak_callback=voice.speak,
        memory_callback=memory.remember
    )
    summary, pdf = intel.run_intel(name)
```

## Example Interaction

**User**: "Jarvis get info on Elon Musk"

**JARVIS**: "Sir, research complete. Found 4 sources. Confidence 82 percent. Full report saved."

**Output Files**:
- Report: `C:\JARVIS\intelligence\reports\Elon_Musk_20260316.secure.pdf`
- Logs: `C:\JARVIS\intelligence\search_logs.db`

## Security Features

- **PDF Encryption**: Reports are encrypted with owner password
- **Search Logging**: All queries logged to SQLite database
- **Rate Limiting**: Prevents API abuse and detection
- **Public Sources Only**: No private or paid data sources

## File Structure

```
C:\JARVIS\intelligence\
├── people_intel.py      # Main intelligence module
├── __init__.py          # Python package init
├── reports\             # Generated PDF reports
└── search_logs.db       # SQLite search database
```

## Methods

### `run_intel(name)`
Main entry point for intelligence gathering.

**Parameters**:
- `name` (str): Target person's name

**Returns**:
- `summary` (str): Brief summary for voice output
- `pdf` (Path): Path to encrypted PDF report

### `research(query)`
Core research method using all available sources.

**Returns**:
- Dict with structured intelligence data

### `delete_report(name)`
Removes all reports for a given name.

## Data Structure

```json
{
    "full_name": "Target Name",
    "possible_aliases": [],
    "social_profiles": [],
    "location_clues": [],
    "professional_info": [],
    "news_mentions": [],
    "confidence_score": 82,
    "sources_used": ["DuckDuckGo", "Google", "Wikipedia", "NewsAPI"]
}
```

## Privacy & Ethics

- Public information only
- No hacking or illegal methods
- All searches logged and auditable
- Reports encrypted for privacy
- Rate limited to avoid detection
