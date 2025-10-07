from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Any, List

from groq import Groq

from src.config import get_settings


@dataclass
class Specialist:
    name: str
    system_prompt: str

    def run(self, client: Groq, model: str, context: str, query: str, max_tokens: int = 800) -> str:
        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": f"Query: {query}\n\nContext:\n{context}"},
        ]
        resp = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=0.2,
            max_tokens=max_tokens,
        )
        return resp.choices[0].message.content.strip()


def build_specialists(tone: str, exec_len: int, insights_count: int) -> Dict[str, Specialist]:
    tone_clause = f"Use a {tone} tone." if tone else ""

    exec_summary = Specialist(
        name="Executive Summary",
        system_prompt=(
            f"You are an expert analyst. {tone_clause} "
            f"Write an executive summary of about {exec_len} words. "
            "Be crisp, factual, and actionable. Include 2-3 citations in [source] format when relevant."
        ),
    )

    key_insights = Specialist(
        name="Key Insights",
        system_prompt=(
            f"You identify the top {insights_count} insights. {tone_clause} "
            "Return bullet points with short explanations and cite sources inline in [source] format."
        ),
    )

    risks = Specialist(
        name="Risks",
        system_prompt=(
            f"You list major risks and uncertainties. {tone_clause} "
            "Include likelihood/impact where possible. Add brief rationale and citations."
        ),
    )

    recommendations = Specialist(
        name="Recommendations",
        system_prompt=(
            f"You provide prioritized recommendations. {tone_clause} "
            "Each rec should include expected impact and effort. Cite support where useful."
        ),
    )

    return {
        "Executive Summary": exec_summary,
        "Key Insights": key_insights,
        "Risks": risks,
        "Recommendations": recommendations,
    }


def _model_candidates(preferred: str) -> List[str]:
    # Supported/free-friendly fallbacks
    defaults = [
        "mixtral-8x7b-32768",
        "llama-3.1-8b-instant",
        "gemma2-9b-it",
    ]
    ordered: List[str] = []
    if preferred:
        ordered.append(preferred)
    for m in defaults:
        if m not in ordered:
            ordered.append(m)
    return ordered


def _truncate_context(context: str, max_chars: int) -> str:
    if len(context) <= max_chars:
        return context
    # Keep head and tail snippets to preserve some citations
    head = context[: max_chars // 2]
    tail = context[- max_chars // 2 :]
    return head + "\n...\n" + tail


def assemble_report_sections(specialists: Dict[str, Specialist], context: str, query: str) -> Dict[str, str]:
    settings = get_settings()
    client = Groq(api_key=settings.groq_api_key)

    results: Dict[str, str] = {}
    candidates = _model_candidates(settings.groq_model)

    # Progressive budgets to avoid over-length errors
    context_budgets = [15000, 10000, 6000, 3000]
    token_budgets = [800, 700, 600, 500]

    for name, sp in specialists.items():
        last_err_msg: str | None = None
        produced = False
        for model in candidates:
            for max_chars, max_tokens in zip(context_budgets, token_budgets):
                try:
                    truncated = _truncate_context(context, max_chars)
                    results[name] = sp.run(client, model, context=truncated, query=query, max_tokens=max_tokens)
                    produced = True
                    last_err_msg = None
                    break
                except Exception as e:
                    last_err_msg = f"{type(e).__name__}: {e}"
                    continue
            if produced:
                break
        if not produced:
            results[name] = f"[Error generating {name}: {last_err_msg}]"

    return results
