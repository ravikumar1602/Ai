from pathlib import Path
import base64
import datetime
import time
import sqlite3
import re

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi import HTTPException
import uvicorn

from loguru import logger

from agents.master_agent import MasterAgent
from memory.rag_system import get_rag_system
from server.security_config import (
    SecurityConfigError,
    build_uvicorn_ssl_kwargs,
    create_access_token,
    load_security_settings,
    validate_pairing_code,
    verify_access_token,
)


BASE_DIR = Path("C:/JARVIS/server")
DEVICE_DB = BASE_DIR / "devices.db"

PORT = 8765
CAMERA_STREAM_PORT = 8766

app = FastAPI()

connections = set()
start_time = time.time()
runtime_jarvis = None
runtime_voice_engine = None
runtime_master_agent = None
runtime_rag = None


# DATABASE
# ---------------------------------------------------

def init_db():

    conn = sqlite3.connect(DEVICE_DB)

    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS devices(
        device_id TEXT PRIMARY KEY,
        approved INTEGER
    )
    """)

    conn.commit()
    conn.close()


def device_allowed(device_id):

    conn = sqlite3.connect(DEVICE_DB)

    cur = conn.cursor()

    cur.execute(
        "SELECT approved FROM devices WHERE device_id=?",
        (device_id,)
    )

    row = cur.fetchone()

    conn.close()

    if row:
        return row[0] == 1

    return False


def add_device(device_id):

    conn = sqlite3.connect(DEVICE_DB)

    cur = conn.cursor()

    cur.execute(
        "INSERT OR REPLACE INTO devices VALUES (?,1)",
        (device_id,)
    )

    conn.commit()
    conn.close()


@app.post("/auth")
async def auth(data: dict):

    device_id = data.get("device_id")
    pairing_code = data.get("pairing_code")

    if not device_id:
        raise HTTPException(400, "Missing device_id")

    if not validate_pairing_code(pairing_code):
        raise HTTPException(403, "Invalid pairing code")

    if not device_allowed(device_id):
        add_device(device_id)
        logger.info(f"Approved device with pairing code: {device_id}")

    token = create_access_token(device_id)

    return {
        "status": "approved",
        "token": token
    }


# ---------------------------------------------------
# STATUS ENDPOINT
# ---------------------------------------------------

@app.get("/status")
async def status():

    uptime = int(time.time() - start_time)

    return {

        "uptime": uptime,
        "active_connections": len(connections),

        "all_module_status": {
            "voice": "online",
            "memory": "online",
            "security": "online",
            "threat_detection": "online",
            "surveillance": "online",
            "multi_agent": "online" if runtime_master_agent else "offline",
            "hybrid_rag": "online" if runtime_rag else "offline",
        },

        "memory_size": "active",

        "threat_level": "normal",

        "camera_count": 2
    }


@app.get("/health")
async def health():

    return {
        "status": "online",
        "ws_endpoint": f"/ws",
        "camera_stream_port": CAMERA_STREAM_PORT,
        "transport_security": load_security_settings().http_scheme,
    }


@app.get("/metrics")
async def metrics():
    return {
        "active_connections": len(connections),
        "rag_loaded": runtime_rag is not None,
        "agentic_loaded": runtime_master_agent is not None,
    }


@app.post("/agentic")
async def agentic(data: dict):
    objective = data.get("objective")
    context = data.get("context", {})
    if not objective:
        raise HTTPException(400, "Missing objective")
    if runtime_master_agent is None:
        raise HTTPException(503, "Agentic orchestrator unavailable")
    result = await runtime_master_agent.execute(objective, context=context)
    return {"status": "ok", "result": result}


# ---------------------------------------------------
# COMMAND ROUTER
# ---------------------------------------------------

async def route_command(data):

    cmd_type = data.get("type")

    if cmd_type == "text":

        content = data.get("content")

        response = process_text_command(content)

        return response

    if cmd_type == "voice":

        return process_voice_command(data)

    if cmd_type == "cameras":

        return {
            "camera_stream_port": CAMERA_STREAM_PORT,
            "camera_ids": [0, 1]
        }

    if cmd_type == "status":

        return await status()

    if cmd_type == "agentic":
        objective = data.get("objective") or data.get("content")
        if not objective:
            return {"error": "Missing objective"}
        if runtime_master_agent is None:
            return {"error": "Agentic orchestrator unavailable"}
        return await runtime_master_agent.execute(objective, context=data.get("context", {}))

    if cmd_type == "rag_stream":
        query = data.get("query") or data.get("content")
        if not query:
            return {"error": "Missing query"}
        if runtime_rag is None:
            return {"error": "RAG unavailable"}
        events = []
        async for event in runtime_rag.search_streaming(query, top_k=int(data.get("top_k", 5))):
            events.append(event)
        return {"type": "rag_stream", "events": events}

    if cmd_type == "rag_search":
        query = data.get("query") or data.get("content")
        if not query:
            return {"error": "Missing query"}
        if runtime_rag is None:
            return {"error": "RAG unavailable"}
        return {"type": "rag_search", "results": runtime_rag.search(query, top_k=int(data.get("top_k", 5)))}

    if cmd_type == "rag_analytics":
        if runtime_rag is None:
            return {"error": "RAG unavailable"}
        return {"type": "rag_analytics", "history": runtime_rag.analytics.latest(limit=int(data.get("limit", 20)))}

    if cmd_type == "alerts":

        alert_dir = Path("C:/JARVIS/surveillance/alerts")
        alerts = []

        if alert_dir.exists():
            alert_files = sorted(
                alert_dir.glob("*.jpg"),
                key=lambda file_path: file_path.stat().st_mtime,
                reverse=True,
            )[:20]

            for alert_file in alert_files:
                alerts.append(_serialize_alert(alert_file))

        return {
            "type": "alerts",
            "alerts": alerts,
        }

    return {"error": "Unknown command"}


def _serialize_alert(alert_file: Path):

    stats = alert_file.stat()
    captured_at = datetime.datetime.fromtimestamp(
        stats.st_mtime
    ).isoformat(timespec="seconds")
    camera_id = None

    match = re.search(r"cam(\d+)", alert_file.stem)

    if match:
        camera_id = int(match.group(1))

    return {
        "filename": alert_file.name,
        "captured_at": captured_at,
        "camera_id": camera_id,
        "image_path": f"/alerts/{alert_file.name}",
    }


def bind_runtime(jarvis_core=None, voice_engine=None):

    global runtime_jarvis
    global runtime_voice_engine
    global runtime_master_agent
    global runtime_rag

    runtime_jarvis = jarvis_core
    runtime_voice_engine = voice_engine
    runtime_master_agent = MasterAgent()
    runtime_rag = get_rag_system()


def process_text_command(content, speak_response=False):

    if not content:
        return {"error": "Missing command content"}

    if runtime_voice_engine is not None:
        response = runtime_voice_engine.handle_text_command(
            content,
            speak_response=speak_response
        )
        return {"response": response}

    if runtime_jarvis is not None:
        return {"response": runtime_jarvis.ask_model(content)}

    return {"response": f"Processed command: {content}"}


def process_voice_command(data):

    if runtime_voice_engine is None:
        return {"error": "Voice service unavailable"}

    encoded_audio = data.get("audio_base64") or data.get("audio")

    if not encoded_audio:
        return {"error": "Missing audio payload"}

    try:
        audio_bytes = base64.b64decode(encoded_audio)
    except Exception:
        return {"error": "Invalid audio payload"}

    heard_text = runtime_voice_engine.transcribe_audio_bytes(audio_bytes)

    if not heard_text:
        return {
            "error": "Unable to understand audio. Please speak again."
        }

    response = runtime_voice_engine.handle_text_command(
        heard_text,
        speak_response=False
    )

    audio_bytes, audio_codec = runtime_voice_engine.render_speech_audio(response)

    payload = {
        "type": "voice_response",
        "heard_text": heard_text,
        "response": response,
    }

    if audio_bytes and audio_codec:
        payload["audio_base64"] = base64.b64encode(audio_bytes).decode("utf-8")
        payload["audio_codec"] = audio_codec

    return payload


async def authenticate_websocket(ws: WebSocket):

    first_message = await ws.receive_json()

    token = first_message.get("token")
    claimed_device_id = first_message.get("device_id")

    if token:
        payload = verify_access_token(token)

        device_id = payload["device_id"]
        issued_token = token

        if claimed_device_id and claimed_device_id != device_id:
            raise SecurityConfigError("Token device mismatch")

        if not device_allowed(device_id):
            add_device(device_id)
            issued_token = create_access_token(device_id)
            logger.info(f"Restored approved device from valid token: {device_id}")

        return device_id, issued_token

    message_type = first_message.get("type")
    device_id = first_message.get("device_id")
    pairing_code = first_message.get("pairing_code")

    if message_type == "hello" and device_id and validate_pairing_code(pairing_code):

        if not device_allowed(device_id):
            add_device(device_id)
            logger.info(f"Approved websocket device with pairing code: {device_id}")

        return device_id, create_access_token(device_id)

    raise SecurityConfigError("Missing valid token or pairing code")


# ---------------------------------------------------
# WEBSOCKET
# ---------------------------------------------------

@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):

    await ws.accept()
    device_id = None
    access_token = None

    try:

        device_id, access_token = await authenticate_websocket(ws)

        connections.add(ws)

        logger.info(f"Device connected: {device_id}")
        await ws.send_json({
            "type": "connected",
            "device_id": device_id,
            "message": "JARVIS link established",
            "token": access_token,
        })

        while True:

            data = await ws.receive_json()

            result = await route_command(data)

            await ws.send_json(result)

    except WebSocketDisconnect:
        logger.info(f"Device disconnected: {device_id or 'unknown'}")

    except Exception as exc:
        logger.error(f"WebSocket error: {exc}")
        if ws.client_state.name == "CONNECTED":
            try:
                await ws.send_json({
                    "type": "error",
                    "error": str(exc),
                })
            except Exception:
                pass
        await ws.close(code=1008)

    finally:
        connections.discard(ws)


# ---------------------------------------------------
# SERVER START
# ---------------------------------------------------

def start_server(host: str = "0.0.0.0", port: int = PORT, jarvis_core=None, voice_engine=None):

    init_db()
    bind_runtime(jarvis_core=jarvis_core, voice_engine=voice_engine)
    settings = load_security_settings()
    ws_scheme = settings.websocket_scheme
    logger.info(f"Starting JARVIS command server on {ws_scheme}://{host}:{port}/ws")

    uvicorn.run(
        app,
        host=host,
        port=port,
        **build_uvicorn_ssl_kwargs(),
    )


if __name__ == "__main__":
    start_server()
