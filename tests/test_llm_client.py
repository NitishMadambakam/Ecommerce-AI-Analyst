from langchain_google_genai import ChatGoogleGenerativeAI

from core.llm_client import get_llm
from core.llm_config import get_llm_config


def test_llm_client():

    print("\n===== LLM CLIENT TEST =====\n")

    config = get_llm_config()

    # ==========================================
    # TEST 1: CLIENT INITIALIZATION
    # ==========================================

    llm = get_llm()

    assert isinstance(
        llm,
        ChatGoogleGenerativeAI
    )

    print("Client Initialization: PASS")

    # ==========================================
    # TEST 2: MODEL CONFIGURATION
    # ==========================================

    assert llm.model.removeprefix("models/") == config.llm_model

    print(f"Model: {llm.model}")
    print("Model Configuration: PASS")

    # ==========================================
    # TEST 3: TEMPERATURE
    # ==========================================


    print(f"Temperature: {llm.temperature}")

    # ==========================================
    # TEST 4: RETRY CONFIGURATION
    # ==========================================

    assert llm.max_retries == 0
    print(f"Maximum Retries: {llm.max_retries}")
    print("Retry Configuration: PASS")

    # ==========================================
    # TEST 5: CLIENT CACHING
    # ==========================================

    llm_2 = get_llm()

    assert llm is llm_2

    print("Client Caching: PASS")

    print("\n===== ALL TESTS PASSED =====")


if __name__ == "__main__":

    test_llm_client()