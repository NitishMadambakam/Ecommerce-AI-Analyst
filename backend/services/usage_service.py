from core.llm_service import llm_service


# ==========================================
# USAGE SERVICE
# ==========================================

class UsageService:

    def get_usage(self) -> dict:

        # ==========================================
        # LLM USAGE STATISTICS
        # ==========================================

        usage = llm_service.get_usage_summary()

        # ==========================================
        # RATE LIMIT STATISTICS
        # ==========================================

        rate_limits = llm_service.get_rate_limit_summary()

        # ==========================================
        # CALCULATE SUCCESS RATE
        # ==========================================

        total_requests = usage.get(
            "total_requests", 0
        )

        successful_requests = usage.get(
            "successful_requests", 0
        )

        success_rate = (
            round(
                successful_requests / total_requests * 100,
                2
            )
            if total_requests > 0
            else 0.0
        )

        # ==========================================
        # BUILD RESPONSE
        # ==========================================

        return {
            "usage": {
                "total_requests": total_requests,
                "successful_requests": successful_requests,
                "failed_requests": usage.get(
                    "failed_requests", 0
                ),
                "input_tokens": usage.get(
                    "input_tokens", 0
                ),
                "output_tokens": usage.get(
                    "output_tokens", 0
                ),
                "total_tokens": usage.get(
                    "total_tokens", 0
                ),
                "success_rate_percent": success_rate
            },
            "rate_limits": rate_limits,
            "tracking": {
                "scope": "current_process",
                "persistent": False,
                "provider_verified": False
            }
        }


# ==========================================
# SHARED INSTANCE
# ==========================================

usage_service = UsageService()