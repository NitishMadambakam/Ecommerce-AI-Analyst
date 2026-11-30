import os

from dotenv import load_dotenv
from google import genai


load_dotenv()


def list_gemini_models():

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise ValueError("GEMINI_API_KEY is missing.")

    client = genai.Client(api_key=api_key)

    print("\n===== AVAILABLE GEMINI MODELS =====\n")

    total_models = 0

    try:

        for model in client.models.list():

            supported_actions = model.supported_actions or []

            if "generateContent" not in supported_actions:
                continue

            total_models += 1

            print("=" * 60)

            print(f"Model ID: {model.name}")

            print(f"Display Name: {model.display_name}")

            print(f"Input Token Limit: {model.input_token_limit}")

            print(f"Output Token Limit: {model.output_token_limit}")

            print(f"Supported Actions: {supported_actions}")

        print("\n" + "=" * 60)

        print(f"Total Available Models: {total_models}")

        print("\n===== MODEL DISCOVERY COMPLETED =====")

    finally:

        client.close()


if __name__ == "__main__":

    list_gemini_models()