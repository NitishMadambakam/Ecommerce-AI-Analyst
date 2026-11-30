import pandas as pd
import plotly.express as px
import streamlit as st


# ==========================================
# DATAFRAME CONVERSION
# ==========================================

def create_dataframe(data):

    if not data:
        return pd.DataFrame()

    return pd.DataFrame(
        data.get("rows", []),
        columns=data.get("columns") or None
    )


# ==========================================
# KPI FORMATTING
# ==========================================

def format_kpi(value):

    if value is None:
        return "N/A"

    try:

        number = float(value)

        if number.is_integer():
            return f"{int(number):,}"

        return f"{number:,.2f}"

    except (ValueError, TypeError, OverflowError):

        return str(value)


# ==========================================
# COLUMN LABEL FORMATTING
# ==========================================

def format_label(column):

    return str(column).replace("_", " ").title()


# ==========================================
# VISUALIZATION RENDERER
# ==========================================

def render_visualization(df, chart, key):

    if df.empty:
        return

    chart_type = chart.get("chart_type", "table")

    title = (
        chart.get("chart_title")
        or "Analysis Results"
    )

    x_axis = chart.get("x_axis")
    y_axis = chart.get("y_axis")

    # ==========================================
    # KPI CARDS
    # ==========================================

    if chart_type == "kpi":

        if len(df) == 1:

            columns = st.columns(
                min(len(df.columns), 4)
            )

            for index, column in enumerate(df.columns):

                with columns[index % len(columns)]:

                    st.metric(
                        label=format_label(column),
                        value=format_kpi(
                            df.iloc[0][column]
                        )
                    )

        return

    # ==========================================
    # TABLE OR NO CHART
    # ==========================================

    if chart_type in ("table", "none"):
        return

    # ==========================================
    # VALIDATE CHART AXES
    # ==========================================

    if (
        x_axis not in df.columns
        or y_axis not in df.columns
    ):

        return

    chart_df = df.copy()

    chart_df[y_axis] = pd.to_numeric(
        chart_df[y_axis],
        errors="coerce"
    )

    chart_df = chart_df.dropna(
        subset=[x_axis, y_axis]
    )

    if chart_df.empty:
        return

    labels = {
        x_axis: format_label(x_axis),
        y_axis: format_label(y_axis)
    }

    # ==========================================
    # GENERATE CHART
    # ==========================================

    try:

        if chart_type == "bar":

            fig = px.bar(
                chart_df,
                x=x_axis,
                y=y_axis,
                title=title,
                labels=labels,
                text_auto=".3s"
            )

        elif chart_type == "line":

            chart_df = chart_df.sort_values(x_axis)

            fig = px.line(
                chart_df,
                x=x_axis,
                y=y_axis,
                title=title,
                labels=labels,
                markers=True
            )

        elif chart_type == "pie":

            if (
                (chart_df[y_axis] < 0).any()
                or chart_df[y_axis].sum() <= 0
            ):

                return

            fig = px.pie(
                chart_df,
                names=x_axis,
                values=y_axis,
                title=title,
                hole=0.4
            )

        elif chart_type == "scatter":

            chart_df[x_axis] = pd.to_numeric(
                chart_df[x_axis],
                errors="coerce"
            )

            chart_df = chart_df.dropna(
                subset=[x_axis]
            )

            if chart_df.empty:
                return

            fig = px.scatter(
                chart_df,
                x=x_axis,
                y=y_axis,
                title=title,
                labels=labels
            )

        else:

            return

        # ==========================================
        # CHART STYLING
        # ==========================================

        fig.update_layout(
            template="plotly_white",
            height=420,
            margin=dict(
                l=20,
                r=20,
                t=60,
                b=20
            ),
            hovermode="closest"
        )

        st.plotly_chart(
            fig,
            use_container_width=True,
            key=f"chart_{key}"
        )

    except Exception:

        st.info(
            "Chart unavailable. "
            "Please refer to the result table."
        )