from __future__ import annotations

import io
import os
from dataclasses import dataclass
from typing import List, Dict, Any, Tuple

import pandas as pd
from pypdf import PdfReader
from docx import Document as DocxDocument
from duckduckgo_search import DDGS
import requests
from bs4 import BeautifulSoup


@dataclass
class IngestionResult:
    sources: List[Dict[str, Any]]  # {type, title, content, meta}
    combined_context: str
    citations: List[Dict[str, str]]  # {title, url}
    tables: List[pd.DataFrame]


def _read_pdf(file_bytes: bytes) -> str:
    reader = PdfReader(io.BytesIO(file_bytes))
    texts: List[str] = []
    for page in reader.pages:
        try:
            texts.append(page.extract_text() or "")
        except Exception:
            continue
    return "\n".join(texts)


def _read_docx(file_bytes: bytes) -> str:
    bio = io.BytesIO(file_bytes)
    doc = DocxDocument(bio)
    return "\n".join(p.text for p in doc.paragraphs)


def _read_csv(file_bytes: bytes) -> Tuple[str, pd.DataFrame]:
    df = pd.read_csv(io.BytesIO(file_bytes))
    return df.to_csv(index=False), df


def _read_xlsx(file_bytes: bytes) -> Tuple[str, List[pd.DataFrame]]:
    xls = pd.ExcelFile(io.BytesIO(file_bytes))
    frames: List[pd.DataFrame] = []
    texts: List[str] = []
    for sheet in xls.sheet_names:
        df = xls.parse(sheet)
        frames.append(df)
        texts.append(df.to_csv(index=False))
    return "\n".join(texts), frames


def _web_search(query: str, max_results: int = 5) -> List[Dict[str, str]]:
    """Run a guarded DuckDuckGo search. Returns [] on any failure."""
    if not query or not query.strip():
        return []
    results: List[Dict[str, str]] = []
    try:
        with DDGS() as ddgs:
            for r in ddgs.text(query.strip(), max_results=max_results, region="wt-wt", safesearch="moderate"):
                if not isinstance(r, dict):
                    continue
                title = r.get("title") or r.get("source") or "Result"
                href = r.get("href") or r.get("link")
                if not href:
                    continue
                results.append({"title": title, "url": href})
    except Exception:
        # Fallback to no web results on any library/site error
        return []
    return results


def _fetch_and_clean(url: str, timeout: int = 10) -> str:
    try:
        resp = requests.get(url, timeout=timeout, headers={"User-Agent": "Mozilla/5.0"})
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        for script in soup(["script", "style", "noscript"]):
            script.decompose()
        text = soup.get_text(" ")
        return " ".join(text.split())
    except Exception:
        return ""


def _derive_query_from_sources(sources: List[Dict[str, Any]], fallback: str = "latest market trends") -> str:
    """Build a basic keyword query from source titles/contents if the user query is generic."""
    candidate_texts: List[str] = []
    for s in sources:
        title = s.get("title") or ""
        content = s.get("content") or ""
        if title:
            candidate_texts.append(title)
        if content:
            candidate_texts.append(content[:400])
    blob = " ".join(candidate_texts)
    if not blob.strip():
        return fallback
    # Simple keyword extraction: filter by length and alnum, keep first 8 unique
    words: List[str] = []
    seen = set()
    for w in blob.split():
        token = "".join(ch for ch in w if ch.isalnum()).lower()
        if len(token) >= 4 and token not in seen:
            seen.add(token)
            words.append(token)
        if len(words) >= 8:
            break
    return " ".join(words) if words else fallback


def process_uploads_and_search(uploaded_files: List[Any], user_query: str, top_k: int = 5) -> IngestionResult:
    sources: List[Dict[str, Any]] = []
    citations: List[Dict[str, str]] = []
    tables: List[pd.DataFrame] = []

    # Local documents
    if uploaded_files:
        for f in uploaded_files:
            name = getattr(f, "name", "document")
            suffix = os.path.splitext(name)[1].lower()
            data = f.read()

            if suffix == ".pdf":
                text = _read_pdf(data)
                sources.append({"type": "pdf", "title": name, "content": text, "meta": {}})
            elif suffix == ".docx":
                text = _read_docx(data)
                sources.append({"type": "docx", "title": name, "content": text, "meta": {}})
            elif suffix == ".csv":
                text, df = _read_csv(data)
                sources.append({"type": "csv", "title": name, "content": text, "meta": {}})
                tables.append(df)
            elif suffix == ".xlsx":
                text, frames = _read_xlsx(data)
                sources.append({"type": "xlsx", "title": name, "content": text, "meta": {}})
                tables.extend(frames)
            else:
                continue

    # Sanitize or derive a web query
    default_markers = ["Generate report for uploaded document", "uploaded document(s)"]
    is_default = not user_query or any(m in user_query for m in default_markers)
    query = _derive_query_from_sources(sources) if is_default else user_query

    # Web search using derived/custom query
    web_results = _web_search(query, max_results=top_k)
    for r in web_results:
        content = _fetch_and_clean(r["url"]) or r["title"]
        sources.append({"type": "web", "title": r["title"], "content": content, "meta": {"url": r["url"]}})
        citations.append({"title": r["title"], "url": r["url"]})

    combined_context = "\n\n".join(
        f"Source: {s.get('title','untitled')}\n{s.get('content','')}" for s in sources
    )

    return IngestionResult(
        sources=sources,
        combined_context=combined_context,
        citations=citations,
        tables=tables,
    )
