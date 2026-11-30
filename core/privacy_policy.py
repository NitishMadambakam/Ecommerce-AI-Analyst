# ==========================================
# RESTRICTED DATABASE COLUMNS
# ==========================================

RESTRICTED_COLUMNS = {
    "first_name",
    "last_name",
    "full_name",
    "customer_name",
    "email",
    "email_address",
    "phone",
    "phone_number",
    "mobile",
    "mobile_number",
    "address",
    "password",
    "password_hash",
    "credit_card_number",
    "card_number",
    "cvv",
    "aadhaar_number",
    "pan_number"
}


# ==========================================
# PRIVACY POLICY
# ==========================================

class PrivacyPolicy:

    @staticmethod
    def normalize_column(column_name: str) -> str:

        return (
            column_name.strip()
            .lower()
            .replace(" ", "_")
            .replace("-", "_")
        )

    def is_restricted_column(
        self,
        column_name: str
    ) -> bool:

        normalized = self.normalize_column(
            column_name
        )

        return normalized in RESTRICTED_COLUMNS

    def get_restricted_columns(self) -> list[str]:

        return sorted(RESTRICTED_COLUMNS)


# ==========================================
# SHARED INSTANCE
# ==========================================

privacy_policy = PrivacyPolicy()