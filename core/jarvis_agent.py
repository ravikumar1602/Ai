from __future__ import annotations

import asyncio
import json
import sqlite3
import threading
import time
from collections import deque
from datetime import datetime
from pathlib import Path
from typing import Any, Dict

import ollama
import schedule
from loguru import logger

from agents.master_agent import MasterAgent
try:
    from agents.langgraph_orchestrator import LangGraphOrchestrator
except Exception:
    LangGraphOrchestrator = None

try:
    from memory.rag_system import get_rag_system
except Exception:
    get_rag_system = None

try:
    from coder.jarvis_coder import JarvisCoder
except Exception:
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
        language_engine=None,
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

        self.coder = None
        if JarvisCoder:
            try:
                self.coder = JarvisCoder(
                    speak_callback=self.voice.speak,
                    memory_callback=self.memory.remember,
                )
                logger.info("Coder subsystem integrated with agent")
            except Exception as exc:
                logger.warning(f"Coder subsystem unavailable: {exc}")

        self.rag_system = get_rag_system() if get_rag_system else None
        self.master_agent = LangGraphOrchestrator() if LangGraphOrchestrator is not None else MasterAgent()
        self.context = deque(maxlen=8)

        self._init_db()
        self._start_scheduler()

    # --------------------------------------------------
    # DATABASE
    # --------------------------------------------------

    def _init_db(self) -> None:
        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS usage(
                time TEXT,
                feature TEXT
            )
            """
        )
        conn.commit()
        conn.close()

    def _log_usage(self, feature: str) -> None:
        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cur.execute("INSERT INTO usage VALUES (?,?)", (datetime.now().isoformat(), feature))
        conn.commit()
        conn.close()

    # --------------------------------------------------
    # INTENT CLASSIFICATION
    # --------------------------------------------------

    def classify_intent(self, text: str) -> Dict[str, Any]:
        try:
            prompt = f"""
Classify this command into JSON.
Text: {text}

