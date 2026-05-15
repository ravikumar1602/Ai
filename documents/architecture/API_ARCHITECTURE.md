# API Architecture

## Existing Endpoints (Preserved)
- `POST /auth`
- `GET /status`
- `GET /health`
- `WS /ws`

## New Endpoints
- `GET /metrics`
- `POST /agentic`

### `POST /agentic`
Request:
```json
{
  "objective": "Analyze this incident and provide an action plan",
  "context": {
    "priority": "high",
    "source": "mobile"
  }
}
```

Response:
```json
{
  "status": "ok",
  "result": {
    "task_id": "b6d4a3ab82f1",
    "objective": "...",
    "selected_agents": ["planning_agent", "retrieval_agent", "reasoning_agent"],
    "results": [],
    "verification": {},
    "reflection": {},
    "summary": "..."
  }
}
```

## WebSocket Commands (`/ws`)
- `type: "text"` classic command
- `type: "voice"` audio command
- `type: "status"` status snapshot
- `type: "alerts"` surveillance alerts
- `type: "agentic"` multi-agent orchestration request
- `type: "rag_search"` hybrid retrieval result list
- `type: "rag_stream"` retrieval stage-by-stage event stream payload

## Realtime Streaming Gateway
Dedicated server (`streaming/websocket_server.py`):
- `WS /stream`
- Actions:
  - `emit`: push stage updates
  - `history`: fetch timeline

## Contract Notes
- Responses keep existing JSON style for mobile compatibility.
- New payloads are additive and do not break existing clients.
