import sqlglot

from sqlglot import exp

from core.privacy_policy import privacy_policy


# ==========================================
# SQL PRIVACY VALIDATOR
# ==========================================

class SQLPrivacyValidator:

    def validate(self, sql: str) -> list[str]:

        errors = []

        if not isinstance(sql, str) or not sql.strip():

            return [
                "Privacy: SQL must not be empty."
            ]

        # ==========================================
        # PARSE SQL
        # ==========================================

        try:

            statements = sqlglot.parse(
                sql,
                read="mysql"
            )

        except Exception:

            return [
                "Privacy: Unable to inspect SQL."
            ]

        if (
            len(statements) != 1
            or statements[0] is None
        ):

            return [
                "Privacy: Exactly one SQL statement is required."
            ]

        expression = statements[0]

        # ==========================================
        # BLOCK RESTRICTED COLUMNS
        # ==========================================

        restricted_columns = set()

        for column in expression.find_all(exp.Column):

            column_name = column.name

            if privacy_policy.is_restricted_column(
                column_name
            ):

                restricted_columns.add(
                    column_name.lower()
                )

        for column_name in sorted(restricted_columns):

            errors.append(
                f"Privacy: Access to restricted column "
                f"'{column_name}' is not permitted."
            )

        # ==========================================
        # BLOCK WILDCARD COLUMN SELECTION
        # ==========================================

        for star in expression.find_all(exp.Star):

            # COUNT(*) is allowed because it does
            # not return individual column values.

            if isinstance(star.parent, exp.Count):

                continue

            errors.append(
                "Privacy: Wildcard column selection "
                "is not permitted. Select explicit columns."
            )

        return list(dict.fromkeys(errors))


# ==========================================
# SHARED INSTANCE
# ==========================================

sql_privacy_validator = SQLPrivacyValidator()