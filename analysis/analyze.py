"""
analyze.py — Analysis, charts, and interactive dashboard.
Called after each pipeline run to generate fresh visuals.
"""
import os, json, logging, warnings
from collections import Counter

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import seaborn as sns
from scipy import stats

warnings.filterwarnings("ignore")
logger = logging.getLogger(__name__)

CHART_DIR  = os.path.join("outputs", "charts")
OUTPUT_DIR = "outputs"
os.makedirs(CHART_DIR,  exist_ok=True)

# Colour palette
BLUE   = "#2563EB"
GREEN  = "#22C55E"
RED    = "#EF4444"
YELLOW = "#F59E0B"
PURPLE = "#7C3AED"
COLORS = [BLUE, GREEN, RED, YELLOW, PURPLE,
          "#06B6D4","#F97316","#84CC16","#EC4899","#14B8A6"]

sns.set_theme(style="whitegrid", font_scale=1.05)


def _load_df(articles: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(articles)
    if df.empty:
        return df
    df["published_at"] = pd.to_datetime(df["published_at"], utc=True,
                                        errors="coerce")
    df["date"]         = df["published_at"].dt.date
    df["hour"]         = df["published_at"].dt.hour
    df["day_name"]     = df["published_at"].dt.day_name()
    df["sentiment_score"] = pd.to_numeric(
        df.get("sentiment_score", 0.5), errors="coerce").fillna(0.5)
    return df


def run_analysis(articles: list[dict]) -> dict:
    """Run full analysis, save 8 charts + HTML dashboard, return summary dict."""
    df = _load_df(articles)
    if df.empty:
        logger.warning("No articles to analyse.")
        return {}

    n = len(df)
    logger.info(f"\n  Analysing {n} articles…")

    # ── Chart 1: Articles by Category ────────────────────────────
    fig, ax = plt.subplots(figsize=(10, 5))
    cat_counts = df["category"].value_counts()
    bars = ax.bar(cat_counts.index, cat_counts.values,
                  color=COLORS[:len(cat_counts)], edgecolor="white", lw=1.2)
    ax.bar_label(bars, padding=3, fontsize=11, fontweight="bold")
    ax.set_title("Articles by Category", fontsize=13, fontweight="bold")
    ax.set_ylabel("Article Count")
    ax.set_xlabel("")
    plt.tight_layout()
    plt.savefig(f"{CHART_DIR}/01_articles_by_category.png", dpi=150)
    plt.close()

    # ── Chart 2: Sentiment Distribution ──────────────────────────
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    fig.suptitle("Sentiment Analysis", fontsize=13, fontweight="bold")

    if "sentiment_label" in df.columns:
        s_counts = df["sentiment_label"].value_counts()
        s_colors = {
            "positive": GREEN, "negative": RED, "neutral": YELLOW
        }
        axes[0].bar(s_counts.index,
                    s_counts.values,
                    color=[s_colors.get(l, BLUE) for l in s_counts.index],
                    edgecolor="white", lw=1.2)
        axes[0].bar_label(axes[0].containers[0], padding=3,
                          fontsize=11, fontweight="bold")
        axes[0].set_title("Sentiment Label Distribution")
        axes[0].set_ylabel("Articles")

    sns.histplot(df["sentiment_score"], bins=25, kde=True,
                 color=BLUE, ax=axes[1])
    axes[1].axvline(df["sentiment_score"].mean(), color=RED,
                    linestyle="--", lw=2,
                    label=f"Mean = {df['sentiment_score'].mean():.2f}")
    axes[1].set_title("Sentiment Score Distribution (0=negative, 1=positive)")
    axes[1].set_xlabel("Sentiment Score")
    axes[1].legend()
    plt.tight_layout()
    plt.savefig(f"{CHART_DIR}/02_sentiment_distribution.png", dpi=150)
    plt.close()

    # ── Chart 3: Sentiment by Category (box plot) ────────────────
    fig, ax = plt.subplots(figsize=(12, 6))
    cat_order = df.groupby("category")["sentiment_score"].median().sort_values().index
    sns.boxplot(data=df, x="category", y="sentiment_score",
                order=cat_order, palette="muted", ax=ax, width=0.45)
    ax.axhline(0.5, color="black", ls="--", lw=1.2, alpha=0.5,
               label="Neutral (0.5)")
    ax.set_title("Sentiment Score by Category",
                 fontsize=13, fontweight="bold")
    ax.set_xlabel("")
    ax.set_ylabel("Sentiment Score")
    ax.legend()
    plt.tight_layout()
    plt.savefig(f"{CHART_DIR}/03_sentiment_by_category.png", dpi=150)
    plt.close()

    # ── Chart 4: Top sources ─────────────────────────────────────
    top_sources = df["source_name"].value_counts().head(10)
    fig, ax = plt.subplots(figsize=(11, 6))
    bars = ax.barh(top_sources.index[::-1],
                   top_sources.values[::-1],
                   color=BLUE, edgecolor="white", lw=1.2)
    ax.bar_label(bars, padding=3, fontsize=10, fontweight="bold")
    ax.set_xlabel("Number of Articles")
    ax.set_title("Top 10 News Sources", fontsize=13, fontweight="bold")
    plt.tight_layout()
    plt.savefig(f"{CHART_DIR}/04_top_sources.png", dpi=150)
    plt.close()

    # ── Chart 5: Top entities ─────────────────────────────────────
    all_entities = []
    for row in df.get("entities", pd.Series(dtype=object)).dropna():
        if isinstance(row, list):
            all_entities.extend(row)
        elif isinstance(row, str):
            try:    all_entities.extend(json.loads(row))
            except: pass

    if all_entities:
        top_ent = pd.Series(Counter(all_entities)).nlargest(15)
        fig, ax = plt.subplots(figsize=(12, 6))
        bars = ax.barh(top_ent.index[::-1], top_ent.values[::-1],
                       color=PURPLE, edgecolor="white", lw=1.2)
        ax.bar_label(bars, padding=3, fontsize=10, fontweight="bold")
        ax.set_xlabel("Mentions")
        ax.set_title("Top 15 Named Entities (Companies / People / Places)",
                     fontsize=13, fontweight="bold")
        plt.tight_layout()
        plt.savefig(f"{CHART_DIR}/05_top_entities.png", dpi=150)
        plt.close()

    # ── Chart 6: Top topics ───────────────────────────────────────
    all_topics = []
    for row in df.get("topics", pd.Series(dtype=object)).dropna():
        if isinstance(row, list):
            all_topics.extend(row)
        elif isinstance(row, str):
            try:    all_topics.extend(json.loads(row))
            except: pass

    if all_topics:
        top_topics = pd.Series(Counter(all_topics)).nlargest(15)
        fig, ax = plt.subplots(figsize=(12, 6))
        bars = ax.barh(top_topics.index[::-1], top_topics.values[::-1],
                       color=GREEN, edgecolor="white", lw=1.2)
        ax.bar_label(bars, padding=3, fontsize=10, fontweight="bold")
        ax.set_xlabel("Frequency")
        ax.set_title("Top 15 Topics Extracted by LLM",
                     fontsize=13, fontweight="bold")
        plt.tight_layout()
        plt.savefig(f"{CHART_DIR}/06_top_topics.png", dpi=150)
        plt.close()

    # ── Chart 7: Sentiment trend over time ───────────────────────
    daily = (df.groupby("date")
               .agg(avg_sentiment=("sentiment_score","mean"),
                    article_count =("article_id","count"))
               .reset_index())
    daily["rolling_3d"] = daily["avg_sentiment"].rolling(3, min_periods=1).mean()

    if len(daily) > 1:
        fig, ax1 = plt.subplots(figsize=(13, 5))
        ax1.bar(daily["date"].astype(str), daily["article_count"],
                color="#BFDBFE", alpha=0.8, label="Articles/day")
        ax2 = ax1.twinx()
        ax2.plot(daily["date"].astype(str), daily["avg_sentiment"],
                 color=BLUE, lw=2, marker="o", ms=5, label="Avg Sentiment")
        ax2.plot(daily["date"].astype(str), daily["rolling_3d"],
                 color=RED, lw=2, ls="--", label="3-Day Rolling Avg")
        ax2.axhline(0.5, color="black", ls=":", lw=1, alpha=0.4)
        ax2.set_ylim(0, 1)
        ax2.set_ylabel("Avg Sentiment Score")
        ax1.set_ylabel("Articles per Day")
        ax1.set_title("Daily Sentiment Trend with Article Volume",
                      fontsize=13, fontweight="bold")
        plt.xticks(rotation=35, ha="right", fontsize=8)
        h1, l1 = ax1.get_legend_handles_labels()
        h2, l2 = ax2.get_legend_handles_labels()
        ax1.legend(h1+h2, l1+l2, loc="upper left", fontsize=9)
        plt.tight_layout()
        plt.savefig(f"{CHART_DIR}/07_sentiment_trend.png", dpi=150)
        plt.close()

    # ── Chart 8: Read time distribution ──────────────────────────
    if "read_time_min" in df.columns:
        fig, axes = plt.subplots(1, 2, figsize=(14, 5))
        fig.suptitle("Estimated Read Time Analysis",
                     fontsize=13, fontweight="bold")

        sns.histplot(df["read_time_min"], bins=15, kde=True,
                     color=YELLOW, ax=axes[0], edgecolor="white")
        axes[0].set_xlabel("Read Time (minutes)")
        axes[0].set_title("Read Time Distribution")

        read_by_cat = df.groupby("category")["read_time_min"].mean().sort_values()
        axes[1].barh(read_by_cat.index, read_by_cat.values,
                     color=YELLOW, edgecolor="white", lw=1.2)
        axes[1].set_xlabel("Avg Read Time (min)")
        axes[1].set_title("Avg Read Time by Category")
        plt.tight_layout()
        plt.savefig(f"{CHART_DIR}/08_read_time.png", dpi=150)
        plt.close()

    # ── Statistical tests ─────────────────────────────────────────
    cats = df["category"].unique()
    if len(cats) >= 2:
        groups     = [df[df["category"]==c]["sentiment_score"].dropna()
                      for c in cats if len(df[df["category"]==c]) > 1]
        f_stat, p_anova = stats.f_oneway(*groups) if len(groups) >= 2 else (None, None)
    else:
        f_stat, p_anova = None, None

    # ── Plotly interactive dashboard ──────────────────────────────
    _build_plotly_dashboard(df, top_ent if all_entities else pd.Series(),
                            top_topics if all_topics else pd.Series())

    # Summary
    summary = {
        "total_articles":    n,
        "categories":        dict(cat_counts),
        "avg_sentiment":     round(df["sentiment_score"].mean(), 3),
        "pct_positive":      round((df.get("sentiment_label","") == "positive").mean() * 100, 1),
        "pct_negative":      round((df.get("sentiment_label","") == "negative").mean() * 100, 1),
        "top_entity":        (all_entities[0] if all_entities else "—"),
        "top_topic":         (all_topics[0]   if all_topics   else "—"),
        "anova_p":           round(p_anova, 4) if p_anova else None,
    }
    return summary


def _build_plotly_dashboard(df, top_ent, top_topics):
    """Build 4-panel Plotly interactive dashboard."""
    try:
        import plotly.graph_objects as go
        from plotly.subplots import make_subplots
    except ImportError:
        logger.warning("plotly not installed — skipping dashboard")
        return

    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=(
            "Articles by Category",
            "Sentiment Score Distribution",
            "Top Entities",
            "Top Topics",
        ),
    )

    cat_counts = df["category"].value_counts()
    fig.add_trace(go.Bar(
        x=cat_counts.index, y=cat_counts.values,
        marker_color=COLORS[:len(cat_counts)],
        name="Categories", showlegend=False
    ), row=1, col=1)

    fig.add_trace(go.Histogram(
        x=df["sentiment_score"], nbinsx=25,
        marker_color=BLUE, name="Sentiment",
        showlegend=False
    ), row=1, col=2)

    if not top_ent.empty:
        top10e = top_ent.head(10)
        fig.add_trace(go.Bar(
            y=top10e.index[::-1], x=top10e.values[::-1],
            orientation="h", marker_color=PURPLE,
            name="Entities", showlegend=False
        ), row=2, col=1)

    if not top_topics.empty:
        top10t = top_topics.head(10)
        fig.add_trace(go.Bar(
            y=top10t.index[::-1], x=top10t.values[::-1],
            orientation="h", marker_color=GREEN,
            name="Topics", showlegend=False
        ), row=2, col=2)

    fig.update_layout(
        height=720,
        title_text="<b>AI News Intelligence Pipeline — Live Dashboard</b>"
                   " · Saiteja Chedadeepu",
        title_font_size=16,
        template="plotly_white",
        showlegend=False,
    )
    out = os.path.join(OUTPUT_DIR, "dashboard.html")
    fig.write_html(out)
    logger.info(f"  Dashboard → {out}  (open in browser)")
