import os
import requests
import pandas as pd
from dash import Dash, dash_table, dcc, html, Input, Output
import plotly.express as px

API_BASE_URL = os.getenv("BACKEND_API_BASE_URL") 
WAREHOUSE_API_BASE_URL = f"{API_BASE_URL}/warehouse"

app = Dash(__name__)
server = app.server


def fetch_json(path):
    r = requests.get(f"{WAREHOUSE_API_BASE_URL}{path}", timeout=20)
    r.raise_for_status()
    return r.json()


def load_campaigns():
    return pd.DataFrame(fetch_json("/campaigns"))


def load_performance():
    return pd.DataFrame(fetch_json("/campaign-performance"))


def load_contacts():
    return pd.DataFrame(fetch_json("/contacts"))


def load_customer_metrics():
    return pd.DataFrame(fetch_json("/customer-metrics"))


app.layout = html.Div(
    [
        html.H2("Dashboard"),
        dcc.Tabs(
            [
                dcc.Tab(
                    label="Campaign Performance",
                    children=[
                        html.Div(
                            [
                                dcc.Dropdown(
                                    id="campaign-dropdown",
                                    placeholder="Filter by campaign",
                                ),
                                dcc.Dropdown(
                                    id="channel-dropdown",
                                    placeholder="Filter by channel",
                                ),
                            ]
                        ),
                        html.Div(id="campaign-kpis"),
                        dcc.Graph(id="campaign-revenue-chart"),
                        dcc.Graph(id="campaign-clicks-chart"),
                    ],
                ),
                dcc.Tab(
                    label="Customer Engagement",
                    children=[
                        dcc.Graph(id="ltv-churn-scatter"),
                        dcc.Graph(id="segment-donut"),
                        dash_table.DataTable(
                            id="customer-metrics-table",
                            columns=[
                                {"name": "Customer Key", "id": "customer_key"},
                                {"name": "Segment", "id": "segment"},
                                {"name": "LTV (USD)", "id": "lifetime_value_usd", "type": "numeric"},
                                {"name": "Purchase Freq", "id": "purchase_frequency", "type": "numeric"},
                                {"name": "Days Since Last Purchase", "id": "days_since_last_purchase", "type": "numeric"},
                                {"name": "Avg Order Value (USD)", "id": "avg_order_value_usd", "type": "numeric"},
                                {"name": "Email Engagement", "id": "email_engagement_score", "type": "numeric"},
                                {"name": "Churn Risk", "id": "churn_risk_score", "type": "numeric"},
                                {"name": "Predicted Next Purchase (Days)", "id": "predicted_next_purchase_days", "type": "numeric"},
                            ],
                            page_size=10,
                            style_table={"overflowX": "auto"},
                        ),
                    ],
                ),
                
                dcc.Tab(
                    label="Email List Health",
                    children=[
                        dcc.Graph(id="email-health-chart"),
                        dcc.Graph(id="email-list-table"),
                    ],
                ),
            ]
        ),
    ]
)

@app.callback(
    Output("campaign-dropdown", "options"),
    Output("channel-dropdown", "options"),
    Input("campaign-dropdown", "id"),
)
def init_filters(_):
    campaigns = load_campaigns()
    if campaigns.empty:
        return [], []
    return (
        [{"label": c, "value": c} for c in sorted(campaigns["campaign_name"].dropna().unique())],
        [{"label": c, "value": c} for c in sorted(campaigns["channel"].dropna().unique())],
    )

@app.callback(
    Output("campaign-revenue-chart", "figure"),
    Output("campaign-clicks-chart", "figure"),
    Output("campaign-kpis", "children"),
    Input("campaign-dropdown", "value"),
    Input("channel-dropdown", "value"),
)
def update_campaign_dashboard(campaign_name, channel):
    print("update_campaign_dashboard")
    perf = load_performance()
    campaigns = load_campaigns()
    try:
        for data in [perf, campaigns]:
            print("printing campaigns")
            import yaml
            print(
                yaml.safe_dump(data.to_dict(orient="records"),
                sort_keys=False, default_flow_style=False)
            )
    except Exception as e:
        print(f"error: {e}")

    if perf.empty:
        return {}, {}, "No data"

    df = perf.copy()

    # Convert numeric columns
    df["impressions"] = pd.to_numeric(df["impressions"], errors="coerce")
    df["clicks"] = pd.to_numeric(df["clicks"], errors="coerce")
    df["conversions"] = pd.to_numeric(df["conversions"], errors="coerce")
    df["revenue_usd"] = pd.to_numeric(df["revenue_usd"], errors="coerce")

    # Convert YYYYMMDD to datetime
    df["start_date"] = pd.to_datetime(
        df["start_date_key"].astype(str), format="%Y%m%d", errors="coerce"
    )

    if campaign_name or channel:
        merged = df.merge(
            campaigns[["campaign_key", "campaign_name", "channel"]],
            on="campaign_key",
            how="left"
        )
        if campaign_name:
            merged = merged[merged["campaign_name"] == campaign_name]
        if channel:
            merged = merged[merged["channel"] == channel]
    else:
        merged = df

    # Drop invalid dates before grouping
    merged = merged.dropna(subset=["start_date"])

    revenue_df = (
        merged.groupby("start_date", as_index=False)["revenue_usd"]
        .sum()
        .sort_values("start_date")
    )
    clicks_df = (
        merged.groupby("start_date", as_index=False)["clicks"]
        .sum()
        .sort_values("start_date")
    )

    rev_fig = px.line(revenue_df, x="start_date", y="revenue_usd", title="Revenue Over Time")
    clk_fig = px.bar(clicks_df, x="start_date", y="clicks", title="Clicks Over Time")

    rev_fig.update_xaxes(title_text="Date", tickformat="%Y-%m-%d")
    clk_fig.update_xaxes(title_text="Date", tickformat="%Y-%m-%d")

    kpis = html.Div(
        [
            html.P(
                f"Impressions: {int(merged['impressions'].sum())}"
                f" / Clicks: {int(merged['clicks'].sum())}"
                f" / Conversions: {int(merged['conversions'].sum())}"
                f" / Revenue: ${merged['revenue_usd'].sum():,.2f}"
            ),
        ]
    )

    return rev_fig, clk_fig, kpis


@app.callback(
    Output("ltv-churn-scatter", "figure"),
    Output("segment-donut", "figure"),
    Output("customer-metrics-table", "data"),
    Input("ltv-churn-scatter", "id"),
)
def update_customer_dashboard(_):
    metrics = load_customer_metrics()
    if metrics.empty:
        return {}, {}

    scatter = px.scatter(
        metrics,
        x="lifetime_value_usd",
        y="churn_risk_score",
        color="segment",
        title="LTV vs Churn Risk",
    )
    donut = px.pie(
        metrics,
        names="segment",
        title="Customer Segments",
    )
    return scatter, donut, metrics.to_dict("records")


@app.callback(
    Output("email-health-chart", "figure"),
    Output("email-list-table", "figure"),
    Input("email-health-chart", "id"),
)
def update_email_dashboard(_):
    contacts = load_contacts()
    if contacts.empty:
        return {}, {}

    subscribed = contacts.groupby("is_subscribed", as_index=False).size()
    health_fig = px.bar(subscribed, x="is_subscribed", y="size", title="Subscription Status")

    table_fig = px.bar(
        contacts.groupby("email_address", as_index=False).size().head(20),
        x="email_address",
        y="size",
        title="Top Email Rows",
    )
    return health_fig, table_fig


if __name__ == "__main__":
    app.run(
        debug=True,
        host="0.0.0.0",
        port=8050,
        dev_tools_hot_reload=True
    )
