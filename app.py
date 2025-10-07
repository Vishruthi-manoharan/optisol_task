import os
from typing import List, Dict, Any

import streamlit as st
from dotenv import load_dotenv

from src.config import get_settings
from src.ingestion import IngestionResult, process_uploads_and_search
from src.llm import build_specialists, assemble_report_sections
from src.charts import extract_numeric_tables_and_generate_figures
from src.report import build_docx_report, build_pdf_report
from src.utils import ensure_dirs


def init() -> None:
    load_dotenv()
    ensure_dirs(["artifacts", "reports"])


def ui() -> None:
    st.set_page_config(page_title="AI Report Generator", layout="wide")
    st.title("Automated Report Generation with Charts")

    with st.sidebar:
        st.header("Settings")
        tone = st.selectbox("Tone", ["formal", "neutral", "casual"], index=0)
        mode = st.radio("Mode", ["Default: Generate report for uploaded documents", "Custom query"], index=0)
        custom_query = ""
        if mode == "Custom query":
            custom_query = st.text_input("Enter your query", placeholder="Generate a market trend report on renewable energy for 2025.")

        st.markdown("---")
        exec_len = st.slider("Executive Summary length (words)", 100, 400, 200)
        insights_count = st.slider("Key Insights count", 3, 10, 5)
        st.markdown("---")
        run_btn = st.button("Generate Report", type="primary")

    uploaded_files = st.file_uploader(
        "Upload documents (PDF, DOCX, CSV, XLSX)",
        accept_multiple_files=True,
        type=["pdf", "docx", "csv", "xlsx"],
    )

    if run_btn:
        settings = get_settings()
        if not settings.groq_api_key:
            st.error("GROQ_API_KEY not found. Set it in .env before running.")
            return

        query = custom_query.strip() if custom_query else "Generate report for uploaded document(s)."
        with st.spinner("Processing documents and searching the web..."):
            ingestion_result = process_uploads_and_search(uploaded_files, user_query=query, top_k=5)

        st.success(f"Ingested {len(ingestion_result.sources)} sources; consolidated context ready.")

        with st.spinner("Running LLM specialists..."):
            specialists = build_specialists(tone=tone, exec_len=exec_len, insights_count=insights_count)
            sections = assemble_report_sections(specialists=specialists, context=ingestion_result.combined_context, query=query)

        st.subheader("Report Sections")
        for name, content in sections.items():
            with st.expander(name, expanded=(name == "Executive Summary")):
                st.write(content)

        with st.spinner("Analyzing data and generating charts..."):
            fig_infos = extract_numeric_tables_and_generate_figures(ingestion_result, sections)
            for fig_info in fig_infos:
                st.plotly_chart(fig_info.figure, use_container_width=True)

        with st.spinner("Exporting report..."):
            docx_path = build_docx_report(sections, fig_infos, citations=ingestion_result.citations)
            pdf_path = build_pdf_report(sections, fig_infos, citations=ingestion_result.citations)

        st.success("Report generated!")
        st.download_button("Download DOCX", data=open(docx_path, "rb").read(), file_name=os.path.basename(docx_path))
        st.download_button("Download PDF", data=open(pdf_path, "rb").read(), file_name=os.path.basename(pdf_path))


if __name__ == "__main__":
    init()
    ui()
