from dataclasses import dataclass
import os


@dataclass(frozen=True)
class Settings:
    groq_api_key: str
    groq_model: str


def get_settings() -> Settings:
    return Settings(
        groq_api_key=os.getenv("GROQ_API_KEY", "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"),
        groq_model=os.getenv("GROQ_MODEL", "llama-3.1-8b-instant"),
    )
