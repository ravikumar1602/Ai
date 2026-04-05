from pathlib import Path
import time
import json
import threading
import sqlite3
from datetime import datetime
from collections import deque

import ollama
import schedule
from loguru import logger

# Import RAG system
try:
    from memory.rag_system import get_rag_system
except ImportError:
    logger.warning("RAG system not available")
    get_rag_system = None

# Import Coder system
try:
    from coder.jarvis_coder import JarvisCoder
except ImportError:
    logger.warning("Coder system not available")
    JarvisCoder = None


BASE_DIR = Path("C:/JARVIS")
DB_FILE = BASE_DIR / "logs" / "agent.db"


class JarvisAgent:

    def __init__(
        self,
        jarvis_core,
        voice,
        memory,
        smart_home=None,
        people_intel=None,
        camera_system=None,
        feature_builder=None,
        threat_detector=None,
        language_engine=None
    ):

        self.core = jarvis_core
        self.voice = voice
        self.memory = memory

        self.smart_home = smart_home
        self.people_intel = people_intel
        self.camera_system = camera_system
        self.feature_builder = feature_builder
        self.threat_detector = threat_detector
        self.language_engine = language_engine

        # Initialize Coder system
        self.coder = None
        if JarvisCoder:
            try:
                self.coder = JarvisCoder(
                    speak_callback=self.voice.speak,
                    memory_callback=self.memory.remember
                )
                logger.info("Coder system integrated with agent")
            except Exception as e:
                logger.error(f"Error initializing Coder system: {e}")

        self.context = deque(maxlen=5)

        # Initialize RAG system
        self.rag_system = None
        if get_rag_system:
            try:
                self.rag_system = get_rag_system()
                logger.info("RAG system integrated with agent")
            except Exception as e:
                logger.error(f"Error initializing RAG system: {e}")

        self._init_db()

        self._start_scheduler()

    # --------------------------------------------------
    # DATABASE
    # --------------------------------------------------

    def _init_db(self):

        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()

        cur.execute("""
        CREATE TABLE IF NOT EXISTS usage(
            time TEXT,
            feature TEXT
        )
        """)

        conn.commit()
        conn.close()

    def _log_usage(self, feature):

        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()

        cur.execute(
            "INSERT INTO usage VALUES (?,?)",
            (datetime.now().isoformat(), feature)
        )

        conn.commit()
        conn.close()

    # --------------------------------------------------
    # INTENT CLASSIFICATION
    # --------------------------------------------------

    def classify_intent(self, text):

        try:

            prompt = f"""
Classify this command into JSON:
{text}

Return:
{{
"intent":"",
"action":"",
"entities":[],
"permission_level":"",
"confidence":0
}}
"""

            res = ollama.chat(
                model="llama3.2",
                messages=[{"role": "user", "content": prompt}]
            )

            return json.loads(res["message"]["content"])

        except:

            return self._fallback_intent(text)

    # --------------------------------------------------
    # FALLBACK (no AI)
    # --------------------------------------------------

    def _fallback_intent(self, text):

        text = text.lower()

        if "turn on" in text or "turn off" in text:
            return {"intent": "smart_home", "action": text}

        if "camera" in text:
            return {"intent": "surveillance", "action": text}

        if "get info" in text:
            return {"intent": "osint", "action": text}

        return {"intent": "chat", "action": text}

    # --------------------------------------------------
    # CONTEXT HANDLING
    # --------------------------------------------------

    def resolve_context(self, text):

        if "it" in text and self.context:

            last = self.context[-1]

            return text.replace("it", last)

        return text

    # --------------------------------------------------
    # ROUTER
    # --------------------------------------------------

    def route(self, text):

        text = self.resolve_context(text)

        intent_data = self.classify_intent(text)

        intent = intent_data.get("intent", "chat")

        self.context.append(text)

        # ---------------- SMART HOME ----------------
        if intent == "smart_home" and self.smart_home:

            self._log_usage("smart_home")

            self.smart_home.handle_command(text)

            return

        # ---------------- OSINT ----------------
        if intent == "osint" and self.people_intel:

            self._log_usage("osint")

            name = text.replace("get info on", "").strip()

            # First check RAG system for personal documents
            if self.rag_system:
                try:
                    rag_result = self.rag_system.rag_answer(f"information about {name}")
                    if rag_result['confidence'] > 0.6:
                        response = f"From your documents: {rag_result['answer']}"
                        print(f"\n\033[96m🤖 JARVIS: {response}\033[0m")
                        self.voice.speak(response)
                        return
                except Exception as e:
                    logger.error(f"RAG search error: {e}")

            # Fallback to OSINT
            summary, _ = self.people_intel.run_intel(name)

            print(f"\n\033[96m🤖 JARVIS: {summary}\033[0m")
            self.voice.speak(summary)

            return

        # ---------------- SURVEILLANCE ----------------
        if intent == "surveillance" and self.camera_system:

            self._log_usage("surveillance")

            self.camera_system.handle_command(text)

            return

        # ---------------- MEMORY ----------------
        if "remember" in text:

            self.memory.remember(text, "user")

            print(f"\n\033[96m🤖 JARVIS: Noted, Sir\033[0m")
            self.voice.speak("Noted, Sir")

            return

        # ---------------- FEATURE BUILDER ----------------
        if "i need you to" in text and self.feature_builder:

            self._log_usage("feature_builder")

            self.feature_builder.handle_request(text)

            return

        # ---------------- CODER ----------------
        if any(k in text for k in [
            "write", "code", "build", "create",
            "fix", "debug", "error",
            "explain", "review",
            "run", "execute",
            "commit", "push", "branch"
        ]) and self.coder:
            self._log_usage("coder")
            self.coder.handle(text)
            return

        # ---------------- SYSTEM STATUS ----------------
        if "system status" in text:

            status_response = self.system_status()
            print(f"\n\033[96m🤖 JARVIS: {status_response}\033[0m")
            self.voice.speak(status_response)

            return

        # ---------------- DEFAULT CHAT ----------------
        self._log_usage("chat")

        # First check RAG system for document-based answers
        if self.rag_system:
            try:
                rag_result = self.rag_system.rag_answer(text)
                if rag_result['confidence'] > 0.7:
                    response = rag_result['answer']
                    print(f"\n\033[96m🤖 JARVIS: {response}\033[0m")
                    self.voice.speak(response)
                    return
            except Exception as e:
                logger.error(f"RAG chat error: {e}")

        # Fallback to default chat
        response = self.core.ask_model(text)

        print(f"\n\033[96m🤖 JARVIS: {response}\033[0m")
        self.voice.speak(response)

    # --------------------------------------------------
    # STATUS
    # --------------------------------------------------

    def system_status(self):

        return (
            "All systems operational. "
            "Threat detection active. "
            "Surveillance running."
        )

    # --------------------------------------------------
    # PROACTIVE TASKS
    # --------------------------------------------------

    def morning_briefing(self):

        self.voice.speak(
            "Good morning Sir. Here is your briefing. "
            "All systems normal."
        )

    def night_report(self):

        self.voice.speak(
            "Sir, daily report completed. All systems stable."
        )

    def _start_scheduler(self):

        schedule.every().day.at("08:00").do(self.morning_briefing)
        schedule.every().day.at("22:00").do(self.night_report)

        threading.Thread(target=self._scheduler_loop, daemon=True).start()

    def _scheduler_loop(self):

        while True:
            schedule.run_pending()
            time.sleep(1)

    # --------------------------------------------------
    # CONTINUOUS LEARNING
    # --------------------------------------------------

    def analyze_usage(self):

        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()

        cur.execute("SELECT feature, COUNT(*) FROM usage GROUP BY feature")

        data = cur.fetchall()

        conn.close()

        for feature, count in data:

            if count > 10:

                self.voice.speak(
                    f"Sir, you frequently use {feature}. "
                    f"Shall I automate it?"
                )

    # --------------------------------------------------
    # MAIN LOOP
    # --------------------------------------------------

    def run(self):

        self.voice.speak("Jarvis agent online, Sir")

        while True:

            try:

                text = self.voice.listen()

                if not text:
                    continue

                logger.info(f"Command: {text}")

                self.route(text)

            except Exception as e:

                logger.error(e)

                self.voice.speak(
                    "Sir, I encountered an issue, switching mode."
                )
