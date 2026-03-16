from pathlib import Path
import chromadb
from chromadb.utils import embedding_functions
from datetime import datetime
from collections import deque
import re
from loguru import logger


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "chroma_db"


class JarvisMemory:

    def __init__(self):

        DB_PATH.mkdir(parents=True, exist_ok=True)

        self.client = chromadb.PersistentClient(path=str(DB_PATH))

        self.embedding = embedding_functions.DefaultEmbeddingFunction()

        self.collection = self.client.get_or_create_collection(
            name="jarvis_memory",
            embedding_function=self.embedding
        )

        # recent conversation memory
        self.conversation_buffer = deque(maxlen=50)

    # ------------------------------------------------------

    def remember(self, text, category="conversation"):

        try:

            doc_id = f"{datetime.utcnow().timestamp()}"

            self.collection.add(
                documents=[text],
                metadatas=[{"category": category}],
                ids=[doc_id]
            )

        except Exception as e:
            logger.error(f"Memory store error: {e}")

    # ------------------------------------------------------

    def recall(self, query, top_k=3):

        try:

            results = self.collection.query(
                query_texts=[query],
                n_results=top_k
            )

            memories = results.get("documents", [[]])[0]

            return memories

        except Exception as e:

            logger.error(f"Memory recall error: {e}")

            return []

    # ------------------------------------------------------

    def forget(self, topic):

        try:

            results = self.collection.query(
                query_texts=[topic],
                n_results=10
            )

            ids = results.get("ids", [[]])[0]

            if ids:
                self.collection.delete(ids=ids)

        except Exception as e:

            logger.error(f"Memory delete error: {e}")

    # ------------------------------------------------------

    def add_conversation(self, user, jarvis):

        entry = f"User: {user}\nJarvis: {jarvis}"

        self.conversation_buffer.append(entry)

        # auto summarize older history
        if len(self.conversation_buffer) >= 50:
            self._summarize_old_conversations()

    # ------------------------------------------------------

    def _summarize_old_conversations(self):

        try:

            summary = "Conversation summary:\n"

            for msg in list(self.conversation_buffer)[:40]:
                summary += msg + "\n"

            self.remember(summary, "conversation")

            # keep last 10 only
            last_msgs = list(self.conversation_buffer)[-10:]

            self.conversation_buffer.clear()

            for msg in last_msgs:
                self.conversation_buffer.append(msg)

        except Exception as e:

            logger.error(f"Conversation summarize error: {e}")

    # ------------------------------------------------------

    def context_builder(self, query):

        try:

            context = "\n=== Recent Conversation ===\n"

            for msg in list(self.conversation_buffer)[-5:]:
                context += msg + "\n"

            memories = self.recall(query)

            if memories:

                context += "\n=== Relevant Memories ===\n"

                for m in memories:
                    context += f"{m}\n"

            return context

        except Exception as e:

            logger.error(f"Context builder error: {e}")

            return ""

    # ------------------------------------------------------

    def detect_personal_facts(self, text):

        patterns = {
            "name": r"my name is ([a-zA-Z ]+)",
            "live": r"i live in ([a-zA-Z ]+)",
            "work": r"i work at ([a-zA-Z ]+)"
        }

        text = text.lower()

        for key, pattern in patterns.items():

            match = re.search(pattern, text)

            if match:

                value = match.group(1)

                memory = f"Owner {key}: {value}"

                self.remember(memory, "personal")

                logger.info(f"Saved personal fact: {memory}")
