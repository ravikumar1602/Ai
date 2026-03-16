from pathlib import Path
import json
import sqlite3
import time
import threading
import requests
import os
import datetime
from loguru import logger


BASE_DIR = Path("C:/JARVIS/integrations")
DEVICES_FILE = BASE_DIR / "devices.json"
ROUTINE_DB = BASE_DIR / "routines.db"
ENV_FILE = Path("C:/JARVIS/.env")


class SmartHome:

    def __init__(self, speak_callback=None):

        self.speak = speak_callback

        self.ha_url = None
        self.ha_token = None

        self.devices = []

        self.enabled = False

        self._load_env()

        if not self.ha_url:

            logger.warning("Home Assistant not configured")

            return

        self.enabled = True

        self._init_db()

        self.discover_devices()

        threading.Thread(target=self.monitor_sensors, daemon=True).start()

    # ----------------------------------------------------
    # ENV
    # ----------------------------------------------------

    def _load_env(self):

        if not ENV_FILE.exists():
            return

        for line in ENV_FILE.read_text().splitlines():

            if line.startswith("HA_URL"):
                self.ha_url = line.split("=")[1]

            if line.startswith("HA_TOKEN"):
                self.ha_token = line.split("=")[1]

    # ----------------------------------------------------
    # DB
    # ----------------------------------------------------

    def _init_db(self):

        conn = sqlite3.connect(ROUTINE_DB)

        cur = conn.cursor()

        cur.execute("""
        CREATE TABLE IF NOT EXISTS routines(
            name TEXT PRIMARY KEY,
            state_json TEXT
        )
        """)

        conn.commit()
        conn.close()

    # ----------------------------------------------------
    # HA REQUEST
    # ----------------------------------------------------

    def _headers(self):

        return {
            "Authorization": f"Bearer {self.ha_token}",
            "Content-Type": "application/json",
        }

    def _ha_get(self, endpoint):

        try:

            r = requests.get(
                f"{self.ha_url}/api/{endpoint}",
                headers=self._headers(),
                timeout=5
            )

            return r.json()

        except Exception as e:

            logger.error(e)

            return None

    def _ha_post(self, endpoint, data):

        try:

            requests.post(
                f"{self.ha_url}/api/{endpoint}",
                headers=self._headers(),
                json=data,
                timeout=5
            )

        except Exception as e:

            logger.error(e)

    # ----------------------------------------------------
    # DEVICE DISCOVERY
    # ----------------------------------------------------

    def discover_devices(self):

        if not self.enabled:
            return

        states = self._ha_get("states")

        if not states:
            return

        devices = []

        for d in states:

            devices.append({
                "entity_id": d["entity_id"],
                "state": d["state"],
                "name": d["attributes"].get("friendly_name", d["entity_id"])
            })

        DEVICES_FILE.write_text(json.dumps(devices, indent=2))

        self.devices = devices

        logger.info(f"Discovered {len(devices)} HA devices")

    # ----------------------------------------------------
    # COMMAND PARSER
    # ----------------------------------------------------

    def handle_command(self, text):

        if not self.enabled:
            return

        text = text.lower()

        if "turn on" in text:

            device = text.replace("jarvis", "").replace("turn on", "").strip()

            self._toggle_device(device, "turn_on")

        elif "turn off" in text:

            device = text.replace("jarvis", "").replace("turn off", "").strip()

            self._toggle_device(device, "turn_off")

        elif "lock" in text:

            device = text.replace("jarvis", "").replace("lock", "").strip()

            self._toggle_device(device, "lock")

        elif "temperature" in text and "set" in text:

            parts = text.split()

            for p in parts:

                if p.isdigit():

                    self._set_temperature(int(p))

        elif "home status" in text:

            self.report_status()

    # ----------------------------------------------------
    # DEVICE CONTROL
    # ----------------------------------------------------

    def _toggle_device(self, name, service):

        for d in self.devices:

            if name in d["name"].lower():

                domain = d["entity_id"].split(".")[0]

                self._ha_post(
                    f"services/{domain}/{service}",
                    {"entity_id": d["entity_id"]}
                )

                if self.speak:

                    self.speak(f"{name} {service.replace('_',' ')}")

                return

    def _set_temperature(self, value):

        for d in self.devices:

            if d["entity_id"].startswith("climate"):

                self._ha_post(
                    "services/climate/set_temperature",
                    {
                        "entity_id": d["entity_id"],
                        "temperature": value
                    }
                )

                if self.speak:
                    self.speak(f"Temperature set to {value}")

    # ----------------------------------------------------
    # ROUTINES
    # ----------------------------------------------------

    def save_routine(self, name):

        states = self._ha_get("states")

        if not states:
            return

        conn = sqlite3.connect(ROUTINE_DB)

        cur = conn.cursor()

        cur.execute(
            "INSERT OR REPLACE INTO routines VALUES (?,?)",
            (name, json.dumps(states))
        )

        conn.commit()
        conn.close()

        if self.speak:
            self.speak(f"Routine {name} saved")

    def activate_routine(self, name):

        conn = sqlite3.connect(ROUTINE_DB)

        cur = conn.cursor()

        cur.execute(
            "SELECT state_json FROM routines WHERE name=?",
            (name,)
        )

        row = cur.fetchone()

        conn.close()

        if not row:
            return

        states = json.loads(row[0])

        for s in states:

            entity = s["entity_id"]

            domain = entity.split(".")[0]

            self._ha_post(
                f"services/{domain}/turn_on",
                {"entity_id": entity}
            )

        if self.speak:
            self.speak(f"Activating {name}")

    # ----------------------------------------------------
    # SENSOR MONITOR
    # ----------------------------------------------------

    def monitor_sensors(self):

        while True:

            try:

                states = self._ha_get("states")

                if not states:
                    time.sleep(30)
                    continue

                for d in states:

                    name = d["attributes"].get("friendly_name", "")

                    state = d["state"]

                    # door alert
                    if "door" in name.lower() and state == "open":

                        opened = datetime.datetime.now()

                        time.sleep(300)

                        check = self._ha_get(f"states/{d['entity_id']}")

                        if check and check["state"] == "open":

                            if self.speak:
                                self.speak(f"Sir, {name} is still open")

                    # temperature alert
                    if "temperature" in name.lower():

                        try:

                            if float(state) > 30:

                                if self.speak:
                                    self.speak(
                                        f"Sir, it's getting warm in {name}"
                                    )

                        except:
                            pass

                    # motion alert
                    if "motion" in name.lower() and state == "on":

                        hour = datetime.datetime.now().hour

                        if hour >= 23 or hour <= 5:

                            if self.speak:
                                self.speak(
                                    f"Sir, motion detected in {name}"
                                )

            except Exception as e:

                logger.error(e)

            time.sleep(10)

    # ----------------------------------------------------
    # STATUS REPORT
    # ----------------------------------------------------

    def report_status(self):

        states = self._ha_get("states")

        if not states:
            return

        lights_on = []
        doors_open = []

        temperature = None

        for d in states:

            entity = d["entity_id"]
            state = d["state"]
            name = d["attributes"].get("friendly_name", entity)

            if entity.startswith("light") and state == "on":
                lights_on.append(name)

            if "door" in name.lower() and state == "open":
                doors_open.append(name)

            if "temperature" in name.lower():
                temperature = state

        msg = "Sir, "

        if lights_on:
            msg += f"lights on: {', '.join(lights_on)}. "
        else:
            msg += "all lights are off. "

        if temperature:
            msg += f"temperature {temperature}. "

        if doors_open:
            msg += f"doors open: {', '.join(doors_open)}."
        else:
            msg += "all doors appear closed."

        if self.speak:
            self.speak(msg)
