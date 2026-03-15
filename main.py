from pathlib import Path
import yaml
from rich.console import Console
from rich.panel import Panel
from loguru import logger

from core.jarvis_core import JarvisCore

console = Console()

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config.yaml"


def show_ascii():
    ascii_art = """
        ██╗ █████╗ ██████╗ ██╗   ██╗██╗███████╗
        ██║██╔══██╗██╔══██╗██║   ██║██║██╔════╝
        ██║███████║██████╔╝██║   ██║██║███████╗
   ██   ██║██╔══██║██╔══██╗╚██╗ ██╔╝██║╚════██║
   ╚█████╔╝██║  ██║██║  ██║ ╚████╔╝ ██║███████║
    ╚════╝ ╚═╝  ╚═╝╚═╝  ╚═╝  ╚═══╝  ╚═╝╚══════╝
    """

    console.print(Panel(ascii_art, title="JARVIS AI SYSTEM", subtitle="Booting..."))


def load_config():
    if not CONFIG_PATH.exists():
        raise FileNotFoundError("config.yaml not found")

    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def init_logging(config):
    log_path = BASE_DIR / config["logs"]["main_log"]
    log_path.parent.mkdir(parents=True, exist_ok=True)

    logger.add(
        log_path,
        rotation="5 MB",
        retention="10 days",
        level="INFO",
    )


# ---------------------------
# Placeholder Modules
# ---------------------------

def speech_module():
    pass


def vision_module():
    pass


def automation_module():
    pass


def memory_module():
    pass


# ---------------------------

def main():
    show_ascii()

    config = load_config()

    init_logging(config)

    console.print("[bold green]JARVIS Online, Sir[/bold green]")

    jarvis = JarvisCore(config)

    jarvis.start()


if __name__ == "__main__":
    main()
