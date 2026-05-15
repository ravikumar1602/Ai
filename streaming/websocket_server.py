from __future__ import annotations

import asyncio
import json
from typing import Dict, Set

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from loguru import logger
import uvicorn

from streaming.thinking_stream import ThinkingStream


app = FastAPI(title="JARVIS Streaming Gateway")
thinking_stream = ThinkingStream()
clients: Set[WebSocket] = set()


@app.websocket("/stream")
async def stream_endpoint(ws: WebSocket) -> None:
    await ws.accept()
    clients.add(ws)
    try:
        while True:
            payload = await ws.receive_json()
            action = payload.get("action")
            if action == "emit":
                await thinking_stream.emit(
                    task_id=payload["task_id"],
                    stage=payload.get("stage", "update"),
                    detail=payload.get("detail", ""),
                )
                await _broadcast({"type": "thinking", **payload})
            elif action == "history":
                events = await thinking_stream.list_events(payload["task_id"], limit=payload.get("limit", 100))
                await ws.send_json({"type": "history", "task_id": payload["task_id"], "events": events})
            else:
                await ws.send_json({"type": "error", "message": "Unsupported action"})
    except WebSocketDisconnect:
        logger.info("Streaming client disconnected")
    finally:
        clients.discard(ws)


async def _broadcast(message: Dict) -> None:
    closed = []
    for client in clients:
        try:
            await client.send_json(message)
        except Exception:
            closed.append(client)
    for client in closed:
        clients.discard(client)


async def push_system_event(task_id: str, stage: str, detail: str) -> None:
    await thinking_stream.emit(task_id=task_id, stage=stage, detail=detail)
    await _broadcast(
        {
            "type": "thinking",
            "task_id": task_id,
            "stage": stage,
            "detail": detail,
        }
    )


def start_streaming_server(host: str = "0.0.0.0", port: int = 8770) -> None:
    logger.info(f"Starting JARVIS thinking stream server on ws://{host}:{port}/stream")
    uvicorn.run(app, host=host, port=port)
