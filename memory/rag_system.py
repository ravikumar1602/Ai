"""
JARVIS Hybrid + Graph RAG System

Compatibility goals:
- Preserve existing public API: get_rag_system(), ingest_file(), search(), rag_answer()
- Keep local-first runtime behavior with optional cloud/backing services
- Add advanced retrieval stack:
  QueryExpander -> Dense -> Sparse(BM25) -> Graph -> Reranker -> Compression -> Verification
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import re
import sqlite3
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np
import requests
from bs4 import BeautifulSoup
from loguru import logger

try:
    from docx import Document  # type: ignore
except Exception:
    Document = None

try:
    import pandas as pd
except Exception:
    pd = None

try:
    import pdfplumber  # type: ignore
except Exception:
    pdfplumber = None

try:
    import chromadb  # type: ignore
except Exception:
    chromadb = None

try:
    from qdrant_client import QdrantClient  # type: ignore
    from qdrant_client.http.models import Distance, PointStruct, VectorParams  # type: ignore
except Exception:
    QdrantClient = None
    Distance = None
    PointStruct = None
    VectorParams = None

try:
    from rank_bm25 import BM25Okapi  # type: ignore
except Exception:
    BM25Okapi = None

try:
    from sentence_transformers import CrossEncoder, SentenceTransformer  # type: ignore
except Exception:
    CrossEncoder = None
    SentenceTransformer = None

try:
    from watchdog.events import FileSystemEventHandler
    from watchdog.observers import Observer
except Exception:
    FileSystemEventHandler = object  # type: ignore
    Observer = None  # type: ignore

from graph.entity_extractor import EntityExtractor
from graph.graph_search import GraphSearch
from graph.neo4j_manager import Neo4jConfig, Neo4jManager
from graph.relationship_engine import RelationshipEngine


@dataclass(slots=True)
class RetrievalChunk:
    chunk_id: str
    text: str
    score: float
    source: str
    metadata: Dict[str, Any]
    retrieval_stage: str


@dataclass(slots=True)
class RetrievalTrace:
    request_id: str
    query: str
    started_at: float
    stage_timings_ms: Dict[str, int] = field(default_factory=dict)
    stage_counts: Dict[str, int] = field(default_factory=dict)
    notes: List[str] = field(default_factory=list)


class RetrievalAnalytics:
    def __init__(self) -> None:
        self._history: List[RetrievalTrace] = []
        self._lock = threading.Lock()

    def start(self, request_id: str, query: str) -> RetrievalTrace:
        return RetrievalTrace(request_id=request_id, query=query, started_at=time.perf_counter())

    def end_stage(self, trace: RetrievalTrace, stage: str, started_at: float, count: int) -> None:
        elapsed_ms = int((time.perf_counter() - started_at) * 1000)
        trace.stage_timings_ms[stage] = elapsed_ms
        trace.stage_counts[stage] = count

    def annotate(self, trace: RetrievalTrace, note: str) -> None:
        trace.notes.append(note)

    def finalize(self, trace: RetrievalTrace) -> None:
        with self._lock:
            self._history.append(trace)
            self._history = self._history[-200:]

    def latest(self, limit: int = 20) -> List[Dict[str, Any]]:
        with self._lock:
            items = self._history[-limit:]
        return [
            {
                "request_id": trace.request_id,
                "query": trace.query,
                "stage_timings_ms": trace.stage_timings_ms,
                "stage_counts": trace.stage_counts,
                "notes": trace.notes,
            }
            for trace in items
        ]


class QueryExpander:
    EXPANSION_TERMS = {
        "price": ["cost", "valuation", "quote"],
        "news": ["latest updates", "recent developments", "headlines"],
        "risk": ["threat", "concern", "downside"],
        "plan": ["roadmap", "steps", "strategy"],
    }

    def expand(self, query: str) -> List[str]:
        expanded = [query]
        lowered = query.lower()
        for token, synonyms in self.EXPANSION_TERMS.items():
            if token in lowered:
                expanded.extend([f"{query} {term}" for term in synonyms])

        # Multi-query decomposition by conjunctions
        if " and " in lowered:
            expanded.extend([part.strip() for part in re.split(r"\band\b", query, flags=re.IGNORECASE) if part.strip()])

        # Deduplicate preserving order
        seen = set()
        out = []
        for item in expanded:
            key = item.strip().lower()
            if key and key not in seen:
                out.append(item.strip())
                seen.add(key)
        return out[:6]


class EmbeddingEngine:
    def __init__(self, model_name: str = "BAAI/bge-small-en-v1.5") -> None:
        self.model_name = model_name
        self._model = None

    def _ensure_model(self) -> None:
        if self._model is not None:
            return
        if SentenceTransformer is None:
            logger.warning("sentence-transformers unavailable. Dense retrieval quality degraded.")
            self._model = False
            return
        try:
            self._model = SentenceTransformer(self.model_name)
            logger.info(f"BGE embedding model loaded: {self.model_name}")
        except Exception as exc:
            logger.warning(f"Failed loading BGE embeddings: {exc}")
            self._model = False

    def embed(self, texts: Sequence[str]) -> List[List[float]]:
        self._ensure_model()
        if self._model is False:
            # Deterministic fallback pseudo-embeddings
            return [self._fallback_vector(text) for text in texts]
        if self._model is None:
            return [self._fallback_vector(text) for text in texts]
        vectors = self._model.encode(list(texts), normalize_embeddings=True)
        return [vector.tolist() for vector in vectors]

    @staticmethod
    def _fallback_vector(text: str, dim: int = 384) -> List[float]:
        seed = int(hashlib.md5(text.encode("utf-8")).hexdigest()[:8], 16)
        rng = np.random.default_rng(seed)
        vec = rng.normal(0, 1, dim).astype(float)
        norm = np.linalg.norm(vec)
        if norm > 0:
            vec = vec / norm
        return vec.tolist()


class RerankingEngine:
    def __init__(self, model_name: str = "BAAI/bge-reranker-base") -> None:
        self.model_name = model_name
        self._model = None

    def _ensure_model(self) -> None:
        if self._model is not None:
            return
        if CrossEncoder is None:
            self._model = False
            logger.warning("CrossEncoder unavailable; reranking will use heuristic scoring.")
            return
        try:
            self._model = CrossEncoder(self.model_name)
            logger.info(f"BGE reranker model loaded: {self.model_name}")
        except Exception as exc:
            logger.warning(f"Failed loading reranker model: {exc}")
            self._model = False

    def rerank(self, query: str, chunks: List[RetrievalChunk], top_k: int = 10) -> List[RetrievalChunk]:
        if not chunks:
            return chunks
        self._ensure_model()
        if self._model is False:
            return sorted(chunks, key=lambda item: item.score, reverse=True)[:top_k]
        if self._model is None:
            return sorted(chunks, key=lambda item: item.score, reverse=True)[:top_k]

        pairs = [[query, chunk.text] for chunk in chunks]
        try:
            scores = self._model.predict(pairs)
        except Exception as exc:
            logger.warning(f"Reranker inference failed: {exc}")
            return sorted(chunks, key=lambda item: item.score, reverse=True)[:top_k]

        reranked = []
        for chunk, model_score in zip(chunks, scores):
            reranked.append(
                RetrievalChunk(
                    chunk_id=chunk.chunk_id,
                    text=chunk.text,
                    score=float(model_score),
                    source=chunk.source,
                    metadata=chunk.metadata,
                    retrieval_stage="reranked",
                )
            )
        reranked.sort(key=lambda item: item.score, reverse=True)
        return reranked[:top_k]


class ContextCompressor:
    def compress(self, chunks: Sequence[RetrievalChunk], max_chars: int = 5500) -> List[RetrievalChunk]:
        seen_hashes = set()
        out: List[RetrievalChunk] = []
        total_chars = 0

        for chunk in chunks:
            canonical = re.sub(r"\s+", " ", chunk.text.strip().lower())
            digest = hashlib.md5(canonical.encode("utf-8")).hexdigest()
            if digest in seen_hashes:
                continue
            seen_hashes.add(digest)

            remaining = max_chars - total_chars
            if remaining <= 0:
                break

            text = chunk.text.strip()
            if len(text) > remaining:
                text = text[:remaining].rstrip() + "..."

            out.append(
                RetrievalChunk(
                    chunk_id=chunk.chunk_id,
                    text=text,
                    score=chunk.score,
                    source=chunk.source,
                    metadata=chunk.metadata,
                    retrieval_stage="compressed",
                )
            )
            total_chars += len(text)
        return out


class CitationManager:
    def attach(self, chunks: Sequence[RetrievalChunk]) -> Tuple[str, List[Dict[str, Any]]]:
        context_lines: List[str] = []
        citations: List[Dict[str, Any]] = []
        for idx, chunk in enumerate(chunks, start=1):
            marker = f"[C{idx}]"
            context_lines.append(f"{marker} {chunk.text}")
            citations.append(
                {
                    "marker": marker,
                    "source": chunk.source,
                    "chunk_id": chunk.chunk_id,
                    "score": round(chunk.score, 4),
                    "metadata": chunk.metadata,
                }
            )
        return "\n\n".join(context_lines), citations


class FactVerifier:
    def verify(self, answer: str, context_chunks: Sequence[RetrievalChunk]) -> Dict[str, Any]:
        # Conservative lexical overlap check (works offline and quickly).
        answer_tokens = set(re.findall(r"[a-zA-Z0-9]{4,}", answer.lower()))
        if not answer_tokens:
            return {"confidence": 0.35, "flags": ["low_signal_answer"]}

        context_text = " ".join(chunk.text.lower() for chunk in context_chunks)
        overlap = sum(1 for token in answer_tokens if token in context_text)
        ratio = overlap / max(1, len(answer_tokens))
        confidence = min(0.99, max(0.1, ratio))

        flags = []
        if ratio < 0.25:
            flags.append("possible_hallucination")
        if ratio < 0.15:
            flags.append("insufficient_grounding")
        return {"confidence": confidence, "flags": flags}


class DocumentProcessor:
    def __init__(self) -> None:
        self.supported_extensions = {
            ".txt",
            ".md",
            ".csv",
            ".xlsx",
            ".xls",
            ".docx",
            ".pdf",
            ".html",
            ".htm",
        }

    def process_file(self, file_path: Path) -> List[Dict[str, Any]]:
        ext = file_path.suffix.lower()
        if ext == ".pdf":
            return self._process_pdf(file_path)
        if ext in {".xlsx", ".xls", ".csv"}:
            return self._process_spreadsheet(file_path)
        if ext == ".docx":
            return self._process_docx(file_path)
        if ext in {".html", ".htm"}:
            return self._process_html_file(file_path)
        return self._process_text(file_path)

    def fetch_website(self, url: str) -> List[Dict[str, Any]]:
        response = requests.get(url, timeout=20, headers={"User-Agent": "JARVIS-RAG/2.0"})
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()
        text = re.sub(r"\s+", " ", soup.get_text(" ", strip=True))
        return self._build_chunks(text, source=url, file_type="website")

    def _process_pdf(self, file_path: Path) -> List[Dict[str, Any]]:
        if pdfplumber is None:
            logger.warning("pdfplumber unavailable. Skipping PDF ingestion.")
            return []
        content = []
        with pdfplumber.open(file_path) as pdf:
            for page_index, page in enumerate(pdf.pages, start=1):
                text = page.extract_text() or ""
                if text.strip():
                    content.append((text, page_index))
        out = []
        for text, page_num in content:
            chunks = self._build_chunks(text, source=file_path.name, file_type="pdf")
            for chunk in chunks:
                chunk["page_number"] = page_num
                out.append(chunk)
        return out

    def _process_spreadsheet(self, file_path: Path) -> List[Dict[str, Any]]:
        if pd is None:
            logger.warning("pandas unavailable. Skipping spreadsheet ingestion.")
            return []
        sheet_chunks: List[Dict[str, Any]] = []
        if file_path.suffix.lower() == ".csv":
            frames = {"Sheet1": pd.read_csv(file_path)}
        else:
            excel = pd.ExcelFile(file_path)
            frames = {name: pd.read_excel(file_path, sheet_name=name) for name in excel.sheet_names}
        for sheet_name, df in frames.items():
            text_rows = [
                f"Sheet: {sheet_name}",
                "Columns: " + ", ".join(str(col) for col in df.columns.tolist()),
            ]
            for _, row in df.head(2000).iterrows():
                text_rows.append(" | ".join(str(cell) for cell in row.tolist()))
            text = "\n".join(text_rows)
            chunks = self._build_chunks(text, source=file_path.name, file_type="spreadsheet")
            for chunk in chunks:
                chunk["sheet_name"] = sheet_name
                sheet_chunks.append(chunk)
        return sheet_chunks

    def _process_docx(self, file_path: Path) -> List[Dict[str, Any]]:
        if Document is None:
            logger.warning("python-docx unavailable. Skipping DOCX ingestion.")
            return []
        doc = Document(file_path)
        text = "\n".join(paragraph.text for paragraph in doc.paragraphs if paragraph.text.strip())
        return self._build_chunks(text, source=file_path.name, file_type="docx")

    def _process_html_file(self, file_path: Path) -> List[Dict[str, Any]]:
        html = file_path.read_text(encoding="utf-8", errors="ignore")
        soup = BeautifulSoup(html, "html.parser")
        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()
        text = re.sub(r"\s+", " ", soup.get_text(" ", strip=True))
        return self._build_chunks(text, source=file_path.name, file_type="html")

    def _process_text(self, file_path: Path) -> List[Dict[str, Any]]:
        text = file_path.read_text(encoding="utf-8", errors="ignore")
        return self._build_chunks(text, source=file_path.name, file_type="text")

    def _build_chunks(self, text: str, source: str, file_type: str, chunk_size: int = 850, overlap: int = 120) -> List[Dict[str, Any]]:
        text = re.sub(r"\s+", " ", text).strip()
        if not text:
            return []
        chunks: List[Dict[str, Any]] = []
        cursor = 0
        chunk_index = 0
        while cursor < len(text):
            end = min(len(text), cursor + chunk_size)
            window = text[cursor:end]
            if end < len(text):
                split = max(window.rfind(". "), window.rfind("? "), window.rfind("! "))
                if split > 250:
                    end = cursor + split + 1
                    window = text[cursor:end]
            chunks.append(
                {
                    "text": window.strip(),
                    "source_file": source,
                    "file_type": file_type,
                    "chunk_index": chunk_index,
                    "date_added": datetime.now(timezone.utc).isoformat(),
                }
            )
            chunk_index += 1
            cursor = max(cursor + 1, end - overlap)
        return chunks


class DenseStore:
    def __init__(self, base_path: Path, embedding_engine: EmbeddingEngine, qdrant_url: Optional[str] = None) -> None:
        self.base_path = base_path
        self.embedding_engine = embedding_engine
        self.qdrant_url = qdrant_url or os.getenv("JARVIS_QDRANT_URL", "http://localhost:6333")
        self.collection_name = "jarvis_hybrid_docs"
        self.local_chunks: Dict[str, Dict[str, Any]] = {}
        self.local_vectors: Dict[str, np.ndarray] = {}

        self.qdrant = None
        if QdrantClient is not None:
            try:
                self.qdrant = QdrantClient(url=self.qdrant_url, timeout=3.0)
                self._ensure_collection()
            except Exception as exc:
                logger.warning(f"Qdrant connection failed, falling back to local vectors: {exc}")
                self.qdrant = None

        self.chroma = None
        self.chroma_collection = None
        if chromadb is not None:
            try:
                chroma_path = base_path / "chroma_db"
                self.chroma = chromadb.PersistentClient(path=str(chroma_path))
                self.chroma_collection = self.chroma.get_or_create_collection("jarvis_hybrid_docs")
            except Exception as exc:
                logger.warning(f"Chroma fallback unavailable: {exc}")

    def _ensure_collection(self) -> None:
        if self.qdrant is None or VectorParams is None or Distance is None:
            return
        try:
            self.qdrant.get_collection(self.collection_name)
        except Exception:
            self.qdrant.recreate_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(size=384, distance=Distance.COSINE),
            )

    def add_chunks(self, chunks: List[Dict[str, Any]]) -> None:
        if not chunks:
            return
        texts = [chunk["text"] for chunk in chunks]
        vectors = self.embedding_engine.embed(texts)

        for chunk, vector in zip(chunks, vectors):
            chunk_id = chunk["chunk_id"]
            self.local_chunks[chunk_id] = chunk
            self.local_vectors[chunk_id] = np.array(vector, dtype=np.float32)

        if self.qdrant is not None and PointStruct is not None:
            points = []
            for chunk, vector in zip(chunks, vectors):
                points.append(
                    PointStruct(
                        id=chunk["chunk_id"],
                        vector=vector,
                        payload={
                            "source_file": chunk["source_file"],
                            "file_type": chunk["file_type"],
                            "chunk_index": chunk["chunk_index"],
                            "text": chunk["text"],
                            "date_added": chunk["date_added"],
                        },
                    )
                )
            try:
                self.qdrant.upsert(collection_name=self.collection_name, points=points, wait=False)
            except Exception as exc:
                logger.warning(f"Qdrant upsert failed: {exc}")

        if self.chroma_collection is not None:
            try:
                self.chroma_collection.add(
                    ids=[chunk["chunk_id"] for chunk in chunks],
                    documents=texts,
                    metadatas=[
                        {
                            "source_file": chunk["source_file"],
                            "file_type": chunk["file_type"],
                            "chunk_index": chunk["chunk_index"],
                            "date_added": chunk["date_added"],
                        }
                        for chunk in chunks
                    ],
                    embeddings=vectors,
                )
            except Exception as exc:
                logger.warning(f"Chroma add failed: {exc}")

    def search(self, query: str, top_k: int = 10) -> List[RetrievalChunk]:
        query_vector = self.embedding_engine.embed([query])[0]

        # Primary path: Qdrant
        if self.qdrant is not None:
            try:
                hits = self.qdrant.search(
                    collection_name=self.collection_name,
                    query_vector=query_vector,
                    limit=top_k,
                    with_payload=True,
                )
                return [
                    RetrievalChunk(
                        chunk_id=str(hit.id),
                        text=hit.payload.get("text", ""),
                        score=float(hit.score),
                        source=hit.payload.get("source_file", "unknown"),
                        metadata=dict(hit.payload),
                        retrieval_stage="dense",
                    )
                    for hit in hits
                ]
            except Exception as exc:
                logger.warning(f"Qdrant search failed, fallback local: {exc}")

        # Secondary path: Chroma
        if self.chroma_collection is not None:
            try:
                result = self.chroma_collection.query(
                    query_embeddings=[query_vector],
                    n_results=top_k,
                )
                chunks = []
                docs = result.get("documents", [[]])[0]
                metas = result.get("metadatas", [[]])[0]
                ids = result.get("ids", [[]])[0]
                distances = result.get("distances", [[]])[0]
                for doc, meta, cid, distance in zip(docs, metas, ids, distances):
                    score = 1.0 - float(distance)
                    chunks.append(
                        RetrievalChunk(
                            chunk_id=str(cid),
                            text=doc,
                            score=score,
                            source=meta.get("source_file", "unknown"),
                            metadata=meta,
                            retrieval_stage="dense",
                        )
                    )
                return chunks
            except Exception as exc:
                logger.warning(f"Chroma search failed, fallback local: {exc}")

        # Local vector fallback
        q = np.array(query_vector, dtype=np.float32)
        scored = []
        for chunk_id, vec in self.local_vectors.items():
            denom = float(np.linalg.norm(vec) * np.linalg.norm(q))
            score = 0.0 if denom == 0 else float(np.dot(vec, q) / denom)
            scored.append((chunk_id, score))
        scored.sort(key=lambda item: item[1], reverse=True)

        out = []
        for chunk_id, score in scored[:top_k]:
            chunk = self.local_chunks[chunk_id]
            out.append(
                RetrievalChunk(
                    chunk_id=chunk_id,
                    text=chunk["text"],
                    score=float(score),
                    source=chunk["source_file"],
                    metadata=chunk,
                    retrieval_stage="dense",
                )
            )
        return out


class SparseStore:
    def __init__(self) -> None:
        self.docs: Dict[str, Dict[str, Any]] = {}
        self.tokens: List[List[str]] = []
        self.doc_order: List[str] = []
        self.bm25 = None

    def add_chunks(self, chunks: List[Dict[str, Any]]) -> None:
        changed = False
        for chunk in chunks:
            cid = chunk["chunk_id"]
            if cid in self.docs:
                continue
            self.docs[cid] = chunk
            tokens = self._tokenize(chunk["text"])
            self.tokens.append(tokens)
            self.doc_order.append(cid)
            changed = True

        if changed:
            self._rebuild_index()

    def _rebuild_index(self) -> None:
        if BM25Okapi is None:
            self.bm25 = None
            return
        self.bm25 = BM25Okapi(self.tokens) if self.tokens else None

    def search(self, query: str, top_k: int = 10) -> List[RetrievalChunk]:
        if not self.docs:
            return []
        tokens = self._tokenize(query)
        scored: List[Tuple[str, float]] = []
        if self.bm25 is not None:
            scores = self.bm25.get_scores(tokens)
            scored = list(zip(self.doc_order, [float(value) for value in scores]))
        else:
            # Simple tf-idf-ish fallback
            qset = set(tokens)
            for cid, doc in self.docs.items():
                dset = set(self._tokenize(doc["text"]))
                overlap = len(qset.intersection(dset))
                score = overlap / max(1, len(qset))
                scored.append((cid, score))

        scored.sort(key=lambda item: item[1], reverse=True)
        out = []
        for cid, score in scored[:top_k]:
            doc = self.docs[cid]
            out.append(
                RetrievalChunk(
                    chunk_id=cid,
                    text=doc["text"],
                    score=float(score),
                    source=doc["source_file"],
                    metadata=doc,
                    retrieval_stage="sparse",
                )
            )
        return out

    @staticmethod
    def _tokenize(text: str) -> List[str]:
        return re.findall(r"[a-zA-Z0-9]+", text.lower())


class HybridRetriever:
    def __init__(
        self,
        dense_store: DenseStore,
        sparse_store: SparseStore,
        graph_search: GraphSearch,
        entity_extractor: EntityExtractor,
    ) -> None:
        self.dense = dense_store
        self.sparse = sparse_store
        self.graph_search = graph_search
        self.entity_extractor = entity_extractor

    def retrieve(self, expanded_queries: Sequence[str], top_k: int = 12) -> Dict[str, List[RetrievalChunk]]:
        dense_results: List[RetrievalChunk] = []
        sparse_results: List[RetrievalChunk] = []
        graph_results: List[RetrievalChunk] = []

        for query in expanded_queries:
            dense_results.extend(self.dense.search(query, top_k=top_k))
            sparse_results.extend(self.sparse.search(query, top_k=top_k))

            entities = self.entity_extractor.extract(query)
            graph_neighbors = self.graph_search.semantic_neighbors([entity.entity_id for entity in entities], top_k=top_k)
            for node in graph_neighbors:
                graph_results.append(
                    RetrievalChunk(
                        chunk_id=f"graph:{node.entity_id}",
                        text=f"Graph node {node.entity_id}: {json.dumps(node.attributes)}",
                        score=node.score,
                        source="neo4j",
                        metadata={"entity_id": node.entity_id, **node.attributes},
                        retrieval_stage="graph",
                    )
                )

        return {
            "dense": self._dedup_by_score(dense_results, top_k * 2),
            "sparse": self._dedup_by_score(sparse_results, top_k * 2),
            "graph": self._dedup_by_score(graph_results, top_k),
        }

    @staticmethod
    def _dedup_by_score(items: List[RetrievalChunk], limit: int) -> List[RetrievalChunk]:
        best: Dict[str, RetrievalChunk] = {}
        for item in items:
            existing = best.get(item.chunk_id)
            if existing is None or existing.score < item.score:
                best[item.chunk_id] = item
        out = sorted(best.values(), key=lambda row: row.score, reverse=True)
        return out[:limit]


class RAGSystem:
    def __init__(self, base_path: Path = Path("C:/JARVIS")) -> None:
        self.base_path = base_path
        self.memory_path = base_path / "memory"
        self.memory_path.mkdir(parents=True, exist_ok=True)
        self.registry_db = self.memory_path / "docs_registry.db"
        self.processor = DocumentProcessor()
        self.analytics = RetrievalAnalytics()
        self.query_expander = QueryExpander()
        self.embedding_engine = EmbeddingEngine()
        self.reranker = RerankingEngine()
        self.compressor = ContextCompressor()
        self.citations = CitationManager()
        self.fact_verifier = FactVerifier()

        self.neo4j = Neo4jManager(
            Neo4jConfig(
                uri=os.getenv("JARVIS_NEO4J_URI", "bolt://localhost:7687"),
                user=os.getenv("JARVIS_NEO4J_USER", "neo4j"),
                password=os.getenv("JARVIS_NEO4J_PASSWORD", "jarvis"),
            )
        )
        self.entity_extractor = EntityExtractor()
        self.relationships = RelationshipEngine(self.neo4j)
        self.graph_search = GraphSearch(self.neo4j)

        self.dense_store = DenseStore(self.memory_path, self.embedding_engine)
        self.sparse_store = SparseStore()
        self.hybrid = HybridRetriever(
            dense_store=self.dense_store,
            sparse_store=self.sparse_store,
            graph_search=self.graph_search,
            entity_extractor=self.entity_extractor,
        )

        self.stream_listeners: List[Any] = []
        self._init_registry()
        self._init_file_watcher()
        self._restore_from_registry()

    # ----------------------------- lifecycle -----------------------------

    def close(self) -> None:
        if hasattr(self, "observer") and self.observer is not None:
            self.observer.stop()
            self.observer.join(timeout=2)
        if self.neo4j is not None:
            self.neo4j.close()

    # ----------------------------- ingestion -----------------------------

    def ingest_file(self, file_path: str | Path) -> bool:
        path = Path(file_path)
        if not path.exists():
            logger.error(f"File not found: {path}")
            return False
        if path.suffix.lower() not in self.processor.supported_extensions:
            logger.warning(f"Unsupported file type: {path.suffix}")
            return False

        file_hash = self._hash_file(path)
        if self._is_same_hash(path.name, file_hash):
            logger.info(f"Already ingested unchanged file: {path.name}")
            return True

        try:
            raw_chunks = self.processor.process_file(path)
            if not raw_chunks:
                return False
            enriched = self._prepare_chunks(raw_chunks)
            self._index_chunks(enriched)
            self._upsert_registry(path.name, path.suffix.lower(), str(path), file_hash, len(enriched))
            return True
        except Exception as exc:
            logger.error(f"Ingestion failed for {path}: {exc}")
            return False

    def ingest_website(self, url: str) -> bool:
        try:
            raw_chunks = self.processor.fetch_website(url)
            if not raw_chunks:
                return False
            enriched = self._prepare_chunks(raw_chunks)
            self._index_chunks(enriched)
            pseudo_hash = hashlib.md5(url.encode("utf-8")).hexdigest()
            self._upsert_registry(url, "website", url, pseudo_hash, len(enriched))
            return True
        except Exception as exc:
            logger.error(f"Website ingestion failed {url}: {exc}")
            return False

    def _prepare_chunks(self, chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        out = []
        for chunk in chunks:
            source = chunk["source_file"]
            index = int(chunk["chunk_index"])
            cid = f"{source}:{index}:{hashlib.md5(chunk['text'].encode('utf-8')).hexdigest()[:12]}"
            chunk["chunk_id"] = cid
            out.append(chunk)
        return out

    def _index_chunks(self, chunks: List[Dict[str, Any]]) -> None:
        self.dense_store.add_chunks(chunks)
        self.sparse_store.add_chunks(chunks)

        for chunk in chunks:
            entities = self.entity_extractor.extract(chunk["text"])
            edges = self.relationships.infer_relationships(entities, chunk["text"])
            self.relationships.persist(entities, edges)

    # ----------------------------- retrieval -----------------------------

    def search(self, query: str, top_k: int = 5, file_type: str | None = None) -> List[Dict[str, Any]]:
        # file_type kept for backward compatibility; filtering can be added later.
        request_id = hashlib.md5(f"{query}:{time.time()}".encode("utf-8")).hexdigest()[:12]
        trace = self.analytics.start(request_id=request_id, query=query)

        expanded = self.query_expander.expand(query)
        self.analytics.annotate(trace, f"Expanded queries: {expanded}")

        stage_start = time.perf_counter()
        retrieved = self.hybrid.retrieve(expanded, top_k=max(8, top_k))
        self.analytics.end_stage(
            trace,
            "retrieve",
            stage_start,
            sum(len(items) for items in retrieved.values()),
        )

        merged = self._merge_hybrid_results(retrieved)
        stage_start = time.perf_counter()
        reranked = self.reranker.rerank(query, merged, top_k=max(6, top_k * 2))
        self.analytics.end_stage(trace, "rerank", stage_start, len(reranked))

        stage_start = time.perf_counter()
        compressed = self.compressor.compress(reranked, max_chars=4500)
        self.analytics.end_stage(trace, "compress", stage_start, len(compressed))
        self.analytics.finalize(trace)

        serialized = [
            {
                "text": chunk.text,
                "metadata": chunk.metadata,
                "distance": 1 - chunk.score,
                "collection": chunk.retrieval_stage,
                "source": chunk.source,
                "score": chunk.score,
                "chunk_id": chunk.chunk_id,
            }
            for chunk in compressed[:top_k]
        ]
        return serialized

    async def search_streaming(self, query: str, top_k: int = 5):
        request_id = hashlib.md5(f"{query}:{time.time()}".encode("utf-8")).hexdigest()[:12]
        expanded = self.query_expander.expand(query)
        yield {"type": "query_expansion", "request_id": request_id, "queries": expanded}

        retrieved = self.hybrid.retrieve(expanded, top_k=max(8, top_k))
        for stage, chunks in retrieved.items():
            yield {
                "type": "retrieval_stage",
                "request_id": request_id,
                "stage": stage,
                "count": len(chunks),
                "samples": [chunk.text[:160] for chunk in chunks[:2]],
            }

        merged = self._merge_hybrid_results(retrieved)
        reranked = self.reranker.rerank(query, merged, top_k=max(6, top_k * 2))
        yield {"type": "reranked", "request_id": request_id, "count": len(reranked)}

        compressed = self.compressor.compress(reranked, max_chars=4500)
        yield {"type": "compressed", "request_id": request_id, "count": len(compressed)}
        for item in compressed[:top_k]:
            yield {
                "type": "result",
                "request_id": request_id,
                "chunk_id": item.chunk_id,
                "source": item.source,
                "score": item.score,
                "text": item.text,
            }

    def rag_answer(self, question: str) -> Dict[str, Any]:
        results = self.search(question, top_k=8)
        if not results:
            return {
                "answer": "I could not find grounded information in your memory corpus.",
                "sources": [],
                "confidence": 0.0,
                "citations": [],
            }

        chunks = [
            RetrievalChunk(
                chunk_id=result["chunk_id"],
                text=result["text"],
                score=float(result.get("score", 0.0)),
                source=result.get("source", "unknown"),
                metadata=result.get("metadata", {}),
                retrieval_stage=str(result.get("collection", "hybrid")),
            )
            for result in results
        ]

        context, citations = self.citations.attach(chunks)
        answer = self._generate_grounded_answer(question, context)
        verification = self.fact_verifier.verify(answer, chunks)

        return {
            "answer": answer,
            "sources": list({citation["source"] for citation in citations}),
            "confidence": verification["confidence"],
            "citations": citations,
            "verification_flags": verification["flags"],
            "context_used": len(chunks),
        }

    def _generate_grounded_answer(self, question: str, context: str) -> str:
        prompt = (
            "You are JARVIS retrieval answer engine.\n"
            "Use only the provided context. If context is insufficient, say exactly what is missing.\n\n"
            f"Context:\n{context}\n\n"
            f"Question: {question}\n\n"
            "Answer with concise, factual language and cite evidence markers like [C1], [C2]."
        )
        try:
            response = requests.post(
                "http://localhost:11434/api/generate",
                json={"model": os.getenv("OLLAMA_MODEL", "llama3.2"), "prompt": prompt, "stream": False},
                timeout=40,
            )
            response.raise_for_status()
            body = response.json()
            return body.get("response", "").strip() or "I found context but could not generate an answer."
        except Exception as exc:
            logger.warning(f"LLM generation failed in rag_answer: {exc}")
            top_lines = context.splitlines()[:4]
            return "Based on available context: " + " ".join(top_lines)

    def _merge_hybrid_results(self, retrieved: Dict[str, List[RetrievalChunk]]) -> List[RetrievalChunk]:
        weights = {"dense": 0.5, "sparse": 0.35, "graph": 0.15}
        merged: Dict[str, RetrievalChunk] = {}
        for stage, chunks in retrieved.items():
            weight = weights.get(stage, 0.3)
            for chunk in chunks:
                score = chunk.score * weight
                existing = merged.get(chunk.chunk_id)
                if existing is None or existing.score < score:
                    merged[chunk.chunk_id] = RetrievalChunk(
                        chunk_id=chunk.chunk_id,
                        text=chunk.text,
                        score=score,
                        source=chunk.source,
                        metadata=chunk.metadata,
                        retrieval_stage=f"hybrid_{stage}",
                    )
        return sorted(merged.values(), key=lambda item: item.score, reverse=True)

    # ----------------------------- registry -----------------------------

    def _init_registry(self) -> None:
        conn = sqlite3.connect(self.registry_db)
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS documents(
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
            """
        )
        conn.commit()

        # Lightweight migration for legacy registry schemas.
        cur.execute("PRAGMA table_info(documents)")
        existing_columns = {row[1] for row in cur.fetchall()}
        required_columns = {
            "filename": "TEXT",
            "file_type": "TEXT",
            "path": "TEXT",
            "chunks": "INTEGER",
            "date_ingested": "TEXT",
            "last_updated": "TEXT",
            "total_queries": "INTEGER DEFAULT 0",
            "file_hash": "TEXT",
        }
        for column, dtype in required_columns.items():
            if column not in existing_columns:
                cur.execute(f"ALTER TABLE documents ADD COLUMN {column} {dtype}")

        conn.commit()
        conn.close()

    def _upsert_registry(self, filename: str, file_type: str, path: str, file_hash: str, chunk_count: int) -> None:
        now = datetime.now(timezone.utc).isoformat()
        conn = sqlite3.connect(self.registry_db)
        cur = conn.cursor()
        cur.execute(
            """
            INSERT OR REPLACE INTO documents(
                filename, file_type, path, chunks, date_ingested, last_updated, file_hash
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (filename, file_type, path, chunk_count, now, now, file_hash),
        )
        conn.commit()
        conn.close()

    def _is_same_hash(self, filename: str, file_hash: str) -> bool:
        conn = sqlite3.connect(self.registry_db)
        cur = conn.cursor()
        cur.execute("SELECT file_hash FROM documents WHERE filename = ?", (filename,))
        row = cur.fetchone()
        conn.close()
        return bool(row and row[0] == file_hash)

    def get_document_list(self) -> List[Dict[str, Any]]:
        conn = sqlite3.connect(self.registry_db)
        cur = conn.cursor()
        cur.execute(
            """
            SELECT filename, file_type, chunks, date_ingested, total_queries
            FROM documents
            ORDER BY date_ingested DESC
            """
        )
        rows = cur.fetchall()
        conn.close()
        return [
            {
                "filename": filename,
                "file_type": file_type,
                "chunks": chunks,
                "date_ingested": date_ingested,
                "total_queries": total_queries,
            }
            for filename, file_type, chunks, date_ingested, total_queries in rows
        ]

    def forget_document(self, filename: str) -> bool:
        # Local indices are in-memory; remove matching chunks.
        to_delete = [
            cid
            for cid, chunk in self.dense_store.local_chunks.items()
            if chunk.get("source_file") == filename
        ]
        for cid in to_delete:
            self.dense_store.local_chunks.pop(cid, None)
            self.dense_store.local_vectors.pop(cid, None)
            self.sparse_store.docs.pop(cid, None)
            if cid in self.sparse_store.doc_order:
                idx = self.sparse_store.doc_order.index(cid)
                self.sparse_store.doc_order.pop(idx)
                if idx < len(self.sparse_store.tokens):
                    self.sparse_store.tokens.pop(idx)
        self.sparse_store._rebuild_index()

        conn = sqlite3.connect(self.registry_db)
        cur = conn.cursor()
        cur.execute("DELETE FROM documents WHERE filename = ?", (filename,))
        conn.commit()
        conn.close()
        return True

    def _restore_from_registry(self) -> None:
        conn = sqlite3.connect(self.registry_db)
        cur = conn.cursor()
        cur.execute("SELECT path FROM documents ORDER BY id ASC")
        paths = [row[0] for row in cur.fetchall()]
        conn.close()

        restored = 0
        for raw in paths:
            if not raw:
                continue
            path = Path(raw)
            if path.exists() and path.is_file():
                try:
                    raw_chunks = self.processor.process_file(path)
                    enriched = self._prepare_chunks(raw_chunks)
                    self._index_chunks(enriched)
                    restored += len(enriched)
                except Exception as exc:
                    logger.warning(f"Restore failed for {path}: {exc}")
        logger.info(f"RAG warm restore complete: {restored} chunks")

    @staticmethod
    def _hash_file(path: Path) -> str:
        digest = hashlib.md5()
        with path.open("rb") as fh:
            for chunk in iter(lambda: fh.read(65536), b""):
                digest.update(chunk)
        return digest.hexdigest()

    # ----------------------------- watcher -----------------------------

    def _init_file_watcher(self) -> None:
        self.inbox_path = self.base_path / "documents" / "inbox"
        self.processed_path = self.base_path / "documents" / "processed"
        self.inbox_path.mkdir(parents=True, exist_ok=True)
        self.processed_path.mkdir(parents=True, exist_ok=True)

        if Observer is None:
            self.observer = None
            return

        try:
            self.observer = Observer()
            handler = DocumentIngestionHandler(self)
            self.observer.schedule(handler, str(self.inbox_path), recursive=False)
            self.observer.start()
            logger.info(f"RAG watcher active on {self.inbox_path}")
        except Exception as exc:
            logger.warning(f"Could not start file watcher: {exc}")
            self.observer = None


class DocumentIngestionHandler(FileSystemEventHandler):
    def __init__(self, rag_system: RAGSystem) -> None:
        self.rag_system = rag_system
        self.processing: set[str] = set()

    def on_created(self, event):  # type: ignore[override]
        if getattr(event, "is_directory", False):
            return
        path = Path(event.src_path)
        if path.name in self.processing:
            return
        self.processing.add(path.name)
        time.sleep(1.5)
        try:
            if self.rag_system.ingest_file(path):
                target = self.rag_system.processed_path / path.name
                try:
                    path.replace(target)
                except Exception:
                    pass
        finally:
            self.processing.discard(path.name)


# Global singleton for compatibility
rag_system: Optional[RAGSystem] = None


def get_rag_system() -> RAGSystem:
    global rag_system
    if rag_system is None:
        rag_system = RAGSystem()
    return rag_system


if __name__ == "__main__":
    rag = get_rag_system()
    print(json.dumps({"documents": rag.get_document_list()[:3], "analytics": rag.analytics.latest(3)}, indent=2))
