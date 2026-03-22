from pathlib import Path
import sqlite3
import time
from datetime import datetime

from loguru import logger
from langdetect import detect
import whisper
from gtts import gTTS
import pyttsx3
import tempfile
import os


BASE_DIR = Path("C:/JARVIS/core")
DATA_DIR = Path("C:/JARVIS/logs")

TRAIN_DB = DATA_DIR / "training_data.db"
STATS_DB = DATA_DIR / "language_stats.db"
PROMPT_DIR = BASE_DIR / "system_prompts"

PROMPT_DIR.mkdir(parents=True, exist_ok=True)
DATA_DIR.mkdir(parents=True, exist_ok=True)


class LanguageEngine:

    def __init__(self, memory_callback=None):

        self.memory = memory_callback

        self.whisper_model = None
        self._load_whisper()

        self.tts_engine = pyttsx3.init()

        self._init_db()

        self.last_response_id = None

    # --------------------------------------------------
    # WHISPER LOAD
    # --------------------------------------------------

    def _load_whisper(self):

        try:
            self.whisper_model = whisper.load_model("medium")
        except:
            logger.warning("Medium model failed, loading base")
            self.whisper_model = whisper.load_model("base")

    # --------------------------------------------------
    # DATABASE
    # --------------------------------------------------

    def _init_db(self):

        conn = sqlite3.connect(TRAIN_DB)
        cur = conn.cursor()

        cur.execute("""
        CREATE TABLE IF NOT EXISTS training(
            id INTEGER PRIMARY KEY,
            language TEXT,
            input TEXT,
            output TEXT,
            correct INTEGER,
            timestamp TEXT
        )
        """)

        conn.commit()
        conn.close()

        conn = sqlite3.connect(STATS_DB)
        cur = conn.cursor()

        cur.execute("""
        CREATE TABLE IF NOT EXISTS stats(
            language TEXT PRIMARY KEY,
            total INTEGER,
            correct INTEGER
        )
        """)

        conn.commit()
        conn.close()

    # --------------------------------------------------
    # LANGUAGE DETECTION
    # --------------------------------------------------

    def detect_language(self, text):

        try:
            lang = detect(text)
        except:
            lang = "en"

        if self.memory:
            self.memory(f"owner_speaks_{lang}", "personal")

        return lang

    # --------------------------------------------------
    # SPEECH TO TEXT (WHISPER)
    # --------------------------------------------------

    def speech_to_text(self, audio_path):

        result = self.whisper_model.transcribe(audio_path)

        return result["text"], result.get("language", "en")

    # --------------------------------------------------
    # TEXT TO SPEECH
    # --------------------------------------------------

    def speak(self, text, lang="en"):

        try:

            tts = gTTS(text=text, lang=lang)

            with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as f:
                path = f.name

            tts.save(path)

            os.system(f'start "" "{path}"')

        except:

            # fallback offline
            self.tts_engine.say(text)
            self.tts_engine.runAndWait()

    # --------------------------------------------------
    # TRAINING SAVE
    # --------------------------------------------------

    def save_conversation(self, lang, user_input, response):

        conn = sqlite3.connect(TRAIN_DB)
        cur = conn.cursor()

        cur.execute("""
        INSERT INTO training(language,input,output,correct,timestamp)
        VALUES (?,?,?,?,?)
        """, (
            lang,
            user_input,
            response,
            1,
            datetime.now().isoformat()
        ))

        self.last_response_id = cur.lastrowid

        conn.commit()
        conn.close()

        self._update_stats(lang, True)

    # --------------------------------------------------
    # MARK INCORRECT
    # --------------------------------------------------

    def mark_incorrect(self):

        if not self.last_response_id:
            return

        conn = sqlite3.connect(TRAIN_DB)
        cur = conn.cursor()

        cur.execute(
            "UPDATE training SET correct=0 WHERE id=?",
            (self.last_response_id,)
        )

        conn.commit()
        conn.close()

    # --------------------------------------------------
    # STATS
    # --------------------------------------------------

    def _update_stats(self, lang, correct):

        conn = sqlite3.connect(STATS_DB)
        cur = conn.cursor()

        cur.execute("SELECT total,correct FROM stats WHERE language=?", (lang,))
        row = cur.fetchone()

        if row:
            total, corr = row
            total += 1
            corr += 1 if correct else 0

            cur.execute(
                "UPDATE stats SET total=?, correct=? WHERE language=?",
                (total, corr, lang)
            )
        else:
            cur.execute(
                "INSERT INTO stats VALUES (?,?,?)",
                (lang, 1, 1 if correct else 0)
            )

        conn.commit()
        conn.close()

    # --------------------------------------------------
    # REPORT STATS
    # --------------------------------------------------

    def get_stats(self):

        conn = sqlite3.connect(STATS_DB)
        cur = conn.cursor()

        cur.execute("SELECT language,total,correct FROM stats")

        rows = cur.fetchall()
        conn.close()

        report = []

        for lang, total, correct in rows:

            acc = int((correct / total) * 100)

            report.append(f"{lang}: {acc}%")

        return "Sir, language accuracy: " + ", ".join(report)

    # --------------------------------------------------
    # NIGHT TRAINING (2 AM)
    # --------------------------------------------------

    def nightly_improvement(self):

        conn = sqlite3.connect(TRAIN_DB)
        cur = conn.cursor()

        cur.execute("SELECT input,output FROM training WHERE correct=0 LIMIT 20")

        wrong = cur.fetchall()

        conn.close()

        if not wrong:
            return

        import ollama

        prompt = f"""
These responses were wrong:
{wrong}

What pattern am I missing?
Improve system prompt.
"""

        res = ollama.chat(
            model="llama3.2",
            messages=[{"role": "user", "content": prompt}]
        )

        version = int(time.time())

        file = PROMPT_DIR / f"jarvis_prompt_v{version}.txt"

        file.write_text(res["message"]["content"])

        logger.info("System prompt improved")