Return:
{{
  "intent": "",
  "action": "",
  "entities": [],
  "permission_level": "",
  "confidence": 0
}}
"""
            res = ollama.chat(model="llama3.2", messages=[{"role": "user", "content": prompt}])
            return json.loads(res["message"]["content"])
        except Exception:
            return self._fallback_intent(text)

    def _fallback_intent(self, text: str) -> Dict[str, Any]:
        lowered = text.lower()
        if "turn on" in lowered or "turn off" in lowered or "home" in lowered:
            return {"intent": "smart_home", "action": text}
        if "camera" in lowered or "surveillance" in lowered:
            return {"intent": "surveillance", "action": text}
        if "get info" in lowered or "info on" in lowered:
            return {"intent": "osint", "action": text}
        if "research" in lowered:
            return {"intent": "research", "action": text}
        if any(word in lowered for word in ["plan", "analyze", "automate", "workflow", "multi-step"]):
            return {"intent": "agentic", "action": text}
        return {"intent": "chat", "action": text}

    def resolve_context(self, text: str) -> str:
        lowered = text.lower()
        if "it" in lowered and self.context:
            return lowered.replace("it", self.context[-1])
        return text

    # --------------------------------------------------
    # ROUTER
    # --------------------------------------------------

    def route(self, text: str) -> None:
        text = self.resolve_context(text)
        self.context.append(text)
        intent_data = self.classify_intent(text)
        intent = intent_data.get("intent", "chat")

        if intent == "smart_home" and self.smart_home:
            self._log_usage("smart_home")
            self.smart_home.handle_command(text)
            return

        if intent == "surveillance" and self.camera_system:
            self._log_usage("surveillance")
            self.camera_system.handle_command(text)
            return

        if intent == "osint" and self.people_intel:
            self._log_usage("osint")
            name = (
                text.lower()
                .replace("get info on", "")
                .replace("information about", "")
                .strip()
            )
            if self.rag_system:
                try:
                    rag_result = self.rag_system.rag_answer(f"information about {name}")
                    if rag_result.get("confidence", 0) > 0.6:
                        response = f"From your memory corpus: {rag_result.get('answer', '')}"
                        print(f"\n\033[96mJARVIS: {response}\033[0m")
                        self.voice.speak(response)
                        return
                except Exception as exc:
                    logger.warning(f"RAG OSINT assist failed: {exc}")
            summary, _ = self.people_intel.run_intel(name)
            print(f"\n\033[96mJARVIS: {summary}\033[0m")
            self.voice.speak(summary)
            return

        if "remember" in text.lower():
            self._log_usage("memory")
            self.memory.remember(text, "user")
            self.voice.speak("Noted, Sir")
            return

        if "i need you to" in text.lower() and self.feature_builder:
            self._log_usage("feature_builder")
            self.feature_builder.handle_request(text)
            return

        if any(word in text.lower() for word in ["write", "code", "debug", "commit", "review"]) and self.coder:
            self._log_usage("coder")
            self.coder.handle(text)
            return

        if intent in {"agentic", "research"}:
            self._handle_agentic(text)
            return

        if "system status" in text.lower():
            status_response = self.system_status()
            print(f"\n\033[96mJARVIS: {status_response}\033[0m")
            self.voice.speak(status_response)
            return

        self._handle_chat(text)

    def _handle_agentic(self, text: str) -> None:
        self._log_usage("multi_agent")
        try:
            if hasattr(self.master_agent, "execute_sync"):
                result = self.master_agent.execute_sync(text, context={"source": "jarvis_agent"})
            else:
                result = self.master_agent.execute(text, context={"source": "jarvis_agent"})
            summary = result.get("summary", "I completed the orchestration run, Sir.")
            print(f"\n\033[96mJARVIS: {summary}\033[0m")
            self.voice.speak(summary)
            self.memory.remember(
                f"Agentic task: {text}\nSummary: {summary}",
                "agentic_task",
            )
        except Exception as exc:
            logger.error(f"Agentic route failed: {exc}")
            self._handle_chat(text)

    def _handle_chat(self, text: str) -> None:
        self._log_usage("chat")
        if self.rag_system:
            try:
                rag_result = self.rag_system.rag_answer(text)
                if rag_result.get("confidence", 0.0) > 0.72:
                    response = rag_result.get("answer", "")
                    print(f"\n\033[96mJARVIS: {response}\033[0m")
                    self.voice.speak(response)
                    return
            except Exception as exc:
                logger.warning(f"RAG chat path error: {exc}")

        response = self.core.ask_model(text)
        print(f"\n\033[96mJARVIS: {response}\033[0m")
        self.voice.speak(response)

    # --------------------------------------------------
    # STATUS
    # --------------------------------------------------

    def system_status(self) -> str:
        return (
            "Core operational. Multi-agent orchestration active. "
            "Hybrid retrieval active. Security telemetry active."
        )

    # --------------------------------------------------
    # PROACTIVE TASKS
    # --------------------------------------------------

    def morning_briefing(self) -> None:
        self.voice.speak("Good morning Sir. Multi-agent systems are online and stable.")

    def night_report(self) -> None:
        self.voice.speak("Sir, end-of-day report ready. All critical systems are stable.")

    def _start_scheduler(self) -> None:
        schedule.every().day.at("08:00").do(self.morning_briefing)
        schedule.every().day.at("22:00").do(self.night_report)
        threading.Thread(target=self._scheduler_loop, daemon=True).start()

    def _scheduler_loop(self) -> None:
        while True:
            schedule.run_pending()
            time.sleep(1)

    # --------------------------------------------------
    # CONTINUOUS LEARNING
    # --------------------------------------------------

    def analyze_usage(self) -> None:
        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cur.execute("SELECT feature, COUNT(*) FROM usage GROUP BY feature")
        rows = cur.fetchall()
        conn.close()

        for feature, count in rows:
            if count > 10:
                self.voice.speak(f"Sir, you frequently use {feature}. Should I automate this pattern?")

    # --------------------------------------------------
    # MAIN LOOP
    # --------------------------------------------------

    def run(self) -> None:
        self.voice.speak("Jarvis agent online, Sir")
        while True:
            try:
                text = self.voice.listen()
                if not text:
                    continue
                logger.info(f"Command: {text}")
                self.route(text)
            except Exception as exc:
                logger.error(exc)
                self.voice.speak("Sir, I encountered an issue and switched to safe fallback mode.")
