# src/report.py
from __future__ import annotations

import os
from typing import Dict, List
from datetime import datetime

from docx import Document
from docx.shared import Inches
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from src.charts import FigureInfo

def _timestamp() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")

def build_docx_report(
    sections: Dict[str, str], 
    figures: List[FigureInfo], 
    citations: List[Dict[str, str]]
) -> str:
    """Build DOCX report (link to HTML charts)"""
    os.makedirs("reports", exist_ok=True)
    path = os.path.join("reports", f"report_{_timestamp()}.docx")

    doc = Document()
    doc.add_heading("Automated Report", level=0)

    # Add sections
    for name, content in sections.items():
        doc.add_heading(name, level=1)
        for para in content.split("\n"):
            if para.strip():
                doc.add_paragraph(para.strip())

    # Add chart references (since we can't embed HTML)
    if figures:
        doc.add_heading("Visualizations", level=1)
        doc.add_paragraph(
            "Interactive charts have been saved as HTML files. "
            "Open them in your browser to view."
        )
        for fig in figures:
            doc.add_heading(fig.title, level=2)
            doc.add_paragraph(f"File: {os.path.basename(fig.html_path)}")

    # Add citations
    if citations:
        doc.add_heading("References", level=1)
        for c in citations:
            title = c.get("title", "Source")
            url = c.get("url", "")
            doc.add_paragraph(f"{title} - {url}")

    doc.save(path)
    return path

def build_pdf_report(
    sections: Dict[str, str], 
    figures: List[FigureInfo], 
    citations: List[Dict[str, str]]
) -> str:
    """Build PDF report (link to HTML charts)"""
    os.makedirs("reports", exist_ok=True)
    path = os.path.join("reports", f"report_{_timestamp()}.pdf")

    c = canvas.Canvas(path, pagesize=A4)
    width, height = A4

    def draw_wrapped_text(text: str, x: int, y: int, max_width: int, leading: int = 14) -> int:
        from reportlab.lib.utils import simpleSplit
        lines = simpleSplit(text, 'Helvetica', 10, max_width)
        for line in lines:
            c.drawString(x, y, line)
            y -= leading
        return y

    y = height - 40
    c.setFont("Helvetica-Bold", 16)
    c.drawString(40, y, "Automated Report")
    y -= 30

    # Sections
    c.setFont("Helvetica-Bold", 12)
    for name, content in sections.items():
        c.drawString(40, y, name)
        y -= 18
        c.setFont("Helvetica", 10)
        for para in content.split("\n"):
            if not para.strip():
                continue
            y = draw_wrapped_text(para.strip(), 40, y, int(width - 80))
            y -= 6
            if y < 120:
                c.showPage()
                y = height - 40
                c.setFont("Helvetica", 10)
        c.setFont("Helvetica-Bold", 12)
        y -= 10

    # Chart references
    if figures:
        c.drawString(40, y, "Visualizations")
        y -= 18
        c.setFont("Helvetica", 10)
        c.drawString(40, y, "Interactive charts saved as HTML files:")
        y -= 14
        for fig in figures:
            c.setFont("Helvetica-Bold", 10)
            text = f"{fig.title} - {os.path.basename(fig.html_path)}"
            y = draw_wrapped_text(text, 40, y, int(width - 80))
            y -= 10
        c.setFont("Helvetica", 10)

    # Citations
    if citations:
        if y < 120:
            c.showPage()
            y = height - 40
        c.setFont("Helvetica-Bold", 12)
        c.drawString(40, y, "References")
        y -= 18
        c.setFont("Helvetica", 10)
        for cit in citations:
            line = f"{cit.get('title','Source')} - {cit.get('url','')}"
            y = draw_wrapped_text(line, 40, y, int(width - 80))
            y -= 6
            if y < 120:
                c.showPage()
                y = height - 40
                c.setFont("Helvetica", 10)

    c.save()
    return path
