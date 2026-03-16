from pathlib import Path
import hashlib
import uuid
import subprocess
import sqlite3
import numpy as np
import soundfile as sf
import tempfile
import time
import getpass

import speech_recognition as sr

# Fix pkg_resources dependency issue
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
import pkg_resources_compat
sys.modules['pkg_resources'] = pkg_resources_compat

from resemblyzer import VoiceEncoder, preprocess_wav
from cryptography.fernet import Fernet

from loguru import logger
from rich.console import Console


console = Console()

BASE_DIR = Path(__file__).resolve().parent

VOICE_FILE = BASE_DIR / "owner_voice.enc"
KEY_FILE = BASE_DIR / "voice.key"
LOCK_FILE = BASE_DIR / "machine.lock"
PERM_DB = BASE_DIR / "permissions.db"
PIN_FILE = BASE_DIR / "owner_pin.enc"

VOICE_THRESHOLD = 0.70
MAX_ATTEMPTS = 3


class OwnerAuth:

    def __init__(self):

        self.encoder = VoiceEncoder()
        self.recognizer = sr.Recognizer()

        self._init_permissions()

    # -------------------------------------------------
    # MACHINE HARDWARE ID
    # -------------------------------------------------

    def _get_cpu_id(self):

        try:
            output = subprocess.check_output("wmic cpu get processorid", shell=True)
            return output.decode().split("\n")[1].strip()
        except:
            return "cpu_unknown"

    def _get_motherboard_serial(self):

        try:
            output = subprocess.check_output("wmic baseboard get serialnumber", shell=True)
            return output.decode().split("\n")[1].strip()
        except:
            return "board_unknown"

    def _get_mac(self):

        return hex(uuid.getnode())

    def machine_hash(self):

        raw = self._get_cpu_id() + self._get_mac() + self._get_motherboard_serial()

        return hashlib.sha256(raw.encode()).hexdigest()

    # -------------------------------------------------
    # HARDWARE LOCK
    # -------------------------------------------------

    def hardware_check(self):

        current = self.machine_hash()

        if not LOCK_FILE.exists():

            LOCK_FILE.write_text(current)

            logger.info("Machine lock created")

            return True

        saved = LOCK_FILE.read_text().strip()

        if saved != current:

            console.print("[red]Unauthorized hardware, Sir[/red]")

            return False

        return True

    # -------------------------------------------------
    # ENCRYPTION
    # -------------------------------------------------

    def _get_cipher(self):

        if not KEY_FILE.exists():

            key = Fernet.generate_key()

            KEY_FILE.write_bytes(key)

        else:

            key = KEY_FILE.read_bytes()

        return Fernet(key)

    # -------------------------------------------------
    # AUDIO RECORDING
    # -------------------------------------------------

    def _record_audio(self):

        with sr.Microphone() as source:

            console.print("[blue]Recording for 4 seconds...[/blue]")

            self.recognizer.adjust_for_ambient_noise(source, duration=1)

            audio = self.recognizer.listen(
                source,
                phrase_time_limit=4
            )

        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as f:

            wav_path = Path(f.name)

        with open(wav_path, "wb") as f:
            f.write(audio.get_wav_data())

        return wav_path

    # -------------------------------------------------
    # PIN SETUP
    # -------------------------------------------------

    def _setup_pin(self):

        if PIN_FILE.exists():
            return

        console.print("[yellow]Create backup 4-digit PIN[/yellow]")

        pin = getpass.getpass("Enter PIN: ")

        cipher = self._get_cipher()

        PIN_FILE.write_bytes(cipher.encrypt(pin.encode()))

    def _verify_pin(self):

        if not PIN_FILE.exists():
            return False

        cipher = self._get_cipher()

        stored = cipher.decrypt(PIN_FILE.read_bytes()).decode()

        pin = getpass.getpass("Enter backup PIN: ")

        if pin == stored:

            console.print("[green]PIN verified[/green]")

            return True

        console.print("[red]Incorrect PIN[/red]")

        return False

    # -------------------------------------------------
    # ENROLLMENT (5 samples)
    # -------------------------------------------------

    def enroll_owner(self):

        console.print("[yellow]Owner enrollment mode[/yellow]")

        embeddings = []

        for i in range(5):

            console.print(f"[cyan]Voice sample {i+1}/5[/cyan]")

            wav_path = self._record_audio()

            wav = preprocess_wav(wav_path)

            embed = self.encoder.embed_utterance(wav)

            embeddings.append(embed)

            wav_path.unlink(missing_ok=True)

            time.sleep(1)

        avg_embedding = np.mean(embeddings, axis=0)

        cipher = self._get_cipher()

        encrypted = cipher.encrypt(avg_embedding.astype(np.float32).tobytes())

        VOICE_FILE.write_bytes(encrypted)

        self._setup_pin()

        console.print("[green]Owner profile saved, Sir[/green]")

    # -------------------------------------------------
    # LOAD PROFILE
    # -------------------------------------------------

    def _load_voice_profile(self):

        cipher = self._get_cipher()

        encrypted = VOICE_FILE.read_bytes()

        decrypted = cipher.decrypt(encrypted)

        try:
            # Try to load as new embedding format (numpy float32 array)
            return np.frombuffer(decrypted, dtype=np.float32)
        except ValueError:
            # Old format detected - string-based hashes, need to re-enroll
            console.print("[yellow]Old voice profile format detected. Re-enrollment required.[/yellow]")
            VOICE_FILE.unlink(missing_ok=True)  # Delete old profile
            if PIN_FILE.exists():
                PIN_FILE.unlink(missing_ok=True)  # Delete old PIN too
            raise ValueError("Voice profile format incompatible. Please re-enroll.")

    # -------------------------------------------------
    # VOICE VERIFICATION
    # -------------------------------------------------

    def verify_owner(self):

        if not VOICE_FILE.exists():

            self.enroll_owner()

        console.print("[blue]Owner voice verification required[/blue]")

        try:
            owner_embed = self._load_voice_profile()
        except ValueError as e:
            # Handle format migration - trigger re-enrollment
            console.print(f"[yellow]{str(e)}[/yellow]")
            self.enroll_owner()
            owner_embed = self._load_voice_profile()

        attempts = 0

        while attempts < MAX_ATTEMPTS:

            attempts += 1

            console.print(f"[cyan]Voice attempt {attempts}/{MAX_ATTEMPTS}[/cyan]")

            wav_path = self._record_audio()

            wav = preprocess_wav(wav_path)

            sample_embed = self.encoder.embed_utterance(wav)

            wav_path.unlink(missing_ok=True)

            similarity = np.dot(owner_embed, sample_embed) / (
                np.linalg.norm(owner_embed) * np.linalg.norm(sample_embed)
            )

            console.print(f"[magenta]Similarity score: {similarity:.3f}[/magenta]")

            logger.info(f"Voice similarity: {similarity}")

            # grant access if ANY attempt passes threshold
            if similarity >= VOICE_THRESHOLD:

                console.print("[green]Owner verified[/green]")

                return True

        # fallback PIN mode
        console.print("[yellow]Voice verification failed. PIN required.[/yellow]")

        return self._verify_pin()

    # -------------------------------------------------
    # PERMISSION SYSTEM
    # -------------------------------------------------

    def _init_permissions(self):

        conn = sqlite3.connect(PERM_DB)

        cur = conn.cursor()

        cur.execute("""
        CREATE TABLE IF NOT EXISTS permissions(
            command TEXT PRIMARY KEY,
            level TEXT
        )
        """)

        default_permissions = {
            "search": "green",
            "weather": "green",
            "time": "green",
            "jokes": "green",

            "write_file": "yellow",
            "install_package": "yellow",
            "open_app": "yellow",

            "surveillance": "red",
            "osint": "red",
            "network_change": "red",
            "delete_file": "red"
        }

        for cmd, lvl in default_permissions.items():

            cur.execute(
                "INSERT OR IGNORE INTO permissions VALUES (?,?)",
                (cmd, lvl)
            )

        conn.commit()
        conn.close()

    # -------------------------------------------------

    def get_permission_level(self, command):

        conn = sqlite3.connect(PERM_DB)

        cur = conn.cursor()

        cur.execute(
            "SELECT level FROM permissions WHERE command=?",
            (command,)
        )

        row = cur.fetchone()

        conn.close()

        if row:
            return row[0]

        return "green"
