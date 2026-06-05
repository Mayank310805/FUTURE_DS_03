from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "outputs"


def ensure_dirs() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    OUTPUT_DIR.mkdir(exist_ok=True)


def create_funnel_data(rows: int = 120, seed: int = 126) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    months = pd.date_range("2025-01-01", "2025-12-01", freq="MS")
    channels = ["Organic Search", "Paid Search", "Social Media", "Email", "Referral"]
    campaigns = ["Awareness", "Lead Magnet", "Webinar", "Free Trial", "Retargeting"]

    channel_quality = {
        "Organic Search": 0.095,
        "Paid Search": 0.075,
        "Social Media": 0.052,
        "Email": 0.118,
        "Referral": 0.132,
    }
    traffic_scale = {
        "Organic Search": 8500,
        "Paid Search": 7200,
        "Social Media": 9800,
        "Email": 4200,
        "Referral": 3100,
    }

    records = []
    for month in months:
        for channel in channels:
            for campaign in rng.choice(campaigns, size=2, replace=False):
                visitors = int(rng.normal(traffic_scale[channel], traffic_scale[channel] * 0.18))
                visitors = max(visitors, 700)
                lead_rate = max(rng.normal(channel_quality[channel], 0.015), 0.015)
                mql_rate = max(rng.normal(0.43 if campaign in ["Webinar", "Free Trial"] else 0.34, 0.06), 0.08)
                opportunity_rate = max(rng.normal(0.36 if channel in ["Email", "Referral"] else 0.27, 0.05), 0.06)
                customer_rate = max(rng.normal(0.33 if campaign == "Free Trial" else 0.24, 0.05), 0.04)

                leads = int(visitors * lead_rate)
                mqls = int(leads * mql_rate)
                opportunities = int(mqls * opportunity_rate)
                customers = int(opportunities * customer_rate)
                spend = round(visitors * rng.uniform(0.08, 0.85), 2)
                revenue = round(customers * rng.normal(680, 120), 2)

                records.append(
                    {
                        "month": month,
                        "channel": channel,
                        "campaign": campaign,
                        "visitors": visitors,
                        "leads": leads,
                        "mqls": mqls,
                        "opportunities": opportunities,
                        "customers": customers,
                        "spend": spend,
                        "revenue": revenue,
                    }
                )

    return pd.DataFrame(records)


def analyze_funnel(df: pd.DataFrame) -> dict[str, pd.DataFrame | pd.Series | float]:
    stages = ["visitors", "leads", "mqls", "opportunities", "customers"]
    total_funnel = df[stages].sum()
    stage_conversion = pd.Series(
        {
            "visitor_to_lead": total_funnel["leads"] / total_funnel["visitors"],
            "lead_to_mql": total_funnel["mqls"] / total_funnel["leads"],
            "mql_to_opportunity": total_funnel["opportunities"] / total_funnel["mqls"],
            "opportunity_to_customer": total_funnel["customers"] / total_funnel["opportunities"],
            "visitor_to_customer": total_funnel["customers"] / total_funnel["visitors"],
        }
    )
    dropoffs = 1 - stage_conversion[["visitor_to_lead", "lead_to_mql", "mql_to_opportunity", "opportunity_to_customer"]]
    channel = df.groupby("channel").agg(
        visitors=("visitors", "sum"),
        leads=("leads", "sum"),
        customers=("customers", "sum"),
        spend=("spend", "sum"),
        revenue=("revenue", "sum"),
    )
    channel["visitor_to_customer"] = channel["customers"] / channel["visitors"]
    channel["cost_per_customer"] = channel["spend"] / channel["customers"].replace(0, np.nan)
    channel["roi"] = (channel["revenue"] - channel["spend"]) / channel["spend"]
    channel = channel.sort_values("visitor_to_customer", ascending=False)
    monthly = df.groupby("month")[["visitors", "leads", "customers", "revenue"]].sum()

    return {
        "total_funnel": total_funnel,
        "stage_conversion": stage_conversion,
        "dropoffs": dropoffs,
        "channel": channel,
        "monthly": monthly,
        "total_revenue": float(df["revenue"].sum()),
        "total_spend": float(df["spend"].sum()),
    }


