from pathlib import Path
import time
import json
import sqlite3
import requests
import threading
import datetime
import re

from loguru import logger
from googlesearch import search
import wikipedia
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from PyPDF2 import PdfReader, PdfWriter


BASE_DIR = Path("C:/JARVIS/intelligence")
REPORT_DIR = BASE_DIR / "reports"
DB_FILE = BASE_DIR / "search_logs.db"

REPORT_DIR.mkdir(parents=True, exist_ok=True)


class PeopleIntel:

    def __init__(self, speak_callback=None, memory_callback=None, owner_password="jarvis"):

        """
        speak_callback(text)
        memory_callback(result, category)
        """

        self.speak = speak_callback
        self.remember = memory_callback
        self.owner_password = owner_password

        self._init_db()

    # -----------------------------------------------------
    # DATABASE
    # -----------------------------------------------------

    def _init_db(self):

        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()

        cur.execute("""
        CREATE TABLE IF NOT EXISTS searches(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            query TEXT,
            timestamp TEXT
        )
        """)

        conn.commit()
        conn.close()

    def _log_search(self, query):

        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()

        cur.execute(
            "INSERT INTO searches(query,timestamp) VALUES (?,?)",
            (query, datetime.datetime.now().isoformat())
        )

        conn.commit()
        conn.close()

    # -----------------------------------------------------
    # DUCKDUCKGO SEARCH
    # -----------------------------------------------------

    def _duckduckgo_search(self, query):

        try:

            url = "https://api.duckduckgo.com/"

            params = {
                "q": query,
                "format": "json"
            }

            r = requests.get(url, params=params)

            data = r.json()

            results = []

            for topic in data.get("RelatedTopics", []):

                if "Text" in topic:

                    results.append(topic["Text"])

            return results[:5]

        except Exception as e:

            logger.error(e)
            return []

    # -----------------------------------------------------
    # GOOGLE DORK SEARCH
    # -----------------------------------------------------

    def _google_dorks(self, name):

        queries = [
            f'"{name}" site:linkedin.com',
            f'"{name}" site:facebook.com',
            f'"{name}" contact OR email OR phone'
        ]

        links = []

        for q in queries:

            try:

                for url in search(q, num_results=5):

                    links.append(url)

                time.sleep(2)

            except Exception as e:

                logger.error(e)

        return links

    # -----------------------------------------------------
    # WIKIPEDIA
    # -----------------------------------------------------

    def _wiki_search(self, name):

        try:

            page = wikipedia.page(name)

            return {
                "summary": wikipedia.summary(name, sentences=3),
                "url": page.url
            }

        except:

            return None

    # -----------------------------------------------------
    # NEWS SEARCH
    # -----------------------------------------------------

    def _news_search(self, name):

        key = None

        env = Path("C:/JARVIS/.env")

        if env.exists():

            for line in env.read_text().splitlines():

                if "NEWS_API_KEY" in line:
                    key = line.split("=")[1]

        if not key:
            return []

        url = "https://newsapi.org/v2/everything"

        params = {
            "q": name,
            "apiKey": key,
            "pageSize": 5
        }

        try:

            r = requests.get(url, params=params)

            data = r.json()

            articles = []

            for a in data.get("articles", []):

                articles.append({
                    "title": a["title"],
                    "url": a["url"]
                })

            return articles

        except:

            return []

    # -----------------------------------------------------
    # MAIN RESEARCH
    # -----------------------------------------------------

    def research(self, query):

        self._log_search(query)

        result = {
            "full_name": query,
            "possible_aliases": [],
            "social_profiles": [],
            "location_clues": [],
            "professional_info": [],
            "news_mentions": [],
            "confidence_score": 0,
            "sources_used": []
        }

        # DuckDuckGo
        ddg = self._duckduckgo_search(query)

        result["sources_used"].append("DuckDuckGo")

        result["professional_info"].extend(ddg)

        time.sleep(2)

        # Google dorks
        links = self._google_dorks(query)

        result["sources_used"].append("Google")

        result["social_profiles"].extend(links)

        time.sleep(2)

        # Wikipedia
        wiki = self._wiki_search(query)

        if wiki:

            result["sources_used"].append("Wikipedia")

            result["professional_info"].append(wiki["summary"])

            result["social_profiles"].append(wiki["url"])

        time.sleep(2)

        # News
        news = self._news_search(query)

        if news:

            result["sources_used"].append("NewsAPI")

            result["news_mentions"] = news

        result["confidence_score"] = min(
            100,
            40 + len(result["social_profiles"]) * 5
        )

        return result

    # -----------------------------------------------------
    # PDF REPORT
    # -----------------------------------------------------

    def _generate_pdf(self, name, data):

        date = datetime.datetime.now().strftime("%Y%m%d")

        file_path = REPORT_DIR / f"{name.replace(' ','_')}_{date}.pdf"

        styles = getSampleStyleSheet()

        story = []

        story.append(Paragraph(f"<b>OSINT Report: {name}</b>", styles["Title"]))
        story.append(Spacer(1, 20))

        for k, v in data.items():

            story.append(Paragraph(f"<b>{k}</b>", styles["Heading2"]))

            story.append(Paragraph(str(v), styles["BodyText"]))

            story.append(Spacer(1, 12))

        doc = SimpleDocTemplate(str(file_path))

        doc.build(story)

        return file_path

    # -----------------------------------------------------
    # ENCRYPT PDF
    # -----------------------------------------------------

    def _encrypt_pdf(self, pdf_path):

        reader = PdfReader(str(pdf_path))

        writer = PdfWriter()

        for page in reader.pages:
            writer.add_page(page)

        writer.encrypt(self.owner_password)

        enc_path = pdf_path.with_suffix(".secure.pdf")

        with open(enc_path, "wb") as f:
            writer.write(f)

        pdf_path.unlink()

        return enc_path

    # -----------------------------------------------------
    # SUMMARY
    # -----------------------------------------------------

    def _generate_summary(self, result):

        name = result["full_name"]

        sources = len(result["sources_used"])

        conf = result["confidence_score"]

        return f"{name} appears in {sources} public sources. Estimated confidence {conf} percent."

    # -----------------------------------------------------
    # PUBLIC ENTRY
    # -----------------------------------------------------

    def run_intel(self, name):

        data = self.research(name)

        pdf = self._generate_pdf(name, data)

        pdf = self._encrypt_pdf(pdf)

        summary = self._generate_summary(data)

        if self.speak:

            self.speak(
                f"Sir, research complete. Found {len(data['sources_used'])} sources. "
                f"Confidence {data['confidence_score']} percent. "
                f"Full report saved."
            )

        if self.remember:

            self.remember(json.dumps(data), "intelligence")

        return summary, pdf

    # -----------------------------------------------------
    # DELETE REPORT
    # -----------------------------------------------------

    def delete_report(self, name):

        for f in REPORT_DIR.glob(f"{name.replace(' ','_')}*.pdf"):

            f.unlink()

        if self.speak:

            self.speak(f"Sir, report on {name} deleted.")
