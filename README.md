## Automated Report Generation with Charts (Streamlit + Groq)

### Features
- Hybrid ingestion: PDFs, DOCX, CSV/XLSX + live web search (DuckDuckGo)
- LLM processing (Groq) with 4 specialists: Executive Summary, Key Insights, Risks, Recommendations
- Citations from documents and web
- Chart generation (Plotly) when numeric/tabular data detected
- Export to DOCX and PDF
- Streamlit UI: upload files, choose tone, default vs. custom query

### Setup
1. Create virtual env (recommended) and install deps:
```bash
pip install -r requirements.txt
```
2. Copy env template and add your key:
```bash
copy .env.example .env  # Windows
# set GROQ_API_KEY in .env
```
3. Run app:
```bash
streamlit run app.py
```

### Env
- `.env`: `GROQ_API_KEY=...`, optional `GROQ_MODEL=mixtral-8x7b-32768`


