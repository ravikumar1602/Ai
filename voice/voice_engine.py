import threading
import tempfile
import time
from pathlib import Path

import speech_recognition as sr
from gtts import gTTS
import pygame
import requests
import pyttsx3

from rich.console import Console
from loguru import logger

from emotion.emotional_voice import EmotionalVoiceAdapter
from voice.wake_word_detector import WakeWordDetector


console = Console()


class VoiceEngine:

    def __init__(self, jarvis_core):

        self.jarvis = jarvis_core
        self.recognizer = sr.Recognizer()
        self.mic = None
        self.wake_word = "jarvis"
        self.wake_word_detector = WakeWordDetector(["hey jarvis", "jarvis", "hey friday", "friday"])
        self.voice_style = EmotionalVoiceAdapter()

        # speaking control
        self.is_speaking = False

        pygame.mixer.init()
        self.tts_engine = pyttsx3.init()
        self._configure_tts_engine(self.tts_engine)

        self._setup_microphone()

    # -----------------------------------------------------

    def _configure_tts_engine(self, engine):

        try:
            voices = engine.getProperty("voices") or []
        except Exception:
            return

        preferred_keywords = [
            "zira",
            "hazel",
            "samantha",
            "female",
            "woman",
        ]

        for voice in voices:
            voice_text = f"{getattr(voice, 'id', '')} {getattr(voice, 'name', '')}".lower()
            if any(keyword in voice_text for keyword in preferred_keywords):
                try:
                    engine.setProperty("voice", voice.id)
                    return
                except Exception:
                    continue

    # -----------------------------------------------------

    def _setup_microphone(self):

        try:

            self.mic = sr.Microphone()

            console.print("[blue]Adjusting microphone for ambient noise...[/blue]")

            with self.mic as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=2)

        except Exception as e:

            console.print("[red][Error: Microphone not found][/red]")
            logger.error(e)

    # -----------------------------------------------------

    def listen(self):

        if not self.mic:
            return None

        # do not listen while speaking
        if self.is_speaking:
            return None

        try:

            with self.mic as source:

                console.print("[blue][Listening...][/blue]")

                audio = self.recognizer.listen(
                    source,
                    timeout=5,
                    phrase_time_limit=10
                )

            text = self.recognizer.recognize_google(audio)

            return text.lower()

        except sr.WaitTimeoutError:
            return None

        except sr.UnknownValueError:
            return None

        except Exception as e:

            console.print(f"[red][Error: {e}][/red]")
            logger.error(e)

            return None

    # -----------------------------------------------------

    def internet_available(self):

        try:
            requests.get("https://google.com", timeout=2)
            return True
        except:
            return False

    # -----------------------------------------------------

    def speak(self, text):

        try:

            # block microphone
            self.is_speaking = True

            # Adaptive emotional voice defaults to focused/neutral when mood signal is unavailable.
            style = self.voice_style.style_for_mood("focused")
            try:
                self.tts_engine.setProperty("rate", style.rate)
            except Exception:
                pass

            if self.internet_available():

                with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as f:
                    temp_path = Path(f.name)

                tts = gTTS(text=text, lang="en")
                tts.save(temp_path)

                pygame.mixer.music.load(temp_path)
                pygame.mixer.music.play()

                while pygame.mixer.music.get_busy():
                    time.sleep(0.1)

                # Clean up temp file
                try:
                    temp_path.unlink(missing_ok=True)
                except:
                    pass

            else:

                self.tts_engine.say(text)
                self.tts_engine.runAndWait()

        except Exception as e:

            console.print(f"[red][TTS Error: {e}][/red]")
            logger.error(e)

        finally:

            # wait before re-enabling mic
            time.sleep(0.5)

            self.is_speaking = False

    # -----------------------------------------------------

    def process_command(self):

        command = self.listen()

        if not command:
            return

        self.handle_text_command(command, speak_response=True)

    # -----------------------------------------------------

    def handle_text_command(self, command, speak_response=True):

        if not command:
            return "I did not catch that, Sir."

        console.print(f"[green][You said: {command}][/green]")
        normalized_command = command.lower().strip()
        response = None
        should_speak_response = True

        # ---------------- OSINT COMMAND ----------------

        if "get info on" in normalized_command:
            # Import here to avoid circular imports
            from intelligence.people_intel import PeopleIntel
            people_intel = PeopleIntel(
                speak_callback=self.speak,
                memory_callback=self.jarvis.memory.remember
            )
            name = normalized_command.replace("jarvis", "").replace("get info on", "").strip()
            summary, pdf = people_intel.run_intel(name)
            response = summary

        # ---------------- SMART HOME COMMANDS ----------------

        else:
            # Check if smart home is available
            smart_home = getattr(self.jarvis, '_smart_home', None)

            if smart_home and any(k in normalized_command for k in [
                "turn on",
                "turn off",
                "set temperature",
                "home status",
                "lock"
            ]):
                smart_home.handle_command(command)
                response = "Smart home command sent, Sir."
                should_speak_response = False

            # ---------------- SURVEILLANCE COMMANDS ----------------

            elif any(k in normalized_command for k in [
                "show camera",
                "surveillance status",
                "remember this person",
                "who is at the door"
            ]):
                # Import here to avoid circular imports
                from surveillance.camera_system import CameraSystem
                camera_system = CameraSystem(speak_callback=self.speak)
                camera_system.handle_command(normalized_command)
                response = "Surveillance command processed, Sir."
                should_speak_response = False

            else:
                # ---------------- FEATURE BUILDER CHECK ----------------
                
                # Check if JARVIS has this capability
                has_capability, message = check_capability_and_build(normalized_command)
                
                if not has_capability:
                    # Ask for permission to build
                    self.speak(message)
                    
                    # Wait for yes/no response
                    if hasattr(self, 'get_yes_no'):
                        user_response = self.get_yes_no("Do you want me to build this capability?")
                        if user_response:
                            # Build the feature
                            success, build_message = build_feature_from_request(normalized_command)
                            self.speak(build_message)
                            response = build_message
                        else:
                            response = "Feature building cancelled, Sir."
                    else:
                        response = message
                else:
                    response = self.jarvis.ask_model(normalized_command)

        console.print(f"[cyan][JARVIS: {response}][/cyan]")

        if speak_response and should_speak_response and response:
            self.speak(response)

        return response

    # -----------------------------------------------------

    def transcribe_audio_bytes(self, audio_bytes):

        if not audio_bytes:
            return None

        temp_path = None

        try:

            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as f:
                temp_path = Path(f.name)
                f.write(audio_bytes)

            with sr.AudioFile(str(temp_path)) as source:
                audio = self.recognizer.record(source)

            return self.recognizer.recognize_google(audio).lower()

        except sr.UnknownValueError:
            return None

        except Exception as e:

            console.print(f"[red][Audio Transcription Error: {e}][/red]")
            logger.error(e)

            return None

        finally:
            if temp_path:
                temp_path.unlink(missing_ok=True)

    # -----------------------------------------------------

    def render_speech_audio(self, text):

        if not text:
            return None, None

        if self.internet_available():
            temp_path = None

            try:

                with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as f:
                    temp_path = Path(f.name)

                tts = gTTS(text=text, lang="en")
                tts.save(temp_path)

                audio_bytes = temp_path.read_bytes()

                if audio_bytes:
                    return audio_bytes, "mp3"

            except Exception as e:
                logger.error(f"MP3 TTS generation failed: {e}")

            finally:
                if temp_path:
                    temp_path.unlink(missing_ok=True)

        temp_path = None

        try:

            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as f:
                temp_path = Path(f.name)

            engine = pyttsx3.init()
            self._configure_tts_engine(engine)
            engine.save_to_file(text, str(temp_path))
            engine.runAndWait()
            engine.stop()

            audio_bytes = temp_path.read_bytes()

            if audio_bytes:
                return audio_bytes, "wav"

        except Exception as e:
            logger.error(f"WAV TTS generation failed: {e}")

        finally:
            if temp_path:
                temp_path.unlink(missing_ok=True)

        return None, None

    # -----------------------------------------------------

    def wake_word_loop(self):

        console.print("[cyan]Wake word listener running[/cyan]")

        while True:

            # if jarvis speaking, pause listening
            if self.is_speaking:
                time.sleep(0.1)
                continue

            text = self.listen()

            if not text:
                continue

            detected = self.wake_word_detector.detect(text)
            if detected:

                console.print("[bold yellow][JARVIS ACTIVATED][/bold yellow]")

                self.speak("Yes Sir")

                self.process_command()

    # -----------------------------------------------------

    def start(self):

        thread = threading.Thread(
            target=self.wake_word_loop,
            daemon=True
        )

        thread.start()

        console.print("[cyan]Voice engine started[/cyan]")

        # keep main thread alive
        while True:
            time.sleep(1)
