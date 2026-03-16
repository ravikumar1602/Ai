from pathlib import Path
import psutil
import json
import time
import subprocess
import threading
from datetime import datetime

from loguru import logger


BASE_DIR = Path(__file__).resolve().parent
BASELINE_FILE = BASE_DIR / "network_baseline.json"
LOG_DIR = BASE_DIR / "threat_logs"

LOG_DIR.mkdir(exist_ok=True)


class ThreatDetector:

    def __init__(self, alert_callback=None):

        """
        alert_callback(level, message, actions)

        Example:
        alert_callback(
            level="warning",
            message="Unknown outbound connection to 45.23.12.9",
            actions=["block_ip","monitor","ignore"]
        )
        """

        self.alert_callback = alert_callback

        self.baseline = {}
        self.process_baseline = set()

        self.prev_bytes_sent = 0
        self.prev_bytes_recv = 0

        self.wifi_last_signal = None
        self.wifi_drop_count = 0

        self.whitelist = {
            "system",
            "svchost.exe",
            "explorer.exe",
            "python.exe",
            "ollama.exe",
            "jarvis"
        }

        self._init_baseline()

    # -------------------------------------------------------
    # BASELINE INITIALIZATION
    # -------------------------------------------------------

    def _init_baseline(self):

        if BASELINE_FILE.exists():

            self.baseline = json.loads(BASELINE_FILE.read_text())

        else:

            self.baseline = self._scan_network()

            BASELINE_FILE.write_text(json.dumps(self.baseline, indent=2))

        self.process_baseline = {
            p.name().lower()
            for p in psutil.process_iter()
        }

    # -------------------------------------------------------
    # NETWORK SCAN
    # -------------------------------------------------------

    def _scan_network(self):

        connections = psutil.net_connections()

        open_ports = set()
        remote_ips = set()

        for c in connections:

            if c.laddr:
                open_ports.add(c.laddr.port)

            if c.raddr:
                remote_ips.add(c.raddr.ip)

        return {
            "ports": list(open_ports),
            "ips": list(remote_ips)
        }

    # -------------------------------------------------------
    # NETWORK MONITOR
    # -------------------------------------------------------

    def network_monitor(self):

        while True:

            try:

                current = self._scan_network()

                # NEW OPEN PORT
                for port in current["ports"]:

                    if port not in self.baseline["ports"]:

                        self._alert(
                            "warning",
                            f"New open port detected: {port}",
                            ["monitor", "ignore"]
                        )

                # NEW OUTBOUND IP
                for ip in current["ips"]:

                    if ip not in self.baseline["ips"]:

                        self._alert(
                            "warning",
                            f"Unknown outbound connection to {ip}",
                            ["block_ip", "monitor", "ignore"]
                        )

                # DATA SPIKE
                io = psutil.net_io_counters()

                if self.prev_bytes_sent:

                    sent_delta = io.bytes_sent - self.prev_bytes_sent

                    if sent_delta > 50 * 1024 * 1024:  # 50MB spike

                        self._alert(
                            "suspicious",
                            f"Sudden outbound traffic spike: {sent_delta/1024/1024:.1f} MB",
                            ["monitor", "ignore"]
                        )

                self.prev_bytes_sent = io.bytes_sent
                self.prev_bytes_recv = io.bytes_recv

            except Exception as e:

                logger.error(e)

            time.sleep(30)

    # -------------------------------------------------------
    # WIFI SIGNAL CHECK
    # -------------------------------------------------------

    def _get_wifi_signal(self):

        try:

            result = subprocess.check_output(
                "netsh wlan show interfaces",
                shell=True
            ).decode()

            for line in result.split("\n"):

                if "Signal" in line:

                    val = int(line.split(":")[1].strip().replace("%", ""))

                    return val

        except:

            return None

    # -------------------------------------------------------

    def wifi_monitor(self):

        while True:

            signal = self._get_wifi_signal()

            if signal is None:

                time.sleep(10)
                continue

            if self.wifi_last_signal is None:

                self.wifi_last_signal = signal
                time.sleep(10)
                continue

            drop = self.wifi_last_signal - signal

            if drop > 40:

                self.wifi_drop_count += 1

                if self.wifi_drop_count >= 3:

                    self._alert(
                        "warning",
                        "Possible WiFi jamming detected",
                        ["monitor", "ignore"]
                    )

            else:

                self.wifi_drop_count = 0

            self.wifi_last_signal = signal

            time.sleep(10)

    # -------------------------------------------------------
    # PROCESS MONITOR
    # -------------------------------------------------------

    def process_monitor(self):

        while True:

            try:

                for proc in psutil.process_iter(["pid", "name", "exe"]):

                    name = (proc.info["name"] or "").lower()

                    if name not in self.process_baseline and name not in self.whitelist:

                        self._alert(
                            "suspicious",
                            f"Unknown process started: {name} ({proc.info['exe']})",
                            ["kill_process", "monitor", "ignore"]
                        )

                        self.process_baseline.add(name)

            except Exception as e:

                logger.error(e)

            time.sleep(15)

    # -------------------------------------------------------
    # ALERT SYSTEM
    # -------------------------------------------------------

    def _alert(self, level, message, actions):

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        log_file = LOG_DIR / f"{datetime.now().date()}.log"

        log_entry = f"[{timestamp}] {level.upper()} : {message}\n"

        with open(log_file, "a") as f:
            f.write(log_entry)

        logger.warning(log_entry)

        if self.alert_callback:

            self.alert_callback(level, message, actions)

    # -------------------------------------------------------
    # COUNTERMEASURES
    # -------------------------------------------------------

    def block_ip(self, ip):

        subprocess.call(
            f'netsh advfirewall firewall add rule name="JARVIS_BLOCK_{ip}" dir=out action=block remoteip={ip}',
            shell=True
        )

    # -------------------------------------------------------

    def kill_process(self, pid):

        try:
            psutil.Process(pid).terminate()
        except:
            pass

    # -------------------------------------------------------

    def lockdown_mode(self):

        subprocess.call(
            'netsh advfirewall set allprofiles state on',
            shell=True
        )

    # -------------------------------------------------------

    def log_only(self, msg):

        logger.info(msg)

    # -------------------------------------------------------
    # START ALL MONITORS
    # -------------------------------------------------------

    def start(self):

        threads = [

            threading.Thread(target=self.network_monitor, daemon=True),
            threading.Thread(target=self.wifi_monitor, daemon=True),
            threading.Thread(target=self.process_monitor, daemon=True)

        ]

        for t in threads:
            t.start()

        logger.info("Threat detector started")
