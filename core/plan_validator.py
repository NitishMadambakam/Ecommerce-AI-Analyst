from core.agent_schemas import QueryPlan
from core.schema_registry import schema_registry
from core.business_registry import business_registry
from core.exceptions import PlanningError


class PlanValidator:

    TIME_DIMENSIONS = {
        "day",
        "month",
        "quarter",
        "year"
    }

    # ==========================================
    # VALIDATE METRICS
    # ==========================================

    def _validate_metrics(self, plan: QueryPlan):

        if (
            plan.intent != "detail"
            and not plan.metrics
        ):

            raise PlanningError(
                "At least one business metric is required."
            )

        for metric in plan.metrics:

            if not business_registry.metric_exists(metric):

                raise PlanningError(
                    f"Unknown business metric: {metric}"
                )

    # ==========================================
    # VALIDATE TABLES
    # ==========================================

    def _validate_tables(self, plan: QueryPlan):

        for table in plan.required_tables:

            if not schema_registry.table_exists(table):

                raise PlanningError(
                    f"Unknown table: {table}"
                )

    # ==========================================
    # VALIDATE DIMENSIONS
    # ==========================================

    def _validate_dimensions(
        self,
        plan: QueryPlan
    ) -> set[str]:

        dimension_tables = set()

        for dimension in plan.dimensions:

            if dimension in self.TIME_DIMENSIONS:

                continue

            if dimension.count(".") != 1:

                raise PlanningError(
                    f"Invalid dimension format: {dimension}"
                )

            table, column = dimension.split(".")

            if not schema_registry.table_exists(table):

                raise PlanningError(
                    f"Unknown dimension table: {table}"
                )

            if not schema_registry.column_exists(
                table,
                column
            ):

                raise PlanningError(
                    f"Unknown dimension column: {dimension}"
                )

            dimension_tables.add(table)

        return dimension_tables

    # ==========================================
    # VALIDATE DATE RANGE
    # ==========================================

    def _validate_dates(self, plan: QueryPlan):

        if (
            (plan.start_date is None)
            != (plan.end_date is None)
        ):

            raise PlanningError(
                "Both start date and end date are required."
            )

        if (
            plan.start_date is not None
            and plan.end_date is not None
            and plan.start_date >= plan.end_date
        ):

            raise PlanningError(
                "End date must be after start date."
            )

    # ==========================================
    # VALIDATE RANKING
    # ==========================================

    def _validate_ranking(self, plan: QueryPlan):

        if plan.intent != "ranking":

            return

        if plan.limit is None or plan.limit <= 0:

            raise PlanningError(
                "Ranking requires a positive limit."
            )

        if plan.sort_order not in ("ASC", "DESC"):

            raise PlanningError(
                "Ranking requires a valid sort order."
            )

        if not plan.dimensions:

            raise PlanningError(
                "Ranking requires at least one dimension."
            )

        if len(plan.metrics) != 1:

            raise PlanningError(
                "Ranking currently requires exactly one metric."
            )

    # ==========================================
    # VALIDATE TREND
    # ==========================================

    def _validate_trend(self, plan: QueryPlan):

        if plan.intent != "trend":

            return

        time_dimensions = [
            dimension
            for dimension in plan.dimensions
            if dimension in self.TIME_DIMENSIONS
        ]

        if len(time_dimensions) != 1:

            raise PlanningError(
                "Trend analysis requires exactly one time dimension."
            )

    # ==========================================
    # RESOLVE REQUIRED TABLES
    # ==========================================

    def _resolve_tables(
        self,
        plan: QueryPlan,
        dimension_tables: set[str]
    ) -> list[str]:

        metric_tables = (
            business_registry.get_required_tables(
                plan.metrics
            )
        )

        required_tables = sorted(
            set(plan.required_tables)
            | set(metric_tables)
            | dimension_tables
        )

        if not required_tables:

            raise PlanningError(
                "No required tables identified."
            )

        try:

            return schema_registry.expand_related_tables(
                required_tables
            )

        except ValueError as error:

            raise PlanningError(
                "Unable to resolve required table relationships."
            ) from error

    # ==========================================
    # VALIDATE COMPLETE QUERY PLAN
    # ==========================================

    def validate(
        self,
        plan: QueryPlan
    ) -> QueryPlan:

        if not isinstance(plan, QueryPlan):

            raise PlanningError(
                "Invalid query plan object."
            )

        # Non-executable plans are returned unchanged.
        # The workflow must stop or request clarification.

        if plan.needs_clarification:

            return plan

        if plan.intent == "unsupported":

            return plan

        self._validate_metrics(plan)

        self._validate_tables(plan)

        dimension_tables = (
            self._validate_dimensions(plan)
        )

        self._validate_dates(plan)

        self._validate_ranking(plan)

        self._validate_trend(plan)

        required_tables = self._resolve_tables(
            plan,
            dimension_tables
        )

        # Return a new validated plan.

        return plan.model_copy(
            update={
                "required_tables": required_tables
            }
        )


# Shared validator instance
plan_validator = PlanValidator()