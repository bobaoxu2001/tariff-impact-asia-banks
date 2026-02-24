"""
Generate a 3-page PDF report using ReportLab.
"""

import os
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm, cm
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle,
    PageBreak,
)
from reportlab.lib import colors

REPORT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "report")
FIG_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "output", "figures")
os.makedirs(REPORT_DIR, exist_ok=True)

HSBC_RED = HexColor("#DB0011")
DARK = HexColor("#1A1A2E")
GREY = HexColor("#6C757D")


def build_styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        "ReportTitle", parent=styles["Title"],
        fontSize=18, leading=22, textColor=DARK,
        spaceAfter=2 * mm, alignment=TA_CENTER, fontName="Helvetica-Bold",
    ))
    styles.add(ParagraphStyle(
        "Subtitle", parent=styles["Normal"],
        fontSize=10, leading=12, textColor=GREY,
        spaceAfter=4 * mm, alignment=TA_CENTER, fontName="Helvetica",
    ))
    styles.add(ParagraphStyle(
        "SectionHead", parent=styles["Heading2"],
        fontSize=11, leading=13, textColor=HSBC_RED,
        spaceBefore=3 * mm, spaceAfter=1.5 * mm, fontName="Helvetica-Bold",
    ))
    styles.add(ParagraphStyle(
        "BodyText2", parent=styles["Normal"],
        fontSize=8.5, leading=11.5, alignment=TA_JUSTIFY, fontName="Helvetica",
        spaceAfter=1.5 * mm,
    ))
    styles.add(ParagraphStyle(
        "Caption", parent=styles["Normal"],
        fontSize=7, leading=9, textColor=GREY,
        alignment=TA_CENTER, spaceAfter=1.5 * mm, fontName="Helvetica-Oblique",
    ))
    styles.add(ParagraphStyle(
        "Footer", parent=styles["Normal"],
        fontSize=7.5, leading=10, textColor=GREY,
        alignment=TA_CENTER, fontName="Helvetica",
    ))
    return styles


def _img(name, width_cm=16, ratio=0.30):
    path = os.path.join(FIG_DIR, name)
    if not os.path.exists(path):
        return None
    return Image(path, width=width_cm * cm, height=width_cm * cm * ratio)


