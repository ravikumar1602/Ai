from pathlib import Path
import subprocess
import json
import sqlite3
import time
import shutil

from loguru import logger
import ollama

BASE_DIR = Path("C:/JARVIS/coder")
OUTPUT_DIR = BASE_DIR / "output"
DEBUG_DIR = BASE_DIR / "debug"
EXPLAIN_DIR = BASE_DIR / "explanations"

DB_FILE = BASE_DIR / "errors.db"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
DEBUG_DIR.mkdir(parents=True, exist_ok=True)
EXPLAIN_DIR.mkdir(parents=True, exist_ok=True)


class JarvisCoder:

    def __init__(self, speak_callback=None, memory_callback=None):
        self.speak = speak_callback
        self.memory = memory_callback
        self._init_db()

    # ---------------- DATABASE ----------------
    def _init_db(self):
        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cur.execute("""
        CREATE TABLE IF NOT EXISTS errors(
            error TEXT,
            fix TEXT,
            timestamp TEXT
        )
        """)
        conn.commit()
        conn.close()

    # ---------------- CODE GENERATION ----------------
    def generate_code(self, prompt):

        res = ollama.chat(
            model="codellama",
            messages=[{
                "role": "user",
                "content": f"Write complete runnable code:\n{prompt}"
            }]
        )

        code = res["message"]["content"]

        file_path = OUTPUT_DIR / "generated_code.py"
        file_path.write_text(code)

        subprocess.run(["code", str(file_path)])

        if self.speak:
            self.speak("Sir, code ready. Opening in VS Code.")

        if self.memory:
            self.memory(code, "code")

        return code

    # ---------------- DEBUGGER ----------------
    def debug_file(self, file_path):

        file_path = Path(file_path)

        code = file_path.read_text()

        res = ollama.chat(
            model="codellama",
            messages=[{
                "role": "user",
                "content": f"""
Find all bugs and fix:

{code}

Return JSON with fixed_code.
"""
            }]
        )

        try:
            data = json.loads(res["message"]["content"])
            fixed = data.get("fixed_code", code)
        except:
            fixed = code

        file_path.write_text(fixed)

        subprocess.run(["code", str(file_path)])

        if self.speak:
            self.speak("Sir, bugs fixed and file updated.")

    # ---------------- EXPLAINER ----------------
    def explain_code(self, file_path):

        code = Path(file_path).read_text()

        res = ollama.chat(
            model="codellama",
            messages=[{
                "role": "user",
                "content": f"Explain this code simply:\n{code}"
            }]
        )

        explanation = res["message"]["content"]

        out = EXPLAIN_DIR / (Path(file_path).stem + "_explained.txt")
        out.write_text(explanation)

        if self.speak:
            self.speak("Sir, explanation ready.")

        return explanation

    # ---------------- PROJECT CREATOR ----------------
    def create_project(self, prompt):

        res = ollama.chat(
            model="codellama",
            messages=[{
                "role": "user",
                "content": f"Create project plan JSON:\n{prompt}"
            }]
        )

        try:
            plan = json.loads(res["message"]["content"])
        except:
            plan = {}

        project_dir = OUTPUT_DIR / "project"
        project_dir.mkdir(exist_ok=True)

        # simple version: single main file
        main_file = project_dir / "main.py"

        code = self.generate_code(prompt)

        main_file.write_text(code)

        subprocess.run(["code", str(project_dir)])

        if self.speak:
            self.speak("Sir, project created.")

    # ---------------- TERMINAL ----------------
    def run_command(self, cmd):

        safe = ["pip", "python", "git", "dir", "cd"]

        if not any(cmd.startswith(s) for s in safe):
            if self.speak:
                self.speak("Sir, command requires permission.")
            return

        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)

        if self.speak:
            self.speak("Command executed.")

        return result.stdout

    # ---------------- GIT ----------------
    def git_commit(self):

        subprocess.run("git add .", shell=True)
        subprocess.run('git commit -m "auto commit"', shell=True)

        if self.speak:
            self.speak("Sir, changes committed.")

    def git_push(self):

        subprocess.run("git push origin main", shell=True)

        if self.speak:
            self.speak("Sir, pushed to GitHub.")

    # ---------------- ROUTER ----------------
    def handle(self, text):

        text = text.lower()

        if "write" in text or "code" in text:
            return self.generate_code(text)

        if "fix" in text or "debug" in text:
            return self.debug_file(str(DEBUG_DIR / "test.py"))

        if "explain" in text:
            return self.explain_code(str(DEBUG_DIR / "test.py"))

        if "project" in text or "build" in text:
            return self.create_project(text)

        if "run" in text:
            return self.run_command("python main.py")

        if "commit" in text:
            return self.git_commit()

        if "push" in text:
            return self.git_push()
