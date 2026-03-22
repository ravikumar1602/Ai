from pathlib import Path
import psutil
import json
import time
import threading
import sqlite3
from datetime import datetime, timedelta

from loguru import logger
import ollama


BASE_DIR = Path("C:/JARVIS/security")
BASELINE_FILE = BASE_DIR / "network_baseline.json"
LOG_DB = BASE_DIR / "threat_logs.db"

BASE_DIR.mkdir(exist_ok=True)


# ---------------- CONFIG ----------------

SUSPICIOUS_PORTS = {4444, 1337, 31337, 6666, 9999}

IGNORE_PORTS = set([80, 443, 8080, 8765, 3000, 5000, 27017])
IGNORE_DYNAMIC_RANGE = range(49152, 65536)

COOLDOWN_TIMES = {
    "LOW": 3600,
    "MEDIUM": 900,
    "HIGH": 0,
    "CRITICAL": 300
}


class ThreatDetector:

    def __init__(self, speak_callback=None):

        self.speak = speak_callback

        self.baseline = {"ports": []}
        self.alert_cooldown = {}
        self.already_alerted = set()

        self.start_time = time.time()

        self._init_db()
        self._load_or_build_baseline()

        threading.Thread(target=self.network_monitor, daemon=True).start()
        threading.Thread(target=self._reset_alert_cache, daemon=True).start()

    # --------------------------------------------------
    # DATABASE
    # --------------------------------------------------

    def _init_db(self):

        conn = sqlite3.connect(LOG_DB)
        cur = conn.cursor()

        cur.execute("""
        CREATE TABLE IF NOT EXISTS logs(
            time TEXT,
            level TEXT,
            message TEXT
        )
        """)

        conn.commit()
        conn.close()

    def _log(self, level, msg):

        conn = sqlite3.connect(LOG_DB)
        cur = conn.cursor()

        cur.execute(
            "INSERT INTO logs VALUES (?,?,?)",
            (datetime.now().isoformat(), level, msg)
        )

        conn.commit()
        conn.close()

        logger.info(f"{level}: {msg}")

    # --------------------------------------------------
    # BASELINE
    # --------------------------------------------------

    def _scan_ports(self):

        ports = set()

        for c in psutil.net_connections():

            if c.laddr:
                ports.add(c.laddr.port)

        return ports

    def _load_or_build_baseline(self):

        if BASELINE_FILE.exists():

            self.baseline = json.loads(BASELINE_FILE.read_text())

            return

        logger.info("Building baseline (5 minutes)...")

        ports = set()

        start = time.time()

        while time.time() - start < 300:

            ports.update(self._scan_ports())

            time.sleep(5)

        self.baseline["ports"] = list(ports)

        BASELINE_FILE.write_text(json.dumps(self.baseline, indent=2))

        logger.info("Baseline created")

    def update_baseline(self):

        self.baseline["ports"] = list(self._scan_ports())

        BASELINE_FILE.write_text(json.dumps(self.baseline, indent=2))

        self.speak("Baseline updated, Sir")

    # --------------------------------------------------
    # OLLAMA ANALYSIS
    # --------------------------------------------------

    def _analyze(self, msg):

        try:

            prompt = f"""
I am a security AI. This alert was triggered:
{msg}

Is this likely a real threat or false positive on a normal Windows PC?

Return JSON:
{{
"is_threat": true/false,
"confidence": 0-100,
"reason": "...",
"recommendation": "..."
}}
"""

            res = ollama.chat(
                model="llama3.2",
                messages=[{"role": "user", "content": prompt}]
            )

            return json.loads(res["message"]["content"])

        except Exception as e:

            logger.error(e)

            return {
                "is_threat": True,
                "confidence": 50,
                "reason": "Analysis failed",
                "recommendation": "Monitor"
            }

    # --------------------------------------------------
    # ALERT CONTROL
    # --------------------------------------------------

    def _should_alert(self, key, level):

        now = time.time()

        if key in self.alert_cooldown:

            if now - self.alert_cooldown[key] < COOLDOWN_TIMES[level]:
                return False

        self.alert_cooldown[key] = now
        return True

    def _reset_alert_cache(self):

        while True:
            time.sleep(21600)  # 6 hours
            self.already_alerted.clear()

    # --------------------------------------------------
    # SMART ALERT
    # --------------------------------------------------

    def _alert(self, level, msg):

        key = f"{level}:{msg}"

        if key in self.already_alerted:
            return

        self.already_alerted.add(key)

        analysis = self._analyze(msg)

        # False positive filter
        if not analysis["is_threat"] and analysis["confidence"] > 70:

            self._log("INFO", f"Filtered: {msg}")
            return

        if not self._should_alert(key, level):
            return

        final_msg = (
            f"Sir, {msg}. "
            f"{analysis['reason']}. "
            f"Threat confidence: {analysis['confidence']} percent. "
            f"My recommendation: {analysis['recommendation']}."
        )

        self._log(level, final_msg)

        if self.speak and level != "INFO":
            self.speak(final_msg)

    # --------------------------------------------------
    # NETWORK MONITOR
    # --------------------------------------------------

    def network_monitor(self):

        while True:

            try:

                current_ports = self._scan_ports()

                for port in current_ports:

                    # ignore normal ports
                    if port in IGNORE_PORTS or port in IGNORE_DYNAMIC_RANGE:
                        continue

                    # only care about suspicious ports
                    if port not in SUSPICIOUS_PORTS:
                        continue

                    if port not in self.baseline["ports"]:

                        self._alert(
                            "HIGH",
                            f"suspicious port {port} opened"
                        )

            except Exception as e:
                logger.error(e)

            time.sleep(30)
