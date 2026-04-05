"""
JARVIS RAG (Retrieval Augmented Generation) System
Complete document ingestion, storage, and intelligent retrieval system
"""

import os
import sys
import json
import sqlite3
import hashlib
import asyncio
import re
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
import threading
import time

# Logging
from loguru import logger

# Document processing
try:
    import pypdf2
except ImportError:
    pypdf2 = None
    logger.warning("PyPDF2 not available")
    
try:
    import pdfplumber
except ImportError:
    pdfplumber = None
    logger.warning("pdfplumber not available")
    
try:
    import pytesseract
except ImportError:
    pytesseract = None
    logger.warning("pytesseract not available")
    
import pandas as pd

try:
    from docx import Document
except ImportError:
    Document = None
    logger.warning("python-docx not available")
    
from bs4 import BeautifulSoup
import requests

# Storage and embeddings
import chromadb
from chromadb.config import Settings
import numpy as np

# File watching
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

# Logging
from loguru import logger

# JARVIS imports
try:
    from core.jarvis_core import JarvisCore
    from knowledge.world_knowledge import WorldKnowledge
except ImportError:
    logger.warning("JARVIS core modules not available")

class DocumentProcessor:
    """Handle all document type processing"""
    
    def __init__(self):
        self.supported_types = {
            '.pdf': self.process_pdf,
            '.xlsx': self.process_excel,
            '.xls': self.process_excel,
            '.csv': self.process_csv,
            '.docx': self.process_word,
            '.txt': self.process_text,
            '.md': self.process_text,
            '.html': self.process_website,
            '.htm': self.process_website
        }
    
    def process_pdf(self, file_path: Path) -> List[Dict]:
        """Process PDF files with OCR support"""
        chunks = []
        
        if not pdfplumber:
            logger.warning("pdfplumber not available for PDF processing")
            return chunks
        
        try:
            # Try pdfplumber first (better for tables)
            with pdfplumber.open(file_path) as pdf:
                for page_num, page in enumerate(pdf.pages):
                    # Extract text
                    text = page.extract_text() or ""
                    
                    # Extract tables
                    tables = page.extract_tables()
                    table_text = ""
                    if tables:
                        for table in tables:
                            table_text += "\nTable:\n"
                            for row in table:
                                table_text += "|".join([str(cell) if cell else "" for cell in row]) + "\n"
                    
                    combined_text = text + "\n" + table_text
                    
                    if combined_text.strip():
                        # Split into chunks
                        page_chunks = self._chunk_text(combined_text)
                        for i, chunk in enumerate(page_chunks):
                            chunks.append({
                                'text': chunk,
                                'source_file': file_path.name,
                                'file_type': 'pdf',
                                'page_number': page_num + 1,
                                'chunk_index': i,
                                'date_added': datetime.now().isoformat(),
                                'topic_tags': self._extract_tags(chunk)
                            })
            
            # If no text found, try OCR
            if not chunks and pytesseract:
                logger.info(f"No text found in {file_path}, trying OCR")
                chunks = self._ocr_pdf(file_path)
                
        except Exception as e:
            logger.error(f"Error processing PDF {file_path}: {e}")
        
        return chunks
    
    def _ocr_pdf(self, file_path: Path) -> List[Dict]:
        """OCR scanned PDFs"""
        chunks = []
        
        try:
            import fitz  # PyMuPDF
            
            doc = fitz.open(file_path)
            for page_num in range(len(doc)):
                page = doc.load_page(page_num)
                pix = page.get_pixmap()
                img_data = pix.tobytes("png")
                
                # OCR with pytesseract
                text = pytesseract.image_to_string(img_data)
                
                if text.strip():
                    page_chunks = self._chunk_text(text)
                    for i, chunk in enumerate(page_chunks):
                        chunks.append({
                            'text': chunk,
                            'source_file': file_path.name,
                            'file_type': 'pdf',
                            'page_number': page_num + 1,
                            'chunk_index': i,
                            'date_added': datetime.now().isoformat(),
                            'topic_tags': self._extract_tags(chunk)
                        })
        except ImportError:
            logger.warning("PyMuPDF not installed, OCR not available")
        except Exception as e:
            logger.error(f"OCR error for {file_path}: {e}")
        
        return chunks
    
    def process_excel(self, file_path: Path) -> List[Dict]:
        """Process Excel/CSV files"""
        chunks = []
        
        try:
            if file_path.suffix.lower() == '.csv':
                df = pd.read_csv(file_path)
                sheets = {'Sheet1': df}
            else:
                excel_file = pd.ExcelFile(file_path)
                sheets = {sheet_name: pd.read_excel(file_path, sheet_name=sheet_name) 
                         for sheet_name in excel_file.sheet_names}
            
            for sheet_name, df in sheets.items():
                # Convert to text representation
                text = f"Sheet: {sheet_name}\n\n"
                text += "Columns: " + ", ".join(df.columns.astype(str)) + "\n\n"
                
                # Add data as readable text
                for _, row in df.iterrows():
                    row_text = " | ".join([str(val) if pd.notna(val) else "" for val in row])
                    text += row_text + "\n"
                
                # Split into chunks
                sheet_chunks = self._chunk_text(text)
                for i, chunk in enumerate(sheet_chunks):
                    chunks.append({
                        'text': chunk,
                        'source_file': file_path.name,
                        'file_type': 'excel',
                        'sheet_name': sheet_name,
                        'chunk_index': i,
                        'date_added': datetime.now().isoformat(),
                        'topic_tags': self._extract_tags(chunk)
                    })
                    
        except Exception as e:
            logger.error(f"Error processing Excel {file_path}: {e}")
        
        return chunks
    
    def process_csv(self, file_path: Path) -> List[Dict]:
        """Process CSV files"""
        return self.process_excel(file_path)
    
    def process_word(self, file_path: Path) -> List[Dict]:
        """Process Word documents"""
        chunks = []
        
        if not Document:
            logger.warning("python-docx not available for Word processing")
            return chunks
        
        try:
            doc = Document(file_path)
            full_text = ""
            
            # Extract paragraphs
            for para in doc.paragraphs:
                if para.text.strip():
                    full_text += para.text + "\n"
            
            # Extract tables
            for table in doc.tables:
                full_text += "\nTable:\n"
                for row in table.rows:
                    row_text = " | ".join([cell.text for cell in row])
                    full_text += row_text + "\n"
            
            # Split into chunks
            doc_chunks = self._chunk_text(full_text)
            for i, chunk in enumerate(doc_chunks):
                chunks.append({
                    'text': chunk,
                    'source_file': file_path.name,
                    'file_type': 'word',
                    'chunk_index': i,
                    'date_added': datetime.now().isoformat(),
                    'topic_tags': self._extract_tags(chunk)
                })
                
        except Exception as e:
            logger.error(f"Error processing Word {file_path}: {e}")
        
        return chunks
    
    def process_text(self, file_path: Path) -> List[Dict]:
        """Process plain text and markdown files"""
        chunks = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Check if it's WhatsApp chat
            if self._is_whatsapp_chat(content):
                return self._process_whatsapp(content, file_path.name)
            
            # Check if it's meeting notes
            if self._is_meeting_notes(content):
                content = self._format_meeting_notes(content)
            
            # Split into chunks
            text_chunks = self._chunk_text(content)
            for i, chunk in enumerate(text_chunks):
                chunks.append({
                    'text': chunk,
                    'source_file': file_path.name,
                    'file_type': 'text',
                    'chunk_index': i,
                    'date_added': datetime.now().isoformat(),
                    'topic_tags': self._extract_tags(chunk)
                })
                
        except Exception as e:
            logger.error(f"Error processing text {file_path}: {e}")
        
        return chunks
    
    def process_website(self, file_path: Path) -> List[Dict]:
        """Process HTML files or fetch from URL"""
        chunks = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            soup = BeautifulSoup(content, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style"]):
                script.decompose()
            
            # Extract main content
            text = soup.get_text()
            lines = (line.strip() for line in text.splitlines())
            chunks_text = ' '.join(line for line in lines if line)
            
            # Split into chunks
            web_chunks = self._chunk_text(chunks_text)
            for i, chunk in enumerate(web_chunks):
                chunks.append({
                    'text': chunk,
                    'source_file': file_path.name,
                    'file_type': 'website',
                    'chunk_index': i,
                    'date_added': datetime.now().isoformat(),
                    'topic_tags': self._extract_tags(chunk)
                })
                
        except Exception as e:
            logger.error(f"Error processing website {file_path}: {e}")
        
        return chunks
    
    def fetch_website(self, url: str) -> List[Dict]:
        """Fetch and process website from URL"""
        chunks = []
        
        try:
            headers = {'User-Agent': 'Mozilla/5.0'}
            response = requests.get(url, headers=headers, timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style"]):
                script.decompose()
            
            # Extract main content
            text = soup.get_text()
            lines = (line.strip() for line in text.splitlines())
            chunks_text = ' '.join(line for line in lines if line)
            
            # Split into chunks
            web_chunks = self._chunk_text(chunks_text)
            for i, chunk in enumerate(web_chunks):
                chunks.append({
                    'text': chunk,
                    'source_file': url,
                    'file_type': 'website',
                    'chunk_index': i,
                    'date_added': datetime.now().isoformat(),
                    'topic_tags': self._extract_tags(chunk),
                    'url': url
                })
                
        except Exception as e:
            logger.error(f"Error fetching website {url}: {e}")
        
        return chunks
    
    def _is_whatsapp_chat(self, content: str) -> bool:
        """Check if content is WhatsApp chat export"""
        pattern = r'\d{1,2}/\d{1,2}/\d{2,4},\s\d{1,2}:\d{2}\s-\s[^:]+:'
        return bool(re.search(pattern, content))
    
    def _process_whatsapp(self, content: str, filename: str) -> List[Dict]:
        """Process WhatsApp chat export"""
        chunks = []
        
        # Parse WhatsApp messages
        pattern = r'(\d{1,2}/\d{1,2}/\d{2,4}),\s(\d{1,2}:\d{2})\s-\s([^:]+):\s(.*)'
        messages = re.findall(pattern, content)
        
        if messages:
            chat_text = f"WhatsApp Chat: {filename}\n\n"
            for date, time, sender, message in messages:
                chat_text += f"[{date} {time}] {sender}: {message}\n"
            
            # Split into chunks
            chat_chunks = self._chunk_text(chat_text)
            for i, chunk in enumerate(chat_chunks):
                chunks.append({
                    'text': chunk,
                    'source_file': filename,
                    'file_type': 'whatsapp',
                    'chunk_index': i,
                    'date_added': datetime.now().isoformat(),
                    'topic_tags': self._extract_tags(chunk)
                })
        
        return chunks
    
    def _is_meeting_notes(self, content: str) -> bool:
        """Check if content is meeting notes"""
        keywords = ['attendees:', 'agenda:', 'action items:', 'minutes:', 'date:']
        return any(keyword in content.lower() for keyword in keywords)
    
    def _format_meeting_notes(self, content: str) -> str:
        """Format meeting notes for better processing"""
        # Already in good format, just return as-is
        return content
    
    def _chunk_text(self, text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
        """Split text into chunks with overlap"""
        if len(text) <= chunk_size:
            return [text]
        
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + chunk_size
            
            # Don't split in middle of sentence
            if end < len(text):
                # Find last sentence break
                last_period = text.rfind('.', start, end)
                last_question = text.rfind('?', start, end)
                last_exclamation = text.rfind('!', start, end)
                last_break = max(last_period, last_question, last_exclamation)
                
                if last_break > start:
                    end = last_break + 1
            
            chunks.append(text[start:end].strip())
            
            # Move start with overlap
            start = max(start + 1, end - overlap)
        
        return [chunk for chunk in chunks if chunk]
    
    def _extract_tags(self, text: str) -> List[str]:
        """Extract topic tags from text"""
        # Simple keyword extraction
        words = text.lower().split()
        tags = []
        
        # Common business/technical terms
        business_terms = ['revenue', 'sales', 'profit', 'cost', 'budget', 'project', 'deadline', 
                        'meeting', 'report', 'analysis', 'strategy', 'goal', 'target']
        
        for term in business_terms:
            if term in words:
                tags.append(term)
        
        return tags[:5]  # Limit to 5 tags

class RAGSystem:
    """Main RAG System with ChromaDB storage"""
    
    def __init__(self, base_path: Path = Path("C:/JARVIS")):
        self.base_path = base_path
        self.memory_path = base_path / "memory"
        self.memory_path.mkdir(exist_ok=True)
        
        # Initialize components
        self.processor = DocumentProcessor()
        self._init_chroma()
        self._init_registry()
        self._init_file_watcher()
        
        # Embedding model (will use Ollama)
        self.embedding_model = None
        
        logger.info("RAG System initialized")
    
    def _init_chroma(self):
        """Initialize ChromaDB"""
        try:
            self.chroma_client = chromadb.PersistentClient(
                path=str(self.memory_path / "chroma_db")
            )
            
            # Create collections for different file types
            self.collections = {}
            collection_names = [
                'pdf_docs', 'excel_data', 'word_docs', 
                'websites', 'whatsapp', 'notes', 'conversations'
            ]
            
            for name in collection_names:
                try:
                    self.collections[name] = self.chroma_client.get_or_create_collection(name)
                except Exception as e:
                    logger.error(f"Error creating collection {name}: {e}")
                    self.collections[name] = None
            
            logger.info("ChromaDB initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing ChromaDB: {e}")
            self.chroma_client = None
            self.collections = {}
    
    def _init_registry(self):
        """Initialize document registry database"""
        self.registry_path = self.memory_path / "docs_registry.db"
        
        conn = sqlite3.connect(self.registry_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT UNIQUE,
                file_type TEXT,
                path TEXT,
                chunks INTEGER,
                date_ingested TEXT,
                last_updated TEXT,
                total_queries INTEGER DEFAULT 0,
                file_hash TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
        logger.info("Document registry initialized")
    
    def _init_file_watcher(self):
        """Initialize file watcher for auto-ingestion"""
        self.inbox_path = self.base_path / "documents" / "inbox"
        self.processed_path = self.base_path / "documents" / "processed"
        
        # Create directories
        self.inbox_path.mkdir(parents=True, exist_ok=True)
        self.processed_path.mkdir(parents=True, exist_ok=True)
        
        # Setup file watcher
        self.observer = Observer()
        self.event_handler = DocumentIngestionHandler(self)
        self.observer.schedule(self.event_handler, str(self.inbox_path), recursive=False)
        self.observer.start()
        
        logger.info(f"File watcher started for {self.inbox_path}")
    
    def _ensure_embedding_model(self):
        """Ensure embedding model is loaded"""
        if self.embedding_model is None:
            try:
                # Use Ollama for embeddings
                import requests
                
                def get_embedding(text):
                    response = requests.post(
                        'http://localhost:11434/api/embeddings',
                        json={
                            'model': 'nomic-embed-text',
                            'prompt': text
                        }
                    )
                    return response.json()['embedding']
                
                self.embedding_model = get_embedding
                logger.info("Embedding model ready")
                
            except Exception as e:
                logger.error(f"Error loading embedding model: {e}")
                # Fallback to dummy embeddings
                self.embedding_model = lambda x: [0.0] * 768
    
    def ingest_file(self, file_path: str) -> bool:
        """Ingest a single file"""
        try:
            file_path = Path(file_path)
            
            if not file_path.exists():
                logger.error(f"File not found: {file_path}")
                return False
            
            # Check if already ingested
            file_hash = self._get_file_hash(file_path)
            if self._is_already_ingested(file_path.name, file_hash):
                logger.info(f"File already ingested: {file_path.name}")
                return True
            
            # Process file
            logger.info(f"Processing file: {file_path}")
            
            file_ext = file_path.suffix.lower()
            if file_ext not in self.processor.supported_types:
                logger.warning(f"Unsupported file type: {file_ext}")
                return False
            
            chunks = self.processor.supported_types[file_ext](file_path)
            
            if not chunks:
                logger.warning(f"No content extracted from {file_path}")
                return False
            
            # Store in ChromaDB
            self._store_chunks(chunks, file_ext)
            
            # Update registry
            self._update_registry(file_path, file_hash, len(chunks))
            
            logger.info(f"Successfully ingested {file_path.name}: {len(chunks)} chunks")
            return True
            
        except Exception as e:
            logger.error(f"Error ingesting file {file_path}: {e}")
            return False
    
    def ingest_website(self, url: str) -> bool:
        """Ingest website content"""
        try:
            logger.info(f"Fetching website: {url}")
            chunks = self.processor.fetch_website(url)
            
            if not chunks:
                logger.warning(f"No content extracted from {url}")
                return False
            
            # Store in ChromaDB
            self._store_chunks(chunks, 'website')
            
            # Update registry
            self._update_registry_url(url, len(chunks))
            
            logger.info(f"Successfully ingested website: {url}")
            return True
            
        except Exception as e:
            logger.error(f"Error ingesting website {url}: {e}")
            return False
    
    def _store_chunks(self, chunks: List[Dict], file_type: str):
        """Store chunks in ChromaDB"""
        if not self.chroma_client:
            logger.error("ChromaDB not initialized")
            return
        
        self._ensure_embedding_model()
        
        # Determine collection
        collection_map = {
            'pdf': 'pdf_docs',
            'excel': 'excel_data',
            'word': 'word_docs',
            'text': 'notes',
            'website': 'websites',
            'whatsapp': 'whatsapp'
        }
        
        collection_name = collection_map.get(file_type, 'conversations')
        collection = self.collections.get(collection_name)
        
        if not collection:
            logger.error(f"Collection {collection_name} not available")
            return
        
        # Prepare data
        ids = []
        documents = []
        metadatas = []
        
        for i, chunk in enumerate(chunks):
            chunk_id = f"{chunk['source_file']}_{chunk['chunk_index']}"
            ids.append(chunk_id)
            documents.append(chunk['text'])
            
            metadata = {
                'source_file': chunk['source_file'],
                'file_type': chunk['file_type'],
                'chunk_index': chunk['chunk_index'],
                'date_added': chunk['date_added'],
                'topic_tags': ','.join(chunk['topic_tags'])
            }
            
            # Add file-specific metadata
            if 'page_number' in chunk:
                metadata['page_number'] = chunk['page_number']
            if 'sheet_name' in chunk:
                metadata['sheet_name'] = chunk['sheet_name']
            if 'url' in chunk:
                metadata['url'] = chunk['url']
            
            metadatas.append(metadata)
        
        # Generate embeddings
        try:
            embeddings = [self.embedding_model(doc) for doc in documents]
            
            # Add to collection
            collection.add(
                ids=ids,
                documents=documents,
                metadatas=metadatas,
                embeddings=embeddings
            )
            
            logger.info(f"Stored {len(chunks)} chunks in {collection_name}")
            
        except Exception as e:
            logger.error(f"Error storing chunks: {e}")
    
    def search(self, query: str, top_k: int = 5, file_type: str = None) -> List[Dict]:
        """Search for relevant documents"""
        if not self.chroma_client:
            logger.error("ChromaDB not initialized")
            return []
        
        self._ensure_embedding_model()
        
        try:
            # Generate query embedding
            query_embedding = self.embedding_model(query)
            
            # Search collections
            all_results = []
            
            collections_to_search = [file_type] if file_type else self.collections.keys()
            
            for collection_name in collections_to_search:
                collection = self.collections.get(collection_name)
                if not collection:
                    continue
                
                try:
                    results = collection.query(
                        query_embeddings=[query_embedding],
                        n_results=top_k
                    )
                    
                    if results['documents'] and results['documents'][0]:
                        for i, doc in enumerate(results['documents'][0]):
                            all_results.append({
                                'text': doc,
                                'metadata': results['metadatas'][0][i],
                                'distance': results['distances'][0][i],
                                'collection': collection_name
                            })
                            
                except Exception as e:
                    logger.error(f"Error searching collection {collection_name}: {e}")
            
            # Sort by distance and return top_k
            all_results.sort(key=lambda x: x['distance'])
            return all_results[:top_k]
            
        except Exception as e:
            logger.error(f"Error searching: {e}")
            return []
    
    def rag_answer(self, question: str) -> Dict:
        """Generate RAG answer for question"""
        try:
            # Search relevant chunks
            results = self.search(question, top_k=5)
            
            if not results:
                return {
                    'answer': "I couldn't find relevant information in your documents.",
                    'sources': [],
                    'confidence': 0.0
                }
            
            # Build context
            context = "\n\n".join([
                f"From {result['metadata']['source_file']}:\n{result['text']}"
                for result in results
            ])
            
            # Generate answer using local LLM
            try:
                import requests
                
                prompt = f"""Answer this question using ONLY the provided context. If answer not in context, say so clearly.

Context:
{context}

Question: {question}

Also mention which source/file you found this in."""
                
                response = requests.post(
                    'http://localhost:11434/api/generate',
                    json={
                        'model': 'llama3.2',
                        'prompt': prompt,
                        'stream': False
                    }
                )
                
                answer = response.json()['response']
                
                # Extract sources
                sources = list(set([
                    result['metadata']['source_file'] 
                    for result in results
                ]))
                
                # Calculate confidence (inverse of average distance)
                avg_distance = sum(r['distance'] for r in results) / len(results)
                confidence = max(0, 1 - avg_distance)
                
                return {
                    'answer': answer,
                    'sources': sources,
                    'confidence': confidence,
                    'context_used': len(results)
                }
                
            except Exception as e:
                logger.error(f"Error generating answer: {e}")
                return {
                    'answer': f"Found relevant information in your documents, but couldn't generate a proper answer.",
                    'sources': [r['metadata']['source_file'] for r in results],
                    'confidence': 0.5
                }
                
        except Exception as e:
            logger.error(f"Error in RAG answer: {e}")
            return {
                'answer': "Error processing your question.",
                'sources': [],
                'confidence': 0.0
            }
    
    def get_document_list(self) -> List[Dict]:
        """Get list of all ingested documents"""
        try:
            conn = sqlite3.connect(self.registry_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT filename, file_type, chunks, date_ingested, total_queries
                FROM documents
                ORDER BY date_ingested DESC
            ''')
            
            docs = []
            for row in cursor.fetchall():
                docs.append({
                    'filename': row[0],
                    'file_type': row[1],
                    'chunks': row[2],
                    'date_ingested': row[3],
                    'total_queries': row[4]
                })
            
            conn.close()
            return docs
            
        except Exception as e:
            logger.error(f"Error getting document list: {e}")
            return []
    
    def forget_document(self, filename: str) -> bool:
        """Remove document from all collections"""
        try:
            # Remove from ChromaDB collections
            for collection in self.collections.values():
                if collection:
                    try:
                        collection.delete(
                            where={'source_file': filename}
                        )
                    except Exception as e:
                        logger.error(f"Error deleting from collection: {e}")
            
            # Remove from registry
            conn = sqlite3.connect(self.registry_path)
            cursor = conn.cursor()
            cursor.execute('DELETE FROM documents WHERE filename = ?', (filename,))
            conn.commit()
            conn.close()
            
            logger.info(f"Document forgotten: {filename}")
            return True
            
        except Exception as e:
            logger.error(f"Error forgetting document: {e}")
            return False
    
    def _get_file_hash(self, file_path: Path) -> str:
        """Calculate file hash for deduplication"""
        hash_md5 = hashlib.md5()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    
    def _is_already_ingested(self, filename: str, file_hash: str) -> bool:
        """Check if file is already ingested"""
        try:
            conn = sqlite3.connect(self.registry_path)
            cursor = conn.cursor()
            
            cursor.execute(
                'SELECT file_hash FROM documents WHERE filename = ?',
                (filename,)
            )
            result = cursor.fetchone()
            
            conn.close()
            
            return result and result[0] == file_hash
            
        except Exception as e:
            logger.error(f"Error checking ingestion status: {e}")
            return False
    
    def _update_registry(self, file_path: Path, file_hash: str, chunk_count: int):
        """Update document registry"""
        try:
            conn = sqlite3.connect(self.registry_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR REPLACE INTO documents
                (filename, file_type, path, chunks, date_ingested, last_updated, file_hash)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                file_path.name,
                file_path.suffix.lower(),
                str(file_path),
                chunk_count,
                datetime.now().isoformat(),
                datetime.now().isoformat(),
                file_hash
            ))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error updating registry: {e}")
    
    def _update_registry_url(self, url: str, chunk_count: int):
        """Update registry for website"""
        try:
            conn = sqlite3.connect(self.registry_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR REPLACE INTO documents
                (filename, file_type, path, chunks, date_ingested, last_updated, file_hash)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                url,
                'website',
                url,
                chunk_count,
                datetime.now().isoformat(),
                datetime.now().isoformat(),
                hashlib.md5(url.encode()).hexdigest()
            ))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error updating registry: {e}")

class DocumentIngestionHandler(FileSystemEventHandler):
    """Handle file system events for auto-ingestion"""
    
    def __init__(self, rag_system):
        self.rag_system = rag_system
        self.processing_files = set()
    
    def on_created(self, event):
        """Handle file creation"""
        if event.is_directory:
            return
        
        file_path = Path(event.src_path)
        
        # Avoid processing the same file multiple times
        if file_path.name in self.processing_files:
            return
        
        self.processing_files.add(file_path.name)
        
        # Wait a bit for file to be fully written
        time.sleep(2)
        
        try:
            # Ingest the file
            success = self.rag_system.ingest_file(file_path)
            
            if success:
                # Move to processed folder
                processed_path = self.rag_system.processed_path / file_path.name
                file_path.rename(processed_path)
                
                logger.info(f"Auto-ingested: {file_path.name}")
                
                # Notify JARVIS core if available
                try:
                    from core.jarvis_core import JarvisCore
                    jarvis = JarvisCore()
                    jarvis.speak(f"Sir, new document detected and learned: {file_path.name}")
                except:
                    pass
            
        except Exception as e:
            logger.error(f"Error in auto-ingestion: {e}")
        finally:
            self.processing_files.discard(file_path.name)

# Global RAG instance
rag_system = None

def get_rag_system():
    """Get global RAG system instance"""
    global rag_system
    if rag_system is None:
        rag_system = RAGSystem()
    return rag_system

if __name__ == "__main__":
    # Test the RAG system
    rag = get_rag_system()
    
    # Test document ingestion
    test_file = "C:/JARVIS/documents/test.txt"
    if Path(test_file).exists():
        rag.ingest_file(test_file)
        
        # Test search
        results = rag.search("test query")
        print(f"Search results: {len(results)}")
        
        # Test RAG answer
        answer = rag.rag_answer("What is in the test document?")
        print(f"RAG Answer: {answer}")
