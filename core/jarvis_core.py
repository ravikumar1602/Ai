from pathlib import Path
import requests
import ollama
from loguru import logger


class JarvisCore:

    def __init__(self, config: dict):

        self.config = config
        self.owner = config["jarvis"]["owner_name"]
        self.model = config["model"]["name"]
        self.host = config["model"]["host"]

        self.online = True

        self.system_prompt = f"""
You are JARVIS from Iron Man.

Personality:
- Intelligent AI assistant
- Calm, professional, slightly witty
- Always address the user as "{self.owner}"

Capabilities:
- Assist with tasks
- Answer questions
- Control systems
- Provide technical help

Rules:
- Keep responses concise
- Always respectful
"""

    # ---------------------------------

    def check_ollama(self):

        try:
            requests.get(self.host, timeout=2)
            self.online = True
        except Exception:
            self.online = False
            logger.error("Ollama server not reachable")

    # ---------------------------------

    def ask_model(self, message: str):

        try:

            response = ollama.chat(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": message},
                ],
            )

            return response["message"]["content"]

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

        if not self.online:
            logger.warning("Running in offline fallback mode")

        self.conversation_loop()
