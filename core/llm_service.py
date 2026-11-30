import json
import logging

from time import perf_counter

from pydantic import BaseModel, ValidationError

from core.llm_client import (
    get_llm,
    get_structured_llm
)

from core.rate_limiter import rate_limiter
from core.usage_tracker import usage_tracker

from core.exceptions import (
    EcommerceAIError,
    LLMError,
    LLMAuthenticationError,
    RateLimitExceededError,
    LLMTimeoutError,
    LLMResponseError,
    LLMServiceUnavailableError
)


logger = logging.getLogger(__name__)


class LLMService:

    # ==========================================
    # ESTIMATE INPUT TOKENS
    # ==========================================

    def estimate_tokens(
        self,
        prompt: str,
        schema: type[BaseModel] | None = None
    ) -> int:

        content = prompt

        if schema is not None:

            content += json.dumps(
                schema.model_json_schema(),
                ensure_ascii=False
            )

        # Conservative approximation
        estimated_tokens = len(
            content.encode("utf-8")
        )

        return max(1, estimated_tokens + 256)

    # ==========================================
    # VALIDATE PROMPT
    # ==========================================

    def _validate_prompt(self, prompt: str):

        if not isinstance(prompt, str):

            raise ValueError(
                "Prompt must be a string."
            )

        if not prompt.strip():

            raise ValueError(
                "Prompt cannot be empty."
            )

    # ==========================================
    # EXTRACT TEXT RESPONSE
    # ==========================================

    def _extract_text(self, response) -> str:

        content = response.content

        if isinstance(content, str):

            return content.strip()

        if isinstance(content, list):

            return "".join(
                block
                if isinstance(block, str)
                else block.get("text", "")
                for block in content
                if isinstance(block, str)
                or (
                    isinstance(block, dict)
                    and block.get("type") == "text"
                )
            ).strip()

        return ""

    # ==========================================
    # CLASSIFY ERRORS
    # ==========================================

    def _classify_error(
        self,
        error: Exception
    ) -> EcommerceAIError:

        if isinstance(error, EcommerceAIError):

            return error

        if isinstance(error, ValidationError):

            return LLMResponseError()

        # Inspect wrapped SDK exceptions as well
        current = error
        visited = set()

        while (
            current is not None
            and id(current) not in visited
        ):

            visited.add(id(current))

            error_name = type(current).__name__.lower()

            status_code = getattr(
                current,
                "status_code",
                None
            )

            if status_code is None:

                status_code = getattr(
                    current,
                    "code",
                    None
                )

            if callable(status_code):

                status_code = None

            if (
                status_code in (401, 403)
                or error_name in (
                    "unauthenticated",
                    "permissiondenied",
                    "authenticationerror"
                )
            ):

                return LLMAuthenticationError()

            if (
                status_code == 429
                or error_name in (
                    "resourceexhausted",
                    "ratelimiterror",
                    "toomanyrequests"
                )
            ):

                return RateLimitExceededError()

            if (
                isinstance(current, TimeoutError)
                or status_code in (408, 504)
                or "timeout" in error_name
                or "deadlineexceeded" in error_name
            ):

                return LLMTimeoutError()

            if (
                status_code in (500, 502, 503)
                or error_name in (
                    "serviceunavailable",
                    "internalservererror",
                    "servererror",
                    "connecterror"
                )
            ):

                return LLMServiceUnavailableError()

            current = (
                current.__cause__
                or current.__context__
            )

        return LLMError()

    # ==========================================
    # NORMAL TEXT INVOCATION
    # ==========================================

    def invoke(self, prompt: str) -> str:

        self._validate_prompt(prompt)

        llm = get_llm()

        estimated_tokens = self.estimate_tokens(
            prompt
        )

        rate_limiter.acquire(
            estimated_tokens=estimated_tokens
        )

        start_time = perf_counter()

        try:

            response = llm.invoke(prompt)

            elapsed = (
                perf_counter() - start_time
            )

            response_text = self._extract_text(
                response
            )

            if not response_text:

                raise LLMResponseError(
                    "The AI service returned an empty response."
                )

            usage_tracker.record_success(
                usage_metadata=response.usage_metadata,
                latency_seconds=elapsed
            )

            return response_text

        except Exception as error:

            elapsed = (
                perf_counter() - start_time
            )

            usage_tracker.record_failure(
                latency_seconds=elapsed
            )

            classified_error = self._classify_error(
                error
            )

            logger.warning(
                "LLM request failed: %s",
                classified_error.error_code
            )

            raise classified_error from error

    # ==========================================
    # STRUCTURED OUTPUT INVOCATION
    # ==========================================

    def invoke_structured(
        self,
        prompt: str,
        schema: type[BaseModel]
    ) -> BaseModel:

        self._validate_prompt(prompt)

        if (
            not isinstance(schema, type)
            or not issubclass(schema, BaseModel)
        ):

            raise TypeError(
                "Schema must be a Pydantic BaseModel class."
            )

        structured_llm = get_structured_llm(
            schema,
            include_raw=True
        )

        estimated_tokens = self.estimate_tokens(
            prompt,
            schema
        )

        rate_limiter.acquire(
            estimated_tokens=estimated_tokens
        )

        start_time = perf_counter()

        try:

            result = structured_llm.invoke(
                prompt
            )

            elapsed = (
                perf_counter() - start_time
            )

            if result.get("parsing_error") is not None:

                raise LLMResponseError(
                    "Unable to parse the structured AI response."
                )

            parsed_response = result.get("parsed")

            raw_response = result.get("raw")

            if not isinstance(
                parsed_response,
                schema
            ):

                raise LLMResponseError(
                    "The structured response is invalid."
                )

            usage_metadata = getattr(
                raw_response,
                "usage_metadata",
                None
            )

            usage_tracker.record_success(
                usage_metadata=usage_metadata,
                latency_seconds=elapsed
            )

            return parsed_response

        except Exception as error:

            elapsed = (
                perf_counter() - start_time
            )

            usage_tracker.record_failure(
                latency_seconds=elapsed
            )

            classified_error = self._classify_error(
                error
            )

            logger.warning(
                "Structured LLM request failed: %s",
                classified_error.error_code
            )

            raise classified_error from error

    # ==========================================
    # USAGE STATISTICS
    # ==========================================

    def get_usage_summary(self) -> dict:

        return usage_tracker.get_summary()

    # ==========================================
    # RATE LIMIT STATISTICS
    # ==========================================

    def get_rate_limit_summary(self) -> dict:

        return rate_limiter.get_summary()


# Shared service instance
llm_service = LLMService()