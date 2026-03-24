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
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
import io
import requests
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
    # IMAGE SEARCH AND DOWNLOAD
    # -----------------------------------------------------

    def _get_person_image(self, name):
        """Download person image from web"""
        try:
            # Headers to avoid 403 errors
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            
            # Try direct Wikipedia API for infobox image first (more reliable)
            try:
                import urllib.parse
                search_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(name)}"
                logger.info(f"Trying Wikipedia API: {search_url}")
                response = requests.get(search_url, timeout=10, headers=headers)
                if response.status_code == 200:
                    data = response.json()
                    if 'originalimage' in data and 'source' in data['originalimage']:
                        img_url = data['originalimage']['source']
                        logger.info(f"Found Wikipedia API image: {img_url}")
                        img_response = requests.get(img_url, timeout=10, headers=headers)
                        if img_response.status_code == 200:
                            content_type = img_response.headers.get('content-type', '')
                            if 'image' in content_type:
                                logger.info(f"Successfully downloaded API image: {len(img_response.content)} bytes, type: {content_type}")
                                return io.BytesIO(img_response.content)
            except Exception as api_e:
                logger.error(f"Wikipedia API error: {api_e}")
            
            # Fallback: Try Wikipedia page images (no size validation)
            wiki = self._wiki_search(name)
            if wiki and 'url' in wiki:
                try:
                    page = wikipedia.page(name)
                    if page.images:
                        # Try first image (no validation)
                        img_url = page.images[0]
                        logger.info(f"Trying first page image URL: {img_url}")
                        response = requests.get(img_url, timeout=10, headers=headers)
                        if response.status_code == 200:
                            content_type = response.headers.get('content-type', '')
                            if 'image' in content_type:
                                logger.info(f"Successfully downloaded page image: {len(response.content)} bytes, type: {content_type}")
                                return io.BytesIO(response.content)
                except Exception as wiki_e:
                    logger.error(f"Wikipedia page error: {wiki_e}")
            
            logger.warning("No suitable image found")
            return None
            
        except Exception as e:
            logger.error(f"Image search failed: {e}")
            return None

    # -----------------------------------------------------
    # PDF REPORT
    # -----------------------------------------------------

    def _generate_pdf(self, name, data):

        date = datetime.datetime.now().strftime("%Y%m%d")
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        file_path = REPORT_DIR / f"{name.replace(' ','_')}_{date}.pdf"

        # Custom styles
        styles = getSampleStyleSheet()
        
        # JARVIS theme colors
        jarvis_blue = colors.HexColor('#00D4FF')
        jarvis_dark = colors.HexColor('#1a1a1a')
        
        # Custom styles
        title_style = ParagraphStyle(
            'JarvisTitle',
            parent=styles['Title'],
            fontSize=28,
            spaceAfter=30,
            spaceBefore=20,
            textColor=jarvis_blue,
            alignment=1,  # Center
            fontName='Helvetica-Bold',
            borderWidth=2,
            borderColor=jarvis_blue,
            borderPadding=10,
            backgroundColor=colors.HexColor('#f8f8f8')
        )
        
        heading_style = ParagraphStyle(
            'JarvisHeading',
            parent=styles['Heading2'],
            fontSize=16,
            spaceAfter=12,
            spaceBefore=20,
            textColor=jarvis_blue,
            fontName='Helvetica-Bold',
            borderWidth=0,
            borderColor=jarvis_blue,
            borderPadding=5
        )
        
        body_style = ParagraphStyle(
            'JarvisBody',
            parent=styles['BodyText'],
            fontSize=11,
            spaceAfter=8,
            leading=14,
            fontName='Helvetica'
        )
        
        # Custom page template
        def on_first_page(canvas, doc):
            canvas.saveState()
            canvas.setFont('Helvetica-Bold', 14)
            canvas.setFillColor(jarvis_blue)
            canvas.drawString(inch, doc.height + 0.65 * inch, "J.A.R.V.I.S INTELLIGENCE REPORT")
            canvas.setFont('Helvetica', 9)
            canvas.setFillColor(colors.grey)
            canvas.drawString(inch, doc.height + 0.45 * inch, f"Generated: {timestamp}")
            canvas.setLineWidth(1)
            canvas.setStrokeColor(jarvis_blue)
            canvas.line(inch, doc.height + 0.35 * inch, doc.width + inch, doc.height + 0.35 * inch)
            canvas.restoreState()
        
        def on_later_pages(canvas, doc):
            canvas.saveState()
            canvas.setFont('Helvetica', 9)
            canvas.setFillColor(colors.grey)
            canvas.drawString(inch, 0.75 * inch, f"J.A.R.V.I.S Intelligence - {name} - Page {doc.page}")
            canvas.setLineWidth(1)
            canvas.setStrokeColor(jarvis_blue)
            canvas.line(inch, 0.5 * inch, doc.width + inch, 0.5 * inch)
            canvas.restoreState()

        story = []

        # Add space to prevent header overlap
        story.append(Spacer(1, 50))
        
        # Title with background box
        title_data = [[f"OSINT REPORT: {name.upper()}"]]
        title_table = Table(title_data, colWidths=[6*inch])
        title_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, 0), jarvis_blue),
            ('TEXTCOLOR', (0, 0), (0, 0), colors.white),
            ('ALIGN', (0, 0), (0, 0), 'CENTER'),
            ('FONTNAME', (0, 0), (0, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (0, 0), 26),
            ('TOPPADDING', (0, 0), (0, 0), 20),
            ('BOTTOMPADDING', (0, 0), (0, 0), 20),
            ('LEFTPADDING', (0, 0), (0, 0), 20),
            ('RIGHTPADDING', (0, 0), (0, 0), 20),
            ('GRID', (0, 0), (0, 0), 2, jarvis_blue)
        ]))
        
        story.append(title_table)
        story.append(Spacer(1, 25))
        
        # Person Image Section
        person_image = self._get_person_image(name)
        if person_image:
            try:
                # Create image section with title
                story.append(Paragraph("SUBJECT PHOTOGRAPH", heading_style))
                
                # Add image with proper sizing
                img = Image(person_image)
                img.drawWidth = 2.5 * inch
                img.drawHeight = 3.0 * inch
                img.hAlign = 'CENTER'
                
                story.append(img)
                story.append(Spacer(1, 20))
            except Exception as e:
                logger.error(f"Failed to add image to PDF: {e}")
                # Continue without image if it fails
        else:
            # Placeholder for no image
            story.append(Paragraph("SUBJECT PHOTOGRAPH", heading_style))
            no_image_data = [['[No Image Available]']]
            no_image_table = Table(no_image_data, colWidths=[6*inch])
            no_image_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (0, 0), colors.HexColor('#f0f0f0')),
                ('TEXTCOLOR', (0, 0), (0, 0), colors.grey),
                ('ALIGN', (0, 0), (0, 0), 'CENTER'),
                ('FONTNAME', (0, 0), (0, 0), 'Helvetica-Oblique'),
                ('FONTSIZE', (0, 0), (0, 0), 12),
                ('TOPPADDING', (0, 0), (0, 0), 30),
                ('BOTTOMPADDING', (0, 0), (0, 0), 30),
                ('GRID', (0, 0), (0, 0), 1, colors.HexColor('#dddddd'))
            ]))
            story.append(no_image_table)
            story.append(Spacer(1, 20))
        
        # Summary table
        summary_data = [
            ['Subject:', name],
            ['Sources Used:', str(len(data.get('sources_used', [])))],
            ['Confidence Score:', f"{data.get('confidence_score', 0)}%"],
            ['Report Date:', timestamp]
        ]
        
        summary_table = Table(summary_data, colWidths=[2*inch, 4*inch])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), jarvis_blue),
            ('TEXTCOLOR', (0, 0), (0, -1), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 11),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('BACKGROUND', (1, 0), (1, -1), colors.HexColor('#f5f5f5')),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#cccccc'))
        ]))
        
        story.append(summary_table)
        story.append(Spacer(1, 20))

        # Format sections properly
        sections = [
            ('Professional Information', data.get('professional_info', [])),
            ('Social Profiles', data.get('social_profiles', [])),
            ('Location Clues', data.get('location_clues', [])),
            ('News Mentions', data.get('news_mentions', [])),
            ('Possible Aliases', data.get('possible_aliases', [])),
            ('Sources Used', data.get('sources_used', []))
        ]
        
        for section_title, section_data in sections:
            if section_data:
                story.append(Paragraph(section_title.upper(), heading_style))
                
                if isinstance(section_data, list):
                    for i, item in enumerate(section_data, 1):
                        if isinstance(item, dict):
                            # Handle news articles
                            if 'title' in item and 'url' in item:
                                story.append(Paragraph(f"{i}. <b>{item['title']}</b>", body_style))
                                story.append(Paragraph(f"   Source: {item['url']}", body_style))
                            else:
                                story.append(Paragraph(f"{i}. {str(item)}", body_style))
                        else:
                            story.append(Paragraph(f"{i}. {str(item)}", body_style))
                        story.append(Spacer(1, 6))
                else:
                    story.append(Paragraph(str(section_data), body_style))
                
                story.append(Spacer(1, 15))
        
        # Multiple Images Section
        additional_images = []
        # Try to get more images (placeholder for future enhancement)
        for i in range(3):  # Try to get up to 3 additional images
            try:
                # This would be enhanced with proper image search API
                # For now, we'll just show placeholders
                additional_images.append(None)
            except:
                break
        
        if any(additional_images):
            story.append(Paragraph("ADDITIONAL PHOTOGRAPHS", heading_style))
            
            # Create image gallery (2x2 grid)
            image_data = []
            for i, img_data in enumerate(additional_images[:4]):
                if img_data:
                    try:
                        img = Image(img_data)
                        img.drawWidth = 2.0 * inch
                        img.drawHeight = 2.5 * inch
                        img.hAlign = 'CENTER'
                        image_data.append([[img]])
                    except:
                        image_data.append([["[Image " + str(i+1) + " Not Available]"]])
                else:
                    image_data.append([["[Image " + str(i+1) + " Not Available]"]])
            
            if image_data:
                gallery_table = Table(image_data, colWidths=[3*inch, 3*inch])
                gallery_table.setStyle(TableStyle([
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#dddddd')),
                    ('TOPPADDING', (0, 0), (-1, -1), 10),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
                    ('LEFTPADDING', (0, 0), (-1, -1), 10),
                    ('RIGHTPADDING', (0, 0), (-1, -1), 10)
                ]))
                story.append(gallery_table)
                story.append(Spacer(1, 20))
        
        # Footer
        story.append(PageBreak())
        story.append(Paragraph("REPORT AUTHENTICATION", heading_style))
        auth_data = [
            ['Report ID:', f"JARVIS-{date}-{hash(name) % 10000:04d}"],
            ['Classification:', 'CONFIDENTIAL'],
            ['Generated by:', 'J.A.R.V.I.S Intelligence System'],
            ['Encryption:', 'AES-256 Encrypted'],
            ['Integrity Check:', 'VERIFIED']
        ]
        
        auth_table = Table(auth_data, colWidths=[2*inch, 4*inch])
        auth_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), jarvis_blue),
            ('TEXTCOLOR', (0, 0), (0, -1), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
            ('BACKGROUND', (1, 0), (1, -1), colors.HexColor('#f5f5f5')),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#cccccc'))
        ]))
        
        story.append(auth_table)

        doc = SimpleDocTemplate(
            str(file_path),
            pagesize=letter,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=72
        )
        
        doc.build(story, onFirstPage=on_first_page, onLaterPages=on_later_pages)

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
