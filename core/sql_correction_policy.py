class SQLCorrectionPolicy:

    # Security-related failures must not be retried.

    NON_RETRYABLE_PATTERNS = (
        "privacy:",
        "security",
        "blocked",
        "forbidden",
        "prohibited",
        "unsafe",
        "not permitted",
        "not allowed",
        "read-only",
        "multiple statements",
        "multiple sql statements",
        "database connection",
        "connection refused",
        "connection lost",
        "access denied",
        "authentication",
        "permission denied",
        "timeout",
        "unexpected",
        "internal error"
    )

    # Known correctable validation failures.

    RETRYABLE_PATTERNS = (
        "unknown column",
        "unknown sql column",
        "unknown table",
        "unknown sql table",
        "invalid column",
        "invalid sql column",
        "invalid table",
        "invalid sql table",
        "column not found",
        "table not found",
        "ambiguous column",
        "unresolved column",
        "could not resolve",
        "cannot resolve",
        "does not exist",
        "schema validation",
        "join validation",
        "invalid join",
        "foreign key",
        "join condition",
        "missing join",
        "syntax error",
        "parse error",
        "parsing error",
        "performance validation",
        "too many joins",
        "too many subqueries",
        "too many ctes",
        "query complexity",
        "offset exceeds",
        "limit exceeds",
        "unknown sql column",
        "unknown sql table",
        "invalid sql column",
        "invalid sql table",
    )

    def can_retry(
        self,
        validation_errors: list[str],
        retry_count: int,
        max_retries: int
    ) -> bool:

        # Validate retry configuration.

        if (
            type(retry_count) is not int
            or type(max_retries) is not int
            or retry_count < 0
            or max_retries < 0
            or max_retries > 3
        ):

            return False

        # Retry limit reached.

        if retry_count >= max_retries:

            return False

        # No validation feedback available.

        if not isinstance(validation_errors, list):

            return False

        if not validation_errors:

            return False

        normalized_errors = []

        for error in validation_errors:

            if not isinstance(error, str):

                return False

            error = error.strip().lower()

            if not error:

                return False

            normalized_errors.append(error)

        # Security failures take priority.

        for error in normalized_errors:

            if any(
                pattern in error
                for pattern in self.NON_RETRYABLE_PATTERNS
            ):

                return False

        # Every error must be recognized as correctable.

        return all(
            any(
                pattern in error
                for pattern in self.RETRYABLE_PATTERNS
            )
            for error in normalized_errors
        )


# Shared policy instance

sql_correction_policy = SQLCorrectionPolicy()