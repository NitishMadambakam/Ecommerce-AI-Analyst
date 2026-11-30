import asyncio

from time import perf_counter, sleep
from uuid import uuid4

from langsmith import traceable

from core.tracing import (
    is_tracing_enabled,
    get_langsmith_client,
    get_tracing_summary
)

from core.llm_client import get_llm


@traceable(
    name="Ecommerce LLM Trace Test",
    run_type="chain"
)
def traced_llm_request(question: str):

    llm = get_llm()

    start = perf_counter()

    response = llm.invoke(question)

    elapsed = perf_counter() - start

    if isinstance(response.content, str):

        response_text = response.content

    else:

        response_text = "".join(
            block.get("text", "")
            for block in response.content
            if isinstance(block, dict)
            and block.get("type") == "text"
        )

    return {
        "response": response_text,
        "execution_time": round(elapsed, 2),
        "token_usage": response.usage_metadata
    }


# ==========================================
# ASYNCHRONOUS TRACE RETRIEVAL
# ==========================================

async def retrieve_trace(client, run_id, project_id):

    for attempt in range(1, 11):

        try:

            run = client.read_run(run_id)

            if run.end_time is not None:

                return run

        except (TypeError, AttributeError):

            raise

        except Exception as e:

            print(
                f"Attempt {attempt}/10 - "
                f"Trace retrieval error: "
                f"{type(e).__name__}: {e}"
            )

        if attempt < 10:

            await asyncio.sleep(2)

    return None


def test_langsmith_tracing():

    print("\n===== LANGSMITH TRACING TEST =====\n")

    # ==========================================
    # TEST 1: TRACING CONFIGURATION
    # ==========================================

    assert is_tracing_enabled()

    summary = get_tracing_summary()

    for key, value in summary.items():

        print(f"{key}: {value}")

    print("\nTracing Configuration: PASS")

    # ==========================================
    # TEST 2: LANGSMITH AUTHENTICATION
    # ==========================================

    client = get_langsmith_client()

    list(client.list_projects(limit=1))

    print("LangSmith Authentication: PASS")

    # ==========================================
    # TEST 3: TRACED GEMINI REQUEST
    # ==========================================

    run_id = uuid4()

    result = traced_llm_request(
        "Reply with exactly: LANGSMITH CONNECTED",
        langsmith_extra={
            "run_id": run_id,
            "project_name": summary["project"],
            "client": client
        }
    )

    assert "LANGSMITH CONNECTED" in result["response"]

    print("\n===== LLM RESPONSE =====\n")

    print(f"Response: {result['response']}")

    print(
        f"Execution Time: "
        f"{result['execution_time']} seconds"
    )

    print(f"Token Usage: {result['token_usage']}")

    print("\nTraced Gemini Request: PASS")

    # ==========================================
    # TEST 4: RETRIEVE PROJECT ID
    # ==========================================

    client.flush()

    project = client.read_project(
        project_name=summary["project"]
    )

    project_id = project.id

    assert project_id is not None

    print("\n===== LANGSMITH PROJECT =====\n")

    print(f"Project Name: {summary['project']}")
    print(f"Project ID: {project_id}")

    print("Project Retrieval: PASS")

    # ==========================================
    # TEST 5: VERIFY TRACE UPLOAD
    # ==========================================

    run = asyncio.run(
        retrieve_trace(
            client=client,
            run_id=run_id,
            project_id=project_id
        )
    )

    assert run is not None, (
        "Trace was not found in LangSmith. "
        "Check the dashboard and tracing configuration."
    )

    print("\n===== TRACE DETAILS =====\n")

    print(f"Trace Name: {run.name}")
    print(f"Trace ID: {run.id}")

    print("\nTrace Upload Verification: PASS")

    print("\n===== ALL TESTS PASSED =====")


if __name__ == "__main__":

    test_langsmith_tracing()