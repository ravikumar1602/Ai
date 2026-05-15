from pathlib import Path
import asyncio
import threading
import sys
import time
import yaml

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from loguru import logger

# ---------------- CORE ----------------
from core.jarvis_core import JarvisCore
from core.jarvis_agent import JarvisAgent
from core.self_healer import SelfHealer
from core.feature_builder import FeatureBuilder
from core.language_engine import LanguageEngine

# ---------------- VOICE ----------------
from voice.voice_engine import VoiceEngine

# ---------------- SECURITY ----------------
from security.owner_auth import OwnerAuth
from security.threat_detector import ThreatDetector

# ---------------- MODULES ----------------
from intelligence.people_intel import PeopleIntel
from integrations.smart_home import SmartHome
from surveillance.camera_system import CameraSystem
from server.jarvis_server import start_server
from background.continuous_ai import ContinuousBackgroundAI
from streaming.websocket_server import start_streaming_server


console = Console()
BASE_DIR = Path("C:/JARVIS")
CONFIG_PATH = BASE_DIR / "config.yaml"


# -------------------------------------------------
# CONFIG LOADING
# -------------------------------------------------

def load_config():
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


# -------------------------------------------------
# ASCII ART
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
    console.print(Panel(ascii_art, style="cyan", title="JARVIS BOOT"))


# -------------------------------------------------
# DASHBOARD
# -------------------------------------------------

def show_dashboard(status):

    table = Table(title="J.A.R.V.I.S ONLINE")

    table.add_column("Module", justify="left")
    table.add_column("Status", justify="center")

    for k, v in status.items():
        table.add_row(k, v)

    console.print(table)


# -------------------------------------------------
# MAIN
# -------------------------------------------------

def main():

    show_ascii()

    # ---------------- SECURITY ----------------

    auth = OwnerAuth()

    if not auth.hardware_check():
        console.print("[red]Access denied[/red]")
        sys.exit(1)

    if not auth.verify_owner():
        console.print("[red]Access denied[/red]")
        sys.exit(1)

    console.print("[green]Welcome back, Sir[/green]")

    # ---------------- INIT STATUS ----------------

    status = {
        "Voice Engine": "Offline",
        "Memory System": "Online ✓",
        "Security": "Online ✓",
        "Threat Detect": "Offline",
        "Self Healing": "Offline",
        "OSINT Module": "Offline",
        "Surveillance": "Offline",
        "Mobile Server": "Offline",
        "Thinking Stream": "Offline",
        "Background AI": "Offline",
        "Smart Home": "Disabled",
        "Language Engine": "Offline"
    }

    # ---------------- CORE ----------------

    config = load_config()
    jarvis = JarvisCore(config)
    voice = VoiceEngine(jarvis)

    status["Voice Engine"] = "Online ✓"

    # ---------------- MEMORY ----------------
    memory = jarvis.memory

    # ---------------- LANGUAGE ENGINE ----------------
    try:
        language_engine = LanguageEngine(memory_callback=memory.remember)
        status["Language Engine"] = "Online ✓"
    except Exception as e:
        logger.error(f"Language engine failed: {e}")
        language_engine = None

    # ---------------- SELF HEALER ----------------
    try:
        healer = SelfHealer(
            jarvis_voice_callback=voice.speak,
            owner_input_callback=None
        )
        status["Self Healing"] = "Online ✓"
    except Exception as e:
        logger.error(e)

    # ---------------- THREAT DETECTOR ----------------
    try:
        threat = ThreatDetector(speak_callback=voice.speak)
        status["Threat Detect"] = "Online ✓"
    except Exception as e:
        logger.error(e)

    # ---------------- SURVEILLANCE ----------------
    try:
        camera_system = CameraSystem(speak_callback=voice.speak)
        status["Surveillance"] = f"Online ✓ ({len(camera_system.cameras)} cams)"
    except Exception as e:
        logger.error(e)
        camera_system = None

    # ---------------- MOBILE SERVER ----------------
    try:
        threading.Thread(
            target=start_server,
            kwargs={"jarvis_core": jarvis, "voice_engine": voice},
            daemon=True,
        ).start()
        status["Mobile Server"] = "Online ✓"
    except Exception as e:
        logger.error(e)

    # ---------------- THINKING STREAM ----------------
    try:
        threading.Thread(
            target=start_streaming_server,
            kwargs={"host": "0.0.0.0", "port": 8770},
            daemon=True,
        ).start()
        status["Thinking Stream"] = "Online âœ“"
    except Exception as e:
        logger.error(f"Thinking stream failed: {e}")

    # ---------------- BACKGROUND AI ----------------
    try:
        background_ai = ContinuousBackgroundAI(notify_callback=voice.speak)
        threading.Thread(
            target=lambda: asyncio.run(background_ai.start()),
            daemon=True,
        ).start()
        status["Background AI"] = "Online âœ“"
    except Exception as e:
        logger.error(f"Background AI failed: {e}")

    # ---------------- OSINT ----------------
    try:
        people_intel = PeopleIntel(
            speak_callback=voice.speak,
            memory_callback=memory.remember
        )
        status["OSINT Module"] = "Online ✓"
    except Exception as e:
        logger.error(e)
        people_intel = None

    # ---------------- SMART HOME ----------------
    smart_home = None
    env_file = BASE_DIR / ".env"

    if env_file.exists():
        for line in env_file.read_text().splitlines():
            if line.startswith("HA_URL") and line.split("=")[1].strip():
                try:
                    smart_home = SmartHome(speak_callback=voice.speak)
                    status["Smart Home"] = "Online ✓"
                except:
                    status["Smart Home"] = "Offline"
            else:
                status["Smart Home"] = "Disabled"

    # ---------------- FEATURE BUILDER ----------------
    feature_builder = FeatureBuilder()

    # ---------------- AGENT ----------------
    agent = JarvisAgent(
        jarvis_core=jarvis,
        voice=voice,
        memory=memory,
        smart_home=smart_home,
        people_intel=people_intel,
        camera_system=camera_system,
        feature_builder=feature_builder,
        threat_detector=threat,
        language_engine=language_engine
    )

    # ---------------- DASHBOARD ----------------
    show_dashboard(status)

    # -------------------------------------------------
    # VOICE COMMAND LOOP (SYSTEM COMMANDS)
    # -------------------------------------------------

    def system_commands(text):

        text = text.lower()

        if "status" in text:
            show_dashboard(status)
            return True

        if "shutdown" in text:
            shutdown()
            return True

        if "restart" in text:
            console.print("[yellow]Restarting...[/yellow]")
            main()
            return True

        if "update baseline" in text:
            threat.update_baseline()
            return True

        if "rollback" in text:
            healer.rollback_latest()
            return True

        if "what can you do" in text:
            caps = feature_builder.capabilities["features"]
            voice.speak("Sir, I can perform: " + ", ".join(caps))
            return True

        return False

    # -------------------------------------------------
    # SHUTDOWN
    # -------------------------------------------------

    def shutdown():

        console.print("[red]Shutting down...[/red]")

        try:
            memory.remember("shutdown", "system")
        except:
            pass

        voice.speak("Goodbye, Sir. JARVIS going offline.")

        sys.exit(0)

    # -------------------------------------------------
    # MAIN LOOP
    # -------------------------------------------------

    try:

        voice.speak("Jarvis online, Sir")

        while True:

            text = voice.listen()

            if not text:
                continue

            print(f"\n\033[92m🎤 You: {text}\033[0m")
            
            if system_commands(text):
                continue

            agent.route(text)

    except KeyboardInterrupt:
        shutdown()


# -------------------------------------------------

if __name__ == "__main__":
    main()
