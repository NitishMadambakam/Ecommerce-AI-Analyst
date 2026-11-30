import streamlit as st

from frontend.api_client import api_client

from frontend.visualizations import (
    create_dataframe,
    render_visualization,
    format_label
)


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="E-commerce AI Analyst",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==========================================
# SESSION STATE
# ==========================================

if "messages" not in st.session_state:
    st.session_state.messages = []

if "selected_question" not in st.session_state:
    st.session_state.selected_question = None


# ==========================================
# SAMPLE QUESTIONS
# ==========================================

SAMPLE_QUESTIONS = [
    "What is the total number of orders?",
    "What is the total revenue in 2025?",
    "Show monthly revenue trends in 2025",
    "Top 5 categories by revenue",
    "What is the cancellation rate?",
    "Show stock quantity by warehouse",
    "Top 10 products by gross profit",
    "Show customers by state"
]


# ==========================================
# SIDEBAR
# ==========================================

with st.sidebar:

    st.title("📊 AI Analyst")

    st.caption("Multi-Agent E-commerce Analytics")

    st.divider()

    # Backend connection

    health = api_client.check_health()

    backend_available = (
        health["http_status"] == 200
        and health["payload"].get("status") == "healthy"
    )

    database_available = False

    if backend_available:

        st.success("Backend connected")

        readiness = api_client.check_readiness()

        database_available = (
            readiness["http_status"] == 200
        )

        if database_available:
            st.success("Database connected")
        else:
            st.warning("Database unavailable")

    else:

        st.error("Backend disconnected")

    system_ready = (
        backend_available and database_available
    )

    if st.button(
        "Refresh Connection",
        use_container_width=True
    ):
        st.rerun()

    st.divider()

    # ==========================================
    # SYSTEM METADATA
    # ==========================================

    if backend_available:

        metadata_response = api_client.get_metadata()

        metadata = metadata_response["payload"]

        database = metadata.get("database", {})
        business = metadata.get("business", {})

        col1, col2 = st.columns(2)

        col1.metric(
            "Tables",
            database.get("total_tables", "—")
        )

        col2.metric(
            "Metrics",
            business.get("total_metrics", "—")
        )

        with st.expander("Available Metrics"):

            for metric in business.get("metrics", []):

                st.write(format_label(metric))

        with st.expander("Database Tables"):

            for table in database.get("tables", []):

                st.write(table)

    st.divider()

    # ==========================================
    # SAMPLE QUESTIONS
    # ==========================================

    st.subheader("Try asking")

    for index, question in enumerate(SAMPLE_QUESTIONS):

        if st.button(
            question,
            key=f"sample_{index}",
            use_container_width=True,
            disabled=not system_ready
        ):

            st.session_state.selected_question = question

    st.divider()

    # ==========================================
    # LLM USAGE
    # ==========================================

    if backend_available:

        usage_response = api_client.get_usage()

        usage = usage_response["payload"].get(
            "usage", {}
        )

        st.subheader("LLM Usage")

        col1, col2 = st.columns(2)

        col1.metric(
            "Requests",
            usage.get("total_requests", 0)
        )

        col2.metric(
            "Tokens",
            f"{usage.get('total_tokens', 0):,}"
        )

        st.caption("Current backend process usage")

    st.divider()

    # ==========================================
    # CLEAR CONVERSATION
    # ==========================================

    if st.button(
        "🗑️ Clear Conversation",
        use_container_width=True
    ):

        st.session_state.messages = []

        st.session_state.selected_question = None

        st.rerun()

    st.caption(
        "Gemini • LangGraph • FastAPI • MySQL"
    )


# ==========================================
# MAIN HEADER
# ==========================================

st.title("E-commerce AI Analyst")

st.markdown(
    "Ask questions about your e-commerce data "
    "and receive AI-powered analytical insights."
)

st.caption(
    "Natural Language → SQL → Data → Insights"
)

st.divider()


# ==========================================
# RESPONSE RENDERER
# ==========================================

