from core.business_metrics import (
    BUSINESS_METRICS,
    BUSINESS_RULES
)


class BusinessRegistry:

    def get_metrics(self):

        return list(BUSINESS_METRICS.keys())

    def metric_exists(self, metric_key):

        return metric_key in BUSINESS_METRICS

    def get_metric(self, metric_key):

        if not self.metric_exists(metric_key):

            raise ValueError(
                f"Unknown business metric: {metric_key}"
            )

        return BUSINESS_METRICS[metric_key]

    def get_metric_catalog(self):

        return [
            {
                "key": key,
                "name": metric["name"],
                "description": metric["description"],
                "synonyms": metric["synonyms"]
            }
            for key, metric in BUSINESS_METRICS.items()
        ]

    def get_required_tables(self, metric_keys):

        tables = set()

        for metric_key in metric_keys:

            metric = self.get_metric(metric_key)

            tables.update(metric["tables"])

        return sorted(tables)

    def generate_metric_context(self, metric_keys):

        context = []

        for metric_key in metric_keys:

            metric = self.get_metric(metric_key)

            context.append(
                f"METRIC: {metric['name']}"
            )

            context.append(
                f"Description: {metric['description']}"
            )

            context.append(
                f"Formula: {metric['formula'].strip()}"
            )

            context.append(
                f"Required Tables: "
                f"{', '.join(metric['tables'])}"
            )

            if metric["filters"]:

                context.append("Required Filters:")

                for condition in metric["filters"]:

                    context.append(
                        f"  - {condition}"
                    )

            if metric["date_column"]:

                context.append(
                    f"Date Column: "
                    f"{metric['date_column']}"
                )

            if metric.get("notes"):

                context.append(
                    f"Notes: {metric['notes']}"
                )

            context.append("")

        return "\n".join(context)

    def generate_business_rules(self):

        return "\n".join(
            f"{index}. {rule}"
            for index, rule in enumerate(
                BUSINESS_RULES, 1
            )
        )


business_registry = BusinessRegistry()