def generate_report(results: dict):
    styles = build_styles()
    pdf_path = os.path.join(REPORT_DIR, "Tariff_Impact_Asia_Banks_Report.pdf")
    doc = SimpleDocTemplate(
        pdf_path, pagesize=A4,
        leftMargin=1.8 * cm, rightMargin=1.8 * cm,
        topMargin=1.5 * cm, bottomMargin=1.5 * cm,
    )

    story = []

    # ======================== PAGE 1 ========================
    story.append(Paragraph(
        "Trump Tariff Escalation: Differential Impact<br/>on Asia-Exposed vs US Domestic Banks",
        styles["ReportTitle"]
    ))
    story.append(Paragraph(
        "An event-study analysis of stock returns, volatility, and trading volume  |  "
        "Ao Xu  |  February 2026",
        styles["Subtitle"]
    ))

    story.append(Paragraph("<b>1. Executive Summary</b>", styles["SectionHead"]))
    story.append(Paragraph(
        "The 2025–2026 Trump tariff cycle—from a 10% baseline to 145% on China, 90-day pauses, "
        "and a landmark Supreme Court ruling—created significant divergence in how global banking "
        "stocks responded. This report examines the differential impact on <b>Asia-exposed banks</b> "
        "(HSBC, Standard Chartered, DBS) versus <b>US domestic banks</b> (JPMorgan, BofA, Wells Fargo, "
        "Citigroup) using market-model abnormal returns, rolling volatility, and volume analysis.",
        styles["BodyText2"]
    ))
    story.append(Paragraph(
        "<b>Key findings:</b> (1) Asia-exposed banks showed directionally larger negative abnormal returns "
        "on escalation events (Liberation Day: -3.3% vs -1.7% for US peers), though not statistically "
        "significant at 5% given small sample sizes; (2) The 90-day pause (excluding China) produced the "
        "most striking differential—Asia banks rallied +2.7% while US banks declined -0.6%; "
        "(3) Both groups saw volatility spikes to 50–60% annualized in April–May 2025.",
        styles["BodyText2"]
    ))

    story.append(Paragraph("<b>2. Data &amp; Methodology</b>", styles["SectionHead"]))
    story.append(Paragraph(
        "Daily OHLCV data was sourced via <b>yfinance API</b> for Jan 2025 – Feb 2026, covering 10 securities "
        "across two groups plus 3 benchmarks (S&amp;P 500, XLF, Hang Seng). Data was persisted in "
        "<b>SQLite</b> for reproducible SQL-based querying. Abnormal returns were computed using a market "
        "model (OLS regression over a 60-day estimation window). Statistical significance tested via "
        "Welch's t-test. Six key tariff events were identified as event anchors.",
        styles["BodyText2"]
    ))

    img1 = _img("fig1_normalized_prices.png", width_cm=17, ratio=0.28)
    if img1:
        story.append(img1)
        story.append(Paragraph(
            "Figure 1: Normalized stock prices (base=100, Jan 2025). Dashed lines = tariff events. "
            "Standard Chartered and HSBC outperformed DBS; Citigroup led US banks.",
            styles["Caption"]
        ))

    # ======================== PAGE 2 ========================
    story.append(PageBreak())
    story.append(Paragraph("<b>3. Event Study: Cumulative Abnormal Returns</b>", styles["SectionHead"]))
    story.append(Paragraph(
        "CARs were computed in a [-5, +10] trading-day window around each event. The Liberation Day "
        "event (April 2) shows Asia-exposed banks accumulating CARs exceeding <b>-20%</b>, substantially "
        "larger than <b>-7%</b> for US banks. The 90-day pause (April 10, excluding China) is particularly "
        "revealing: Asia banks rallied while US banks saw continued pressure—consistent with the pause "
        "not covering China-linked trade flows.",
        styles["BodyText2"]
    ))

    img2 = _img("fig2_car_comparison.png", width_cm=17, ratio=0.24)
    if img2:
        story.append(img2)
        story.append(Paragraph(
            "Figure 2: Cumulative Abnormal Returns around three key events. Shaded = 95% CI.",
            styles["Caption"]
        ))

    diff = results.get("diff_tests")
    if diff is not None and not diff.empty:
        header = ["Event", "Asia AR(%)", "US AR(%)", "Diff(%)", "t-stat", "p-val"]
        data = [header]
        for _, row in diff.iterrows():
            short_event = row["Event"][:28] + "..." if len(row["Event"]) > 28 else row["Event"]
            sig = " ***" if row["Significant_5pct"] else ""
            data.append([
                short_event,
                f"{row['Asia_Mean_AR'] * 100:.2f}",
                f"{row['US_Mean_AR'] * 100:.2f}",
                f"{row['Diff'] * 100:.2f}{sig}",
                f"{row['t_stat']:.2f}",
                f"{row['p_value']:.3f}",
            ])
        t = Table(data, colWidths=[4.2 * cm, 2 * cm, 2 * cm, 2 * cm, 1.6 * cm, 1.6 * cm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), HSBC_RED),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 7),
            ("ALIGN", (1, 0), (-1, -1), "CENTER"),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, HexColor("#F8F9FA")]),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ]))
        story.append(t)
        story.append(Paragraph(
            "Table 1: Welch's t-test results (day 0 to +3). The 90-day pause approaches significance "
            "(p=0.106). *** = p&lt;0.05.",
            styles["Caption"]
        ))

    story.append(Paragraph("<b>4. Volatility &amp; Volume Dynamics</b>", styles["SectionHead"]))
    story.append(Paragraph(
        "Rolling 20-day annualized volatility spiked to 50–60% for both groups during April–May 2025—"
        "roughly 3× baseline levels. Notably, US domestic banks matched or exceeded Asia-exposed peers "
        "in peak volatility, suggesting tariff uncertainty was priced as a <b>systemic macro risk</b> "
        "rather than purely Asia-corridor risk. Normalized trading volume (vs 60-day MA) showed "
        "pronounced spikes for both groups, with Asia-exposed banks seeing larger volume surges around "
        "the April 2 and April 9 events. Full volatility and volume charts are available in the "
        "GitHub repository.",
        styles["BodyText2"]
    ))

    img5 = _img("fig5_event_bar.png", width_cm=17, ratio=0.27)
    if img5:
        story.append(img5)
        story.append(Paragraph(
            "Figure 3: Mean abnormal returns on event days by group. The 90-day pause (excl. China) "
            "shows the clearest divergence between Asia-exposed and US domestic banks.",
            styles["Caption"]
        ))

    # ======================== PAGE 3 ========================
    story.append(PageBreak())
    story.append(Paragraph("<b>5. Conclusions &amp; Implications for HSBC</b>", styles["SectionHead"]))
    story.append(Paragraph(
        "This analysis reveals a nuanced picture: tariff events created directionally larger abnormal "
        "return impacts for Asia-exposed banks, but the volatility response was systemic. The most "
        "actionable finding is the <b>differential response to selective policy actions</b>—the 90-day "
        "pause excluding China produced a clear divergence (+2.7% vs -0.6%), demonstrating that "
        "granularity in trade policy directly translates to granularity in market risk.",
        styles["BodyText2"]
    ))
    story.append(Paragraph(
        "For HSBC—which increased credit loss provisions by $200M in Q1 2025 and flagged potential "
        "$500M additional losses under adverse scenarios—rapid identification of which tariff events "
        "carry corridor-specific vs systemic risk is operationally critical. The February 2026 Supreme "
        "Court ruling invalidating IEEPA tariff authority represents a structural policy shift that "
        "warrants monitoring for potential re-escalation under alternative legal frameworks.",
        styles["BodyText2"]
    ))

    story.append(Paragraph(
        "<b>Implications for data practitioners:</b>",
        styles["SectionHead"]
    ))
    story.append(Paragraph(
        "<b>(1) Automated event classification:</b> NLP pipelines on policy announcements could tag "
        "events as corridor-specific vs blanket tariffs, enabling faster risk triage and differentiated "
        "response protocols across HSBC's geographic business units.",
        styles["BodyText2"]
    ))
    story.append(Paragraph(
        "<b>(2) Real-time monitoring dashboards:</b> Volume and volatility monitoring stratified by "
        "geographic exposure group would give risk committees early warning signals when tariff events "
        "disproportionately impact Asia-corridor revenues.",
        styles["BodyText2"]
    ))
    story.append(Paragraph(
        "<b>(3) Richer data integration:</b> The lack of statistical significance with N=7 stocks "
        "underscores the need for granular data sources—CDS spreads, trade finance volumes, FX corridor "
        "flows, and credit card transaction data—to build robust, production-grade event-impact models.",
        styles["BodyText2"]
    ))

    img3 = _img("fig3_volatility.png", width_cm=17, ratio=0.24)
    if img3:
        story.append(img3)
        story.append(Paragraph(
            "Figure 4: 20-day rolling annualized volatility. Both groups spiked 3× during "
            "April–May 2025 escalation; US domestic banks matched Asia-exposed peers at peak.",
            styles["Caption"]
        ))

    story.append(Paragraph("<b>6. Technical Stack &amp; Reproducibility</b>", styles["SectionHead"]))
    story.append(Paragraph(
        "<b>Tools:</b> Python (pandas, numpy, scipy, matplotlib, seaborn), SQL (SQLite), yfinance API. "
        "<b>Method:</b> Market-model event study, Welch's t-test, rolling volatility, normalized volume "
        "analysis. <b>Reproducibility:</b> Full source code, data pipeline, and all 5 charts available "
        "at the GitHub repository. <b>Run:</b> <font face='Courier'>python main.py</font> fetches live "
        "data and regenerates all outputs.",
        styles["BodyText2"]
    ))

    story.append(Spacer(1, 3 * mm))
    story.append(Paragraph(
        "— Ao Xu  |  GitHub: github.com/[your-username]/tariff-impact-asia-banks  |  February 2026 —",
        styles["Footer"]
    ))

    doc.build(story)
    print(f"\n  Report saved to {pdf_path}")
    return pdf_path