def render_response(response, message_id):

    payload = response.get("payload", {})

    status = payload.get("status", "error")

    # ==========================================
    # CLARIFICATION
    # ==========================================

    if status == "clarification":

        st.warning(
            payload.get("clarification_question")
            or payload.get("message")
            or "Please provide more information."
        )

        st.caption(
            "Submit your complete clarified question."
        )

        return

    # ==========================================
    # ERROR HANDLING
    # ==========================================

    if status != "success":

        error = payload.get("error") or {}

        st.error(
            error.get("message")
            or payload.get("message")
            or "Unable to process the question."
        )

        if error.get("error_code"):

            st.caption(
                f"Error code: {error['error_code']}"
            )

        if payload.get("request_id"):

            st.caption(
                f"Request ID: {payload['request_id']}"
            )

        return

    # ==========================================
    # AI-GENERATED ANSWER
    # ==========================================

    st.markdown(
        payload.get("answer")
        or payload.get("message")
        or "Analysis completed."
    )

    # ==========================================
    # DATA AND VISUALIZATION
    # ==========================================

    data = payload.get("data")

    chart = payload.get("chart") or {}

    df = create_dataframe(data)

    if not df.empty:

        render_visualization(
            df,
            chart,
            message_id
        )

    # ==========================================
    # KEY INSIGHTS
    # ==========================================

    insights = payload.get("insights", [])

    if insights:

        st.markdown("**Key Insights**")

        for insight in insights:

            st.markdown(f"- {insight}")

    # ==========================================
    # RESULT TABLE AND CSV DOWNLOAD
    # ==========================================

    if not df.empty:

        with st.expander(
            f"View Data ({len(df):,} rows)"
        ):

            st.dataframe(
                df,
                use_container_width=True,
                hide_index=True
            )

            # Protect CSV exports against spreadsheet
            # formula injection in text cells.

            export_df = df.copy()

            def safe_csv_value(value):

                if isinstance(value, str):

                    if value.lstrip().startswith(
                        ("=", "+", "-", "@")
                    ):

                        return "'" + value

                return value

            for column in export_df.columns:

                export_df[column] = export_df[column].map(
                    safe_csv_value
                )

            csv = export_df.to_csv(
                index=False
            ).encode("utf-8-sig")

            st.download_button(
                label="Download CSV",
                data=csv,
                file_name="analytics_results.csv",
                mime="text/csv",
                key=f"download_{message_id}"
            )

    elif data is not None:

        st.info("No matching records found.")

    # ==========================================
    # GENERATED SQL
    # ==========================================

    if payload.get("sql"):

        with st.expander("View Generated SQL"):

            st.code(
                payload["sql"],
                language="sql"
            )

    # ==========================================
    # WARNINGS AND LIMITATIONS
    # ==========================================

    warnings = payload.get("warnings", [])

    limitations = payload.get("limitations", [])

    if warnings or limitations:

        with st.expander("Warnings and Limitations"):

            for warning in warnings:

                st.warning(warning)

            for limitation in limitations:

                st.info(limitation)

    # ==========================================
    # PERFORMANCE METRICS
    # ==========================================

    performance = payload.get("performance", {})

    usage = payload.get("usage", {})

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Response Time",
        f"{performance.get('total_seconds', 0):.2f}s"
    )

    col2.metric(
        "LLM Calls",
        usage.get("total_requests", 0)
    )

    col3.metric(
        "Tokens",
        f"{usage.get('total_tokens', 0):,}"
    )

    # ==========================================
    # INDIVIDUAL AGENT PERFORMANCE
    # ==========================================

    with st.expander("Agent Performance"):

        stages = {
            "Planner": "planning_seconds",
            "SQL Writer": "sql_generation_seconds",
            "SQL Validator": "sql_validation_seconds",
            "SQL Executor": "sql_execution_seconds",
            "Explainer": "explanation_seconds"
        }

        for stage, field in stages.items():

            st.write(
                f"{stage}: "
                f"{performance.get(field, 0):.3f}s"
            )

        st.caption(
            f"Request ID: "
            f"{payload.get('request_id', 'N/A')}"
        )


# ==========================================
# WELCOME SCREEN
# ==========================================

if not st.session_state.messages:

    st.info(
        "Welcome! Ask an analytical question "
        "or select an example from the sidebar."
    )

    col1, col2, col3 = st.columns(3)

    col1.metric("Database Tables", "10")

    col2.metric("Business Metrics", "20")

    col3.metric("AI Agents", "6")

    with st.expander("How it works"):

        st.markdown("""
        1. **Planner Agent** understands your question.
        2. **SQL Writer Agent** generates a MySQL query.
        3. **SQL Validator Agent** validates the query.
        4. **SQL Correction Agent** fixes eligible errors.
        5. **SQL Executor Agent** retrieves database results.
        6. **Explainer Agent** generates business insights.
        """)


# ==========================================
# CHAT HISTORY
# ==========================================

for index, message in enumerate(
    st.session_state.messages
):

    with st.chat_message(message["role"]):

        if message["role"] == "user":

            st.markdown(message["content"])

        else:

            render_response(
                message["response"],
                index
            )


# ==========================================
# USER QUESTION INPUT
# ==========================================

typed_question = st.chat_input(
    "Ask a question about your e-commerce data...",
    disabled=not system_ready,
    max_chars=2000
)

question = (
    typed_question
    or st.session_state.selected_question
)

st.session_state.selected_question = None


# ==========================================
# PROCESS USER QUESTION
# ==========================================

if question and system_ready:

    question = question.strip()

    if question:

        st.session_state.messages.append({
            "role": "user",
            "content": question
        })

        with st.chat_message("user"):

            st.markdown(question)

        with st.chat_message("assistant"):

            with st.spinner(
                "AI agents are analyzing your question..."
            ):

                response = api_client.ask_question(
                    question
                )

            st.session_state.messages.append({
                "role": "assistant",
                "response": response
            })

        st.rerun()