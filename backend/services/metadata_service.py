from core.schema_registry import schema_registry

from core.business_registry import business_registry


# ==========================================
# METADATA SERVICE
# ==========================================

class MetadataService:

    def get_metadata(self) -> dict:

        # ==========================================
        # DATABASE TABLES
        # ==========================================

        tables = schema_registry.get_tables()

        # ==========================================
        # BUSINESS METRICS
        # ==========================================

        metrics = business_registry.get_metrics()

        # ==========================================
        # BUILD RESPONSE
        # ==========================================

        return {
            "database": {
                "dialect": "MySQL",
                "total_tables": len(tables),
                "tables": sorted(tables)
            },
            "business": {
                "total_metrics": len(metrics),
                "metrics": sorted(metrics)
            },
            "capabilities": {
                "aggregation": True,
                "comparison": True,
                "trend": True,
                "ranking": True,
                "detail": True,
                "sql_generation": True,
                "sql_validation": True,
                "sql_correction": True,
                "chart_recommendation": True,
                "read_only": True
            },
            "supported_charts": [
                "kpi",
                "table",
                "bar",
                "line",
                "pie",
                "scatter"
            ]
        }


# ==========================================
# SHARED INSTANCE
# ==========================================

metadata_service = MetadataService()