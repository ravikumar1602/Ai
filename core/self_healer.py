from pathlib import Path
import traceback
import sqlite3
import json
import time
import shutil
import ast
import importlib
import threading
from datetime import datetime, timedelta

from loguru import logger
import ollama


BASE_DIR = Path("C:/JARVIS")
LOG_DIR = BASE_DIR / "logs"
BACKUP_DIR = LOG_DIR / "backups"
ERROR_DB = LOG_DIR / "errors.db"

LOG_DIR.mkdir(exist_ok=True)
BACKUP_DIR.mkdir(exist_ok=True)


class SelfHealer:

    def __init__(self, jarvis_voice_callback=None, owner_input_callback=None):

        """
        jarvis_voice_callback(text)
        owner_input_callback() -> returns 'yes' or 'no'
        """

        self.speak = jarvis_voice_callback
        self.get_owner_response = owner_input_callback

        self._init_db()

        self.learned_fixes = self._count_fixed_errors()

        threading.Thread(target=self._daily_backup_loop, daemon=True).start()

    # --------------------------------------------------------
    # DATABASE
    # --------------------------------------------------------

    def _init_db(self):

        conn = sqlite3.connect(ERROR_DB)

        cur = conn.cursor()

        cur.execute("""
        CREATE TABLE IF NOT EXISTS errors(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            error_type TEXT,
            traceback TEXT,
            file TEXT,
            line INTEGER,
            fix TEXT,
            timestamp TEXT,
            fixed INTEGER
        )
        """)

        conn.commit()
        conn.close()

    # --------------------------------------------------------

    def _count_fixed_errors(self):

        conn = sqlite3.connect(ERROR_DB)
        cur = conn.cursor()

        cur.execute("SELECT COUNT(*) FROM errors WHERE fixed=1")

        count = cur.fetchone()[0]

        conn.close()

        return count

    # --------------------------------------------------------
    # GLOBAL ERROR HANDLER
    # --------------------------------------------------------

    def handle_exception(self, e):

        tb = traceback.format_exc()

        tb_lines = tb.splitlines()

        file_path = "unknown"
        line_no = 0

        for line in tb_lines:

            if ".py" in line and "File" in line:

                parts = line.split(",")

                file_path = parts[0].split('"')[1]

                line_no = int(parts[1].split()[1])

        error_type = type(e).__name__

        self._log_error(error_type, tb, file_path, line_no)

        # check learned fixes first
        fix = self._check_known_fix(error_type)

        if fix:

            logger.info("Using stored fix")

            self._apply_fix(file_path, fix)

            return

        analysis = self._analyze_error_with_llm(tb)

        if not analysis:
            return

        root = analysis["root_cause"]
        code = analysis["fixed_code"]
        conf = analysis["confidence"]

        if self.speak:

            self.speak(
                f"Sir, I encountered an error in {Path(file_path).name}. "
                f"{root}. I have a fix ready with {conf} percent confidence. "
                f"Shall I apply it?"
            )

        decision = "no"

        if self.get_owner_response:
            decision = self.get_owner_response()

        if decision.lower() != "yes":

            logger.info("Owner declined fix")

            return

        self._apply_fix(file_path, code)

    # --------------------------------------------------------
    # ERROR LOGGING
    # --------------------------------------------------------

    def _log_error(self, error_type, tb, file_path, line):

        conn = sqlite3.connect(ERROR_DB)

        cur = conn.cursor()

        cur.execute("""
        INSERT INTO errors(error_type, traceback, file, line, timestamp, fixed)
        VALUES(?,?,?,?,?,0)
        """, (
            error_type,
            tb,
            file_path,
            line,
            datetime.now().isoformat()
        ))

        conn.commit()
        conn.close()

    # --------------------------------------------------------
    # STORED FIX LOOKUP
    # --------------------------------------------------------

    def _check_known_fix(self, error_type):

        conn = sqlite3.connect(ERROR_DB)
        cur = conn.cursor()

        cur.execute("""
        SELECT fix FROM errors
        WHERE error_type=? AND fixed=1
        ORDER BY id DESC LIMIT 1
        """, (error_type,))

        row = cur.fetchone()

        conn.close()

        if row:
            return row[0]

        return None

    # --------------------------------------------------------
    # LLM ERROR ANALYSIS
    # --------------------------------------------------------

    def _analyze_error_with_llm(self, traceback_text):

        try:

            prompt = f"""
Python error occurred:

{traceback_text}

Give:
1) root_cause
2) fixed_code
3) confidence

Return JSON only.
"""

            response = ollama.chat(
                model="llama3.2",
                messages=[{"role": "user", "content": prompt}]
            )

            text = response["message"]["content"]

            return json.loads(text)

        except Exception as e:

            logger.error(f"Ollama analysis failed: {e}")

            return None

    # --------------------------------------------------------
    # APPLY FIX
    # --------------------------------------------------------

    def _apply_fix(self, file_path, new_code):

        file_path = Path(file_path)

        if not file_path.exists():
            return

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        backup_file = BACKUP_DIR / f"{file_path.stem}_{timestamp}.py"

        shutil.copy(file_path, backup_file)

        try:

            ast.parse(new_code)

        except SyntaxError:

            if self.speak:
                self.speak("Sir, the generated fix contains syntax errors.")

            return

        try:

            file_path.write_text(new_code)

            module_name = file_path.stem

            importlib.invalidate_caches()

            importlib.reload(importlib.import_module(module_name))

            self._mark_fixed(new_code)

            if self.speak:
                self.speak("Sir, fix applied successfully.")

        except Exception:

            shutil.copy(backup_file, file_path)

            if self.speak:
                self.speak("Sir, fix failed. Restoring backup.")

    # --------------------------------------------------------

    def _mark_fixed(self, code):

        conn = sqlite3.connect(ERROR_DB)
        cur = conn.cursor()

        cur.execute("""
        UPDATE errors
        SET fixed=1, fix=?
        WHERE id=(SELECT MAX(id) FROM errors)
        """, (code,))

        conn.commit()
        conn.close()

        self.learned_fixes += 1

        if self.learned_fixes % 10 == 0 and self.speak:

            self.speak(
                f"Sir, I've learned {self.learned_fixes} fixes."
            )

    # --------------------------------------------------------
    # DAILY BACKUPS
    # --------------------------------------------------------

    def _daily_backup_loop(self):

        while True:

            self._create_backup()

            time.sleep(86400)

    # --------------------------------------------------------

    def _create_backup(self):

        today = datetime.now().strftime("%Y%m%d")

        backup_folder = BACKUP_DIR / f"jarvis_{today}"

        if backup_folder.exists():
            return

        shutil.copytree(BASE_DIR, backup_folder)

        self._cleanup_old_backups()

    # --------------------------------------------------------

    def _cleanup_old_backups(self):

        backups = sorted([
            d for d in BACKUP_DIR.iterdir()
            if d.is_dir() and "jarvis_" in d.name
        ])

        if len(backups) <= 7:
            return

        for old in backups[:-7]:
            shutil.rmtree(old)

    # --------------------------------------------------------
    # ROLLBACK
    # --------------------------------------------------------

    def rollback_latest(self):

        backups = sorted([
            d for d in BACKUP_DIR.iterdir()
            if d.is_dir() and "jarvis_" in d.name
        ])

        if not backups:
            return

        latest = backups[-1]

        for item in latest.iterdir():

            target = BASE_DIR / item.name

            if item.is_dir():
                shutil.copytree(item, target, dirs_exist_ok=True)
            else:
                shutil.copy(item, target)

        if self.speak:
            self.speak("Sir, rollback completed.")
