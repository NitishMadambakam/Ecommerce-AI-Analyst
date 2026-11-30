import os

from dotenv import load_dotenv
from langsmith import Client


load_dotenv()


def is_tracing_enabled() -> bool:

    return os.getenv(
        "LANGSMITH_TRACING",
        "false"
    ).strip().lower() == "true"


def get_langsmith_client() -> Client:

    api_key = os.getenv("LANGSMITH_API_KEY")

    if not api_key or not api_key.strip():

        raise ValueError(
            "LangSmith API key is missing."
        )

    if api_key == "PASTE_YOUR_LANGSMITH_API_KEY":

        raise ValueError(
            "Replace the LangSmith API key placeholder."
        )

    return Client(
        api_key=api_key,
        api_url=os.getenv(
            "LANGSMITH_ENDPOINT",
            "https://api.smith.langchain.com"
        )
    )


def get_tracing_summary() -> dict:

    return {
        "tracing_enabled": is_tracing_enabled(),

        "project": os.getenv(
            "LANGSMITH_PROJECT",
            "default"
        ),

        "endpoint": os.getenv(
            "LANGSMITH_ENDPOINT"
        ),

        "api_key": (
            "Configured (Hidden)"
            if os.getenv("LANGSMITH_API_KEY")
            else "Missing"
        )
    }