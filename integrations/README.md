# JARVIS Smart Home Integration

## Overview

The `smart_home.py` module provides seamless integration with Home Assistant, enabling JARVIS to control and monitor your smart home devices through natural voice commands.

## Features

- **Auto Device Discovery**: Automatically discovers all Home Assistant devices
- **Natural Voice Commands**: Intuitive control of lights, locks, climate, and more
- **Routine Management**: Save and activate custom scenes/routines
- **Real-time Monitoring**: Background sensor monitoring with alerts
- **Status Reports**: Comprehensive home status summaries
- **Graceful Fallback**: Disables automatically if Home Assistant not configured

## Configuration

Add to your `.env` file in `C:/JARVIS/`:

```bash
HA_URL=http://your-home-assistant-url:8123
HA_TOKEN=your_long_lived_access_token
```

### Getting Home Assistant Token

1. Go to Home Assistant → Profile → Long-Lived Access Tokens
2. Create new token with name "JARVIS"
3. Copy the token and add to `.env` file

## Installation

Dependencies are already included in requirements.txt:
- `requests` - HTTP API calls
- `websockets` - Real-time updates (future)
- `sqlite3` - Routine storage
- `pathlib` - File operations
- `loguru` - Logging

## Usage

### Basic Integration

```python
from integrations.smart_home import SmartHome

# Initialize with voice callback
smart_home = SmartHome(speak_callback=voice.speak)

# Handle voice commands
smart_home.handle_command(user_text)
```

### Voice Commands

**Device Control:**
- "Jarvis turn on living room lights"
- "Jarvis turn off all lights"
- "Jarvis lock the front door"
- "Jarvis set bedroom temperature to 22"

**Status & Information:**
- "Jarvis home status"

**Routines:**
- "Jarvis save this as movie mode"
- "Jarvis activate movie mode"

## Example Interactions

### Device Control
**User**: "Jarvis turn on kitchen lights"

**JARVIS**: "kitchen lights turn on"

### Temperature Control
**User**: "Jarvis set bedroom temperature to 22"

**JARVIS**: "Temperature set to 22"

### Status Report
**User**: "Jarvis home status"

**JARVIS**: "Sir, lights on: living room, kitchen. temperature 22.5. all doors appear closed."

### Routine Management
**User**: "Jarvis save this as movie mode"

**JARVIS**: "Routine movie mode saved"

**Later**: "Jarvis activate movie mode"

**JARVIS**: "Activating movie mode"

## Monitoring & Alerts

The module runs background monitoring for:

### Door Alerts
- Monitors door sensors
- Alerts if doors remain open for 5+ minutes
- Example: "Sir, front door is still open"

### Temperature Alerts
- Monitors temperature sensors
- Alerts if temperature exceeds 30°C
- Example: "Sir, it's getting warm in living room"

### Motion Alerts
- Monitors motion sensors during night hours (11 PM - 5 AM)
- Example: "Sir, motion detected in hallway"

## File Structure

```
C:\JARVIS\integrations\
├── smart_home.py           # Main smart home module
├── __init__.py            # Python package init
├── devices.json           # Discovered devices cache
├── routines.db            # SQLite routine storage
└── README.md              # This documentation
```

## API Methods

### `handle_command(text)`
Processes natural language voice commands and converts to Home Assistant actions.

### `discover_devices()`
Refreshes device list from Home Assistant API.

### `save_routine(name)`
Saves current device states as a named routine.

### `activate_routine(name)`
Restores device states from saved routine.

### `report_status()`
Provides comprehensive home status summary.

## Device Support

Automatically supports all Home Assistant device types:
- **Lights**: on/off, brightness, color
- **Switches**: general on/off control
- **Climate**: temperature control, modes
- **Locks**: lock/unlock operations
- **Sensors**: monitoring and alerts
- **Covers**: blinds, curtains, garage doors

## Security

- Uses Home Assistant's long-lived access tokens
- All API calls use HTTPS when available
- Local network operation recommended
- No cloud dependencies

## Troubleshooting

### Not Configured
If you see "Home Assistant not configured" in logs:
1. Check `.env` file exists in `C:/JARVIS/`
2. Verify `HA_URL` and `HA_TOKEN` are set correctly
3. Ensure Home Assistant is accessible from network

### Device Not Found
If JARVIS can't find a device:
1. Check device has friendly name in Home Assistant
2. Run `smart_home.discover_devices()` to refresh
3. Verify device is exposed to Home Assistant API

### Connection Issues
If commands fail:
1. Verify Home Assistant URL is accessible
2. Check token has sufficient permissions
3. Review Home Assistant logs for API errors

## Privacy

- All device states stored locally in SQLite
- No data sent to external services
- Monitoring runs locally on your network
- Routines stored encrypted in local database
