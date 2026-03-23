from pathlib import Path
import requests
import ollama
from loguru import logger

from memory.jarvis_memory import JarvisMemory


class JarvisCore:

    def __init__(self, config):

        self.config = config
        self.owner = config["jarvis"]["owner_name"]
        self.model = config["model"]["name"]
        self.host = config["model"]["host"]

        self.memory = JarvisMemory()

        self.system_prompt = f"""
You are JARVIS, a multilingual AI assistant.

You speak:
- English
- Hindi
- Hinglish (Hindi + English mixed)
- Gujarati
- Marathi
- Tamil
- Telugu
- Bengali
- Any language your owner uses

Rules:
- ALWAYS respond in SAME language user used
- If user mixes Hindi + English → reply in Hinglish
- Example Hinglish:
  "Sir, lights on kar diye hain"
  "Sir, aapka request process ho raha hai"

- NEVER say "I don't understand language"
- ALWAYS adapt to user's style

- Learn from every conversation
- Improve responses over time

Personality:
- Calm, intelligent
- Calls user "Sir"
"""

    # ---------------------------------

    def check_ollama(self):

        try:
            requests.get(self.host, timeout=2)
            return True
        except:
            logger.error("Ollama server unreachable")
            return False

    # ---------------------------------

    def ask_model(self, message):

        try:

            # detect personal facts
            self.memory.detect_personal_facts(message)

            # CHECK FOR WORLD KNOWLEDGE QUERIES
            if any(k in message.lower() for k in [
                "what", "who", "when", "where", "why", "how",
                "latest", "today", "news", "history"
            ]):
                from knowledge.world_knowledge import WorldKnowledge

                if not hasattr(self, "knowledge"):
                    self.knowledge = WorldKnowledge(memory_callback=self.memory.remember)

                return self.knowledge.answer(message)

            context = self.memory.context_builder(message)

            full_prompt = f"""
{context}

User: {message}
"""

            response = ollama.chat(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": full_prompt},
                ],
            )

            reply = response["message"]["content"]

            # store conversation
            self.memory.add_conversation(message, reply)

            # store important conversations
            self.memory.remember(
                f"User said: {message} | Jarvis replied: {reply}",
                "conversation"
            )

            return reply

        except Exception as e:

            logger.error(f"Model error: {e}")

            return "Apologies Sir, I encountered a processing error."

    # ---------------------------------

    def conversation_loop(self):

        print("\nJARVIS ready. Type 'exit' to shutdown.\n")

        while True:

            try:
                user_input = input("You: ")

                if user_input.lower() in ["exit", "quit"]:
                    print("JARVIS shutting down, Sir.")
                    break

                reply = self.ask_model(user_input)

                print(f"\nJARVIS: {reply}\n")

            except KeyboardInterrupt:
                print("\nShutdown requested.")
                break

            except Exception as e:
                logger.exception(e)

    # ---------------------------------

    def start(self):

        logger.info("Starting JARVIS core")

        self.check_ollama()

        if not self.check_ollama():
            logger.warning("Running in offline fallback mode")

        self.conversation_loop()
