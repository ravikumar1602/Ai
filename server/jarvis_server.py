from pathlib import Path
import ssl
import jwt
import time
import sqlite3
import base64
import json
import subprocess
import datetime

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi import HTTPException
from fastapi.responses import JSONResponse
import uvicorn

from loguru import logger


BASE_DIR = Path("C:/JARVIS/server")
CERT_FILE = BASE_DIR / "cert.pem"
KEY_FILE = BASE_DIR / "key.pem"
DEVICE_DB = BASE_DIR / "devices.db"

JWT_SECRET = "jarvis_super_secret_key"
JWT_ALGO = "HS256"

PORT = 8765

app = FastAPI()

connections = set()
start_time = time.time()


# ---------------------------------------------------
# CERTIFICATE GENERATION
# ---------------------------------------------------

def generate_self_signed():

    if CERT_FILE.exists() and KEY_FILE.exists():
        return

    logger.info("Generating self signed SSL certificate")

    subprocess.call(
        f'openssl req -x509 -nodes -days 365 '
        f'-newkey rsa:2048 '
        f'-keyout "{KEY_FILE}" '
        f'-out "{CERT_FILE}" '
        f'-subj "/CN=jarvis"',
        shell=True
    )


# ---------------------------------------------------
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


# ---------------------------------------------------
# JWT
# ---------------------------------------------------

def create_token(device_id):

    payload = {
        "device_id": device_id,
        "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=24)
    }

    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGO)


def verify_token(token):

    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGO])

    except jwt.ExpiredSignatureError:
        raise HTTPException(401, "Token expired")

    except jwt.InvalidTokenError:
        raise HTTPException(401, "Invalid token")


# ---------------------------------------------------
# AUTH ENDPOINT
# ---------------------------------------------------

@app.post("/auth")
async def auth(data: dict):

    device_id = data.get("device_id")

    if not device_id:
        raise HTTPException(400, "Missing device_id")

    if not device_allowed(device_id):

        logger.warning(f"New device requesting access: {device_id}")

        # In real integration this triggers JARVIS voice approval
        return JSONResponse({
            "status": "pending_approval"
        })

    token = create_token(device_id)

    return {"token": token}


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
            "surveillance": "online"
        },

        "memory_size": "active",

        "threat_level": "normal",

        "camera_count": 2
    }


# ---------------------------------------------------
# COMMAND ROUTER
# ---------------------------------------------------

async def route_command(data):

    cmd_type = data.get("type")

    if cmd_type == "text":

        content = data.get("content")

        # integrate with jarvis_core here
        return {
            "response": f"Processed command: {content}"
        }

    if cmd_type == "voice":

        audio = data.get("audio")

        return {
            "response": "Voice command received"
        }

    if cmd_type == "cameras":

        return {
            "cameras": [
                "https://localhost:8765/camera/0",
                "https://localhost:8765/camera/1"
            ]
        }

    if cmd_type == "status":

        return await status()

    if cmd_type == "alerts":

        alerts = []

        alert_dir = Path("C:/JARVIS/surveillance/alerts")

        for f in sorted(alert_dir.glob("*.jpg"))[-20:]:

            alerts.append(str(f))

        return {"alerts": alerts}

    return {"error": "Unknown command"}


# ---------------------------------------------------
# WEBSOCKET
# ---------------------------------------------------

@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):

    await ws.accept()

    try:

        token_msg = await ws.receive_json()

        token = token_msg.get("token")

        payload = verify_token(token)

        device_id = payload["device_id"]

        if not device_allowed(device_id):

            await ws.close()

            return

        connections.add(ws)

        logger.info(f"Device connected: {device_id}")

        while True:

            data = await ws.receive_json()

            result = await route_command(data)

            await ws.send_json(result)

    except WebSocketDisconnect:

        connections.remove(ws)

        logger.info("Device disconnected")


# ---------------------------------------------------
# SERVER START
# ---------------------------------------------------

def start_server():

    generate_self_signed()

    init_db()

    ssl_ctx = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)

    ssl_ctx.load_cert_chain(str(CERT_FILE), str(KEY_FILE))

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=PORT,
        ssl_certfile=str(CERT_FILE),
        ssl_keyfile=str(KEY_FILE)
    )


if __name__ == "__main__":
    start_server()
