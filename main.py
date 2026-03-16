from pathlib import Path
import yaml
import sys

from rich.console import Console
from rich.panel import Panel
from loguru import logger

from core.jarvis_core import JarvisCore
from voice.voice_engine import VoiceEngine
from security.owner_auth import OwnerAuth


console = Console()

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

    console.print("[bold green]Welcome back, Sir. JARVIS online.[/bold green]")

    # ---------------- JARVIS START ----------------

    config = load_config()

    init_logging(config)

    jarvis = JarvisCore(config)

    voice = VoiceEngine(jarvis)

    try:

        voice.start()

    except KeyboardInterrupt:

        console.print("\n[red]JARVIS going offline, Sir[/red]")


# -------------------------------------------------

if __name__ == "__main__":
    main()
