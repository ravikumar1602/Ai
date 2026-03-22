import asyncio
import json
from pathlib import Path
import sqlite3
import sys
import threading
import time
import urllib.request

import websockets

ROOT_DIR = Path(__file__).resolve().parents[1]

if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from server.jarvis_server import DEVICE_DB, start_server
from server.security_config import load_security_settings


TEST_HOST = "127.0.0.1"
TEST_PORT = 8875


def wait_for_server(timeout: float = 10.0) -> None:
    deadline = time.time() + timeout
    url = f"http://{TEST_HOST}:{TEST_PORT}/health"

    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=1) as response:
                if response.status == 200:
                    return
        except Exception:
            time.sleep(0.2)

    raise TimeoutError("Timed out waiting for the JARVIS server to start")


def clear_device(device_id: str) -> None:
    conn = sqlite3.connect(DEVICE_DB)
    cur = conn.cursor()
    cur.execute("DELETE FROM devices WHERE device_id=?", (device_id,))
    conn.commit()
    conn.close()


async def verify_websocket() -> None:
    uri = f"ws://{TEST_HOST}:{TEST_PORT}/ws"
    pairing_code = load_security_settings().pairing_code
    device_id = "test_device"
    issued_token = None

    async with websockets.connect(uri) as websocket:
        await websocket.send(
            json.dumps(
                {
                    "type": "hello",
                    "device_id": device_id,
                    "pairing_code": pairing_code,
                }
            )
        )

        connected_message = json.loads(await websocket.recv())
        assert connected_message["type"] == "connected", connected_message
        assert "token" in connected_message, connected_message
        issued_token = connected_message["token"]

        await websocket.send(
            json.dumps(
                {
                    "type": "text",
                    "content": "system status",
                }
            )
        )

        command_response = json.loads(await websocket.recv())
        assert "Processed command: system status" == command_response["response"]

    clear_device(device_id)

    async with websockets.connect(uri) as websocket:
        await websocket.send(
            json.dumps(
                {
                    "token": issued_token,
                    "device_id": device_id,
                }
            )
        )

        reconnected_message = json.loads(await websocket.recv())
        assert reconnected_message["type"] == "connected", reconnected_message


def main() -> None:
    threading.Thread(
        target=start_server,
        kwargs={"host": TEST_HOST, "port": TEST_PORT},
        daemon=True,
    ).start()

    wait_for_server()
    asyncio.run(verify_websocket())
    print("Connection test passed")


if __name__ == "__main__":
    main()
