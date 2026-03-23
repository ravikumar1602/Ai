from pathlib import Path
import json
import time
import sqlite3
import requests
import re

from loguru import logger
import ollama
import wikipedia
from duckduckgo_search import DDGS


BASE_DIR = Path("C:/JARVIS/knowledge")
CACHE_DB = BASE_DIR / "knowledge_cache.db"

BASE_DIR.mkdir(parents=True, exist_ok=True)


class WorldKnowledge:

    def __init__(self, memory_callback=None):

        self.memory = memory_callback

        self._init_db()

    # --------------------------------------------------
    # DATABASE (CACHE)
    # --------------------------------------------------

    def _init_db(self):

        conn = sqlite3.connect(CACHE_DB)
        cur = conn.cursor()

        cur.execute("""
        CREATE TABLE IF NOT EXISTS cache(
            query TEXT,
            answer TEXT,
            timestamp INTEGER,
            type TEXT
        )
        """)

        conn.commit()
        conn.close()

    # --------------------------------------------------
    # CACHE
    # --------------------------------------------------

    def _get_cache(self, query):

        conn = sqlite3.connect(CACHE_DB)
        cur = conn.cursor()

        cur.execute("SELECT answer,timestamp,type FROM cache WHERE query=?", (query,))
        row = cur.fetchone()
        conn.close()

        if not row:
            return None

        answer, ts, typ = row

        # expire news after 24h
        if typ == "news" and time.time() - ts > 86400:
            return None

        return answer

    def _save_cache(self, query, answer, typ="general"):

        conn = sqlite3.connect(CACHE_DB)
        cur = conn.cursor()

        cur.execute(
            "INSERT INTO cache VALUES (?,?,?,?)",
            (query, answer, int(time.time()), typ)
        )

        conn.commit()
        conn.close()

    # --------------------------------------------------
    # ROUTER (AI decides source)
    # --------------------------------------------------

    def route_query(self, question):

        try:

            # Simple keyword-based routing instead of LLM
            q = question.lower()
            
            # News keywords
            if any(word in q for word in ["news", "latest", "today", "headlines", "खबर", "समाचार"]):
                return {
                    "primary_source": "news",
                    "complexity": "simple"
                }
            
            # Wikipedia keywords  
            if any(word in q for word in ["who is", "what is", "history of", "कौन है", "क्या है"]):
                return {
                    "primary_source": "wikipedia", 
                    "complexity": "medium"
                }
            
            # Web search keywords
            if any(word in q for word in ["weather", "temperature", "मौसम", "तापमान"]):
                return {
                    "primary_source": "web_search",
                    "complexity": "simple"
                }
            
            # Default to local LLM
            return {
                "primary_source": "local_llm",
                "complexity": "simple"
            }

        except Exception as e:

            logger.error(e)

            return {
                "primary_source": "local_llm",
                "complexity": "simple"
            }

    # --------------------------------------------------
    # LAYER 1 - LOCAL LLM
    # --------------------------------------------------

    def local_llm(self, question, mode="normal"):

        if mode == "complex":

            prompt = f"""
Think step by step.
Break problem into parts.
Question: {question}
"""

        else:
            prompt = question

        res = ollama.chat(
            model="llama3.2",
            messages=[{"role": "user", "content": prompt}]
        )

        return res["message"]["content"]

    # --------------------------------------------------
    # LAYER 2 - WEB SEARCH
    # --------------------------------------------------

    def web_search(self, query):

        results = []

        with DDGS() as ddgs:
            for r in ddgs.text(query, max_results=5):
                results.append(r["body"])

        return "\n".join(results[:3])

    # --------------------------------------------------
    # WIKIPEDIA
    # --------------------------------------------------

    def wiki_search(self, query):

        try:
            return wikipedia.summary(query, sentences=5)
        except:
            return None

    # --------------------------------------------------
    # NEWS
    # --------------------------------------------------

    def news_search(self, query):

        try:

            env = Path("C:/JARVIS/.env")

            key = None

            if env.exists():
                for line in env.read_text().splitlines():
                    if "NEWS_API_KEY" in line and not line.startswith("#"):
                        key = line.split("=")[1].strip()

            if not key or key == "your_news_api_key_here":
                logger.warning("NEWS_API_KEY not configured")
                return None

            url = "https://newsapi.org/v2/everything"

            r = requests.get(url, params={
                "q": query,
                "apiKey": key,
                "pageSize": 5,
                "language": "hi",
                "sortBy": "publishedAt"
            })

            data = r.json()

            if data.get("status") != "ok":
                logger.error(f"News API error: {data.get('message', 'Unknown error')}")
                return None

            headlines = [a["title"] for a in data.get("articles", [])]

            if not headlines:
                return "कोई नई खबर नहीं मिली"

            return "\n".join(headlines)

        except Exception as e:
            logger.error(f"News search error: {e}")
            return None

    # --------------------------------------------------
    # LAYER 3 - DEEP FETCH (SIMPLIFIED)
    # --------------------------------------------------

    def deep_fetch(self, query):

        text = self.web_search(query)

        summary = self.local_llm(
            f"Summarize this in simple words:\n{text}"
        )

        return summary

    # --------------------------------------------------
    # SUBJECT EXPERT PROMPTS
    # --------------------------------------------------

    def subject_prompt(self, question):

        q = question.lower()

        if "history" in q:
            return "You are a history expert. Explain timeline, causes, effects."

        if "geography" in q:
            return "You are a geography expert. Include location, climate."

        if "science" in q:
            return "Explain scientifically with examples."

        if "math" in q:
            return "Solve step by step."

        return ""

    # --------------------------------------------------
    # MAIN ANSWER ENGINE
    # --------------------------------------------------

    def answer(self, question):

        # 1. CACHE CHECK
        cached = self._get_cache(question)
        if cached:
            return cached

        route = self.route_query(question)

        source = route.get("primary_source", "local_llm")
        complexity = route.get("complexity", "simple")

        logger.info(f"Source: {source} | Complexity: {complexity}")

        answer = ""

        # 2. FETCH DATA
        if source == "web_search":
            data = self.web_search(question)

        elif source == "wikipedia":
            data = self.wiki_search(question)

        elif source == "news":
            # Use better query for news
            if "latest" in question.lower() or "today" in question.lower():
                news_query = "today"
            elif "india" in question.lower() or "भारत" in question.lower():
                news_query = "India"
            else:
                news_query = "latest news"
            data = self.news_search(news_query)

        elif source == "deep_fetch":
            data = self.deep_fetch(question)

        else:
            data = None

        # 3. GENERATE ANSWER
        if data:
            # For news, return directly without LLM processing
            if source == "news":
                answer = f"सर, आज की ताजा खबरें:\n\n{data}"
            else:
                prompt = f"""
Based on this data:
{data}

Answer clearly in Hindi or English based on question:
{question}
"""
                answer = self.local_llm(prompt)

        else:
            answer = self.local_llm(
                question,
                mode="complex" if complexity == "complex" else "normal"
            )

        # 4. QUALITY CONTROL
        if len(answer) > 800:
            short = answer[:200]
            answer = f"{short}... (detailed explanation available)"

        # 5. SAVE CACHE + MEMORY
        typ = "news" if source == "news" else "general"
        self._save_cache(question, answer, typ)

        if self.memory:
            self.memory(answer, "world_knowledge")

        return answer

    # --------------------------------------------------
    # DAILY BRIEFING
    # --------------------------------------------------

    def morning_briefing(self):

        news = self.news_search("India news") or "No news available"
        weather = self.web_search("Ahmedabad weather today")

        briefing = f"""
Good morning Sir.
Top news:
{news}

Weather:
{weather}
"""

        if self.memory:
            self.memory(briefing, "daily_briefing")

        return briefing
