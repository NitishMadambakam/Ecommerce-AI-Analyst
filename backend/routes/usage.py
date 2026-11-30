import logging

from fastapi import APIRouter, HTTPException

from backend.services.usage_service import (
    usage_service
)


logger = logging.getLogger(__name__)


# ==========================================
# USAGE ROUTER
# ==========================================

router = APIRouter(
    prefix="/api/v1",
    tags=["Usage"]
)


# ==========================================
# USAGE ENDPOINT
# ==========================================

@router.get(
    "/usage",
    summary="Get LLM usage and rate limit statistics",
    description=(
        "Returns local LLM request statistics, "
        "token consumption, success rate and "
        "application-managed rate limit information."
    )
)
def get_usage():

    try:

        return usage_service.get_usage()

    except Exception:

        logger.warning(
            "Unable to retrieve LLM usage statistics."
        )

        raise HTTPException(
            status_code=503,
            detail="LLM usage statistics are unavailable."
        )