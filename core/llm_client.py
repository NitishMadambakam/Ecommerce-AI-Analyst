from functools import lru_cache

from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel

from core.llm_config import get_llm_config


@lru_cache(maxsize=1)
def get_llm() -> ChatGoogleGenerativeAI:

    config = get_llm_config()

    return ChatGoogleGenerativeAI(
        model=config.llm_model,
        google_api_key=(
            config.gemini_api_key.get_secret_value()
        ),
        timeout=config.llm_timeout_seconds,
        max_retries=0,
        vertexai=False
    )


def get_structured_llm(
    schema: type[BaseModel],
    include_raw: bool = False
):

    if (
        not isinstance(schema, type)
        or not issubclass(schema, BaseModel)
    ):

        raise TypeError(
            "Schema must be a Pydantic BaseModel class."
        )

    return get_llm().with_structured_output(
        schema,
        method="json_schema",
        include_raw=include_raw
    )