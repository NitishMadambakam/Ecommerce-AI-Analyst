import os

import httpx

from dotenv import load_dotenv


load_dotenv()


class APIClient:

    def __init__(self):

        self.base_url = os.getenv(
            "FRONTEND_API_URL",
            "http://127.0.0.1:8000"
        ).rstrip("/")

        self.timeout = float(
            os.getenv("FRONTEND_API_TIMEOUT", "300")
        )

    def _request(self, method, endpoint, **kwargs):

        try:

            timeout = (
                5.0 if method == "GET"
                else self.timeout
            )

            with httpx.Client(timeout=timeout) as client:

                response = client.request(
                    method,
                    f"{self.base_url}{endpoint}",
                    **kwargs
                )

            payload = response.json()

            if not isinstance(payload, dict):

                raise ValueError("Invalid API response.")

            return {
                "http_status": response.status_code,
                "payload": payload
            }

        except httpx.TimeoutException:

            return self._error(
                "The request timed out."
            )

        except httpx.RequestError:

            return self._error(
                "Unable to connect to the backend."
            )

        except Exception:

            return self._error(
                "Unable to process the API response."
            )

    @staticmethod
    def _error(message):

        return {
            "http_status": 0,
            "payload": {
                "status": "error",
                "message": message
            }
        }

    def check_health(self):

        return self._request(
            "GET",
            "/health"
        )

    def check_readiness(self):

        return self._request(
            "GET",
            "/ready"
        )

    def get_metadata(self):

        return self._request(
            "GET",
            "/api/v1/metadata"
        )

    def get_usage(self):

        return self._request(
            "GET",
            "/api/v1/usage"
        )

    def ask_question(self, question):

        return self._request(
            "POST",
            "/api/v1/analytics/query",
            json={
                "question": question,
                "max_sql_retries": 2
            }
        )


# Shared API client

api_client = APIClient()