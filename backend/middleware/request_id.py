from uuid import uuid4

from fastapi import Request

from starlette.middleware.base import BaseHTTPMiddleware


# ==========================================
# REQUEST ID HEADER
# ==========================================

REQUEST_ID_HEADER = "X-Request-ID"


# ==========================================
# REQUEST ID MIDDLEWARE
# ==========================================

class RequestIDMiddleware(BaseHTTPMiddleware):

    async def dispatch(
        self,
        request: Request,
        call_next
    ):

        # Generate a unique server-side request ID.

        request_id = str(uuid4())

        # Store the ID in the request context.

        request.state.request_id = request_id

        # Execute the requested endpoint.

        response = await call_next(request)

        # Attach the request ID to the response.

        response.headers[REQUEST_ID_HEADER] = (
            request_id
        )

        return response


# ==========================================
# REQUEST ID HELPER
# ==========================================

def get_request_id(request: Request) -> str:

    request_id = getattr(
        request.state,
        "request_id",
        None
    )

    if not request_id:

        request_id = str(uuid4())

        request.state.request_id = request_id

    return request_id