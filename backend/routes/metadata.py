import logging

from fastapi import APIRouter, HTTPException

from backend.services.metadata_service import (
    metadata_service
)


logger = logging.getLogger(__name__)


# ==========================================
# METADATA ROUTER
# ==========================================

router = APIRouter(
    prefix="/api/v1",
    tags=["Metadata"]
)


# ==========================================
# METADATA ENDPOINT
# ==========================================

@router.get(
    "/metadata",
    summary="Get available analytics metadata",
    description=(
        "Returns supported database tables, "
        "business metrics, analytical capabilities "
        "and visualization types."
    )
)
def get_metadata():

    try:

        return metadata_service.get_metadata()

    except Exception:

        logger.warning(
            "Unable to retrieve analytics metadata."
        )

        raise HTTPException(
            status_code=503,
            detail="Analytics metadata is unavailable."
        )