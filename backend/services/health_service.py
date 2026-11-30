import logging

from time import perf_counter

from sqlalchemy import text

from database.connection import get_readonly_engine


logger = logging.getLogger(__name__)


# ==========================================
# HEALTH SERVICE
# ==========================================

class HealthService:

    def check_database(self) -> dict:

        start_time = perf_counter()

        engine = None

        try:

            engine = get_readonly_engine()

            with engine.connect() as connection:

                result = connection.execute(
                    text("SELECT 1")
                ).scalar_one()

            if result != 1:

                raise RuntimeError(
                    "Unexpected database health check result."
                )

            return {
                "status": "healthy",
                "response_time_seconds": round(
                    perf_counter() - start_time,
                    4
                )
            }

        except Exception:

            logger.warning(
                "Database readiness check failed."
            )

            return {
                "status": "unhealthy",
                "message": "Database is unavailable.",
                "response_time_seconds": round(
                    perf_counter() - start_time,
                    4
                )
            }

        finally:

            if engine is not None:

                engine.dispose()

    # ==========================================
    # APPLICATION READINESS
    # ==========================================

    def check_readiness(self) -> dict:

        database = self.check_database()

        is_ready = (
            database["status"] == "healthy"
        )

        return {
            "status": (
                "ready" if is_ready else "not_ready"
            ),
            "checks": {
                "application": {
                    "status": "healthy"
                },
                "database": database
            }
        }


# ==========================================
# SHARED INSTANCE
# ==========================================

health_service = HealthService()