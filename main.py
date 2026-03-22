from pathlib import Path
import yaml
import sys
import os
import socket

from rich.console import Console
from rich.panel import Panel
from loguru import logger

from core.jarvis_core import JarvisCore
from core.jarvis_agent import JarvisAgent
from voice.voice_engine import VoiceEngine
from security.owner_auth import OwnerAuth
from security.threat_detector import ThreatDetector
from core.self_healer import SelfHealer
from intelligence.people_intel import PeopleIntel
from integrations.smart_home import SmartHome
from surveillance.camera_system import CameraSystem
from server.jarvis_server import start_server
from core.feature_builder import check_capability_and_build, build_feature_from_request
import threading

from server.security_config import SECURITY_ENV_PATH, load_security_settings

console = Console()
voice = None

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config.yaml"


# -------------------------------------------------

def show_ascii():

    ascii_art = """
        ██╗ █████╗ ██████╗ ██╗   ██╗██╗███████╗
        ██║██╔══██╗██╔══██╗██║   ██║██║██╔════╝
        ██║███████║██████╔╝██║   ██║██║███████╗
   ██   ██║██╔══██║██╔══██╗╚██╗ ██╔╝██║╚════██║
   ╚█████╔╝██║  ██║██║  ██║ ╚████╔╝ ██║███████║
    ╚════╝ ╚═╝  ╚═╝╚═╝  ╚═╝  ╚═══╝  ╚═╝╚══════╝
    """

    console.print(Panel(ascii_art, title="JARVIS SYSTEM"))


# -------------------------------------------------

def load_config():

    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def get_local_ip():

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    try:
        sock.connect(("8.8.8.8", 80))
        return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        sock.close()


# -------------------------------------------------

def init_logging(config):

    log_path = BASE_DIR / config["logs"]["main_log"]

    log_path.parent.mkdir(parents=True, exist_ok=True)

    logger.add(
        log_path,
        rotation="5 MB",
        retention="10 days"
    )


# -------------------------------------------------

def threat_voice_alert(level, message, actions):
    if level == "suspicious":
        voice.speak(f"Sir, suspicious activity detected. {message}. Should I monitor and log?")
    elif level == "warning":
        voice.speak(f"Sir, possible threat detected. {message}. Options: {', '.join(actions)}.")
    elif level == "critical":
        voice.speak(f"Sir, CRITICAL threat. {message}. Immediate action required.")

def threat_speak_wrapper(message):
    """Wrapper for the new threat detector that expects a speak_callback"""
    voice.speak(message)

# -------------------------------------------------

def main():
    global voice

    show_ascii()

    # ---------------- SECURITY ----------------

    auth = OwnerAuth()

    if not auth.hardware_check():

        console.print("[red]Access denied[/red]")

        sys.exit(1)

    if not auth.verify_owner():

        console.print("[red]Access denied[/red]")

        sys.exit(1)

    console.print("[bold green]Welcome back, Sir. JARVIS online.[/bold green]")

    # ---------------- JARVIS START ----------------

    config = load_config()

    init_logging(config)

    jarvis = JarvisCore(config)

    voice = VoiceEngine(jarvis)

    # ---------------- SURVEILLANCE SYSTEM ----------------

    camera_system = CameraSystem(speak_callback=voice.speak)

    camera_count = len(camera_system.cameras)

    console.print(f"[Surveillance: Online - {camera_count} cameras detected]")

    # ---------------- MOBILE SERVER ----------------

    security_settings = load_security_settings()

    threading.Thread(
        target=start_server,
        kwargs={
            "jarvis_core": jarvis,
            "voice_engine": voice,
        },
        daemon=True
    ).start()

    server_ip = get_local_ip()

    console.print(
        f"[Mobile/Web Server: Online - "
        f"{security_settings.websocket_scheme}://{server_ip}:8765/ws]"
    )
    console.print(
        f"[Camera Stream: Online - "
        f"{security_settings.http_scheme}://{server_ip}:8766/camera/0]"
    )
    console.print(f"[Device Pairing Code: {security_settings.pairing_code}]")
    console.print(f"[Security File: {SECURITY_ENV_PATH}]")

    # ---------------- INTELLIGENCE MODULE ----------------

    people_intel = PeopleIntel(
        speak_callback=voice.speak,
        memory_callback=jarvis.memory.remember
    )

    console.print("[OSINT Module: Online]")

    # ---------------- SMART HOME ----------------

    ha_url = ""

    env_file = BASE_DIR / ".env"

    if env_file.exists():
        for line in env_file.read_text().splitlines():
            if line.startswith("HA_URL"):
                ha_url = line.split("=")[1].strip()

    if ha_url:
        smart_home = SmartHome(speak_callback=voice.speak)
        jarvis._smart_home = smart_home  # Store for voice engine access
        console.print("[Smart Home: Online]")
    else:
        smart_home = None
        jarvis._smart_home = None
        console.print("[Smart Home: Disabled - No HA configured]")

    # ---------------- SECURITY SYSTEMS ----------------

    # Threat detection
    detector = ThreatDetector(speak_callback=threat_speak_wrapper)

    # Self healing
    healer = SelfHealer(
        jarvis_voice_callback=voice.speak,
        owner_input_callback=getattr(voice, "get_yes_no", None)
    )

    console.print("[Threat Detection: Online]")
    console.print("[Self Healing: Online]")

    # ---------------- MASTER BRAIN ----------------

    agent = JarvisAgent(
        jarvis_core=jarvis,
        voice=voice,
        memory=jarvis.memory,
        smart_home=smart_home,
        people_intel=people_intel,
        camera_system=camera_system,
        feature_builder=None,  # Will be initialized on demand
        threat_detector=detector
    )

    console.print("[Master Brain: Online]")

    try:

        # Start the master agent loop
        agent.run()

    except KeyboardInterrupt:

        console.print("\n[red]JARVIS going offline, Sir[/red]")


# -------------------------------------------------

if __name__ == "__main__":
    main()