def create_charts(results: dict[str, pd.DataFrame | pd.Series | float]) -> None:
    funnel = results["total_funnel"]
    fig, ax = plt.subplots(figsize=(10, 5))
    funnel.plot(kind="bar", ax=ax, color="#4c6f3d")
    ax.set_title("Marketing Funnel Volume by Stage")
    ax.set_ylabel("Count")
    ax.set_xlabel("")
    ax.tick_params(axis="x", rotation=25)
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "funnel_stage_volume.png", dpi=160)
    plt.close(fig)

    conversions = results["stage_conversion"]
    fig, ax = plt.subplots(figsize=(10, 5))
    conversions.plot(kind="bar", ax=ax, color="#a65133")
    ax.set_title("Conversion Rates by Funnel Step")
    ax.set_ylabel("Conversion Rate")
    ax.set_xlabel("")
    ax.tick_params(axis="x", rotation=25)
    ax.yaxis.set_major_formatter(PercentFormatter(1.0))
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "conversion_rates.png", dpi=160)
    plt.close(fig)

    channel = results["channel"]
    fig, ax = plt.subplots(figsize=(10, 5))
    channel["visitor_to_customer"].plot(kind="bar", ax=ax, color="#326b90")
    ax.set_title("Visitor-to-Customer Conversion by Channel")
    ax.set_ylabel("Conversion Rate")
    ax.set_xlabel("")
    ax.tick_params(axis="x", rotation=25)
    ax.yaxis.set_major_formatter(PercentFormatter(1.0))
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "channel_conversion.png", dpi=160)
    plt.close(fig)

    monthly = results["monthly"]
    fig, ax = plt.subplots(figsize=(11, 5))
    monthly["customers"].plot(ax=ax, marker="o", color="#2458a6")
    ax.set_title("Monthly Customer Acquisition")
    ax.set_ylabel("Customers")
    ax.set_xlabel("")
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "monthly_customers.png", dpi=160)
    plt.close(fig)


def write_report(results: dict[str, pd.DataFrame | pd.Series | float]) -> None:
    channel = results["channel"]
    conversions = results["stage_conversion"]
    dropoffs = results["dropoffs"]
    best_channel = channel.index[0]
    worst_drop = dropoffs.idxmax()
    roi_leader = channel["roi"].idxmax()

    report = f"""# Marketing Funnel & Conversion Performance Analysis

## Executive Summary

This report analyzes simulated marketing funnel data across traffic channels and campaigns to find conversion drop-offs, strongest channels, and growth opportunities.

## Key KPIs

- Total marketing spend: ${results["total_spend"]:,.0f}
- Total revenue: ${results["total_revenue"]:,.0f}
- Visitor-to-lead conversion: {conversions["visitor_to_lead"]:.1%}
- Lead-to-customer conversion: {(results["total_funnel"]["customers"] / results["total_funnel"]["leads"]):.1%}
- Visitor-to-customer conversion: {conversions["visitor_to_customer"]:.2%}
- Best converting channel: {best_channel}

## Main Insights

- The largest drop-off occurs at `{worst_drop}`, making it the highest-priority optimization point.
- {best_channel} converts visitors to customers at the strongest rate and should receive more qualified growth investment.
- {roi_leader} has the strongest ROI, which indicates efficient revenue generation relative to spend.
- Social traffic generates high visitor volume but lower conversion quality, so campaign targeting should be tightened.

## Recommendations

- Improve the weakest funnel stage with better landing pages, lead qualification, and clearer calls to action.
- Shift budget toward high-conversion and high-ROI channels instead of only high-traffic channels.
- Use retargeting for visitors who become leads but do not reach opportunity stage.
- Review campaign creative monthly using conversion rate, cost per customer, and ROI together.

## Output Files

- `data/marketing_funnel_data.csv`
- `outputs/funnel_stage_volume.png`
- `outputs/conversion_rates.png`
- `outputs/channel_conversion.png`
- `outputs/monthly_customers.png`
"""
    (OUTPUT_DIR / "marketing_funnel_report.md").write_text(report, encoding="utf-8")


def main() -> None:
    ensure_dirs()
    df = create_funnel_data()
    df.to_csv(DATA_DIR / "marketing_funnel_data.csv", index=False)
    results = analyze_funnel(df)
    create_charts(results)
    write_report(results)
    print("Task 3 complete: funnel dataset, charts, and report created.")


if __name__ == "__main__":
    main()
