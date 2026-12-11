"""PDF report generation (Week 8).

Two reports, both built with ReportLab:

    soil      readings, health score, diagnosis, SHAP explanation, trend history
    advisory  crop ranking, fertiliser quantities, application schedule, improvement

Both carry the same limitations the interface shows. A PDF outlives the screen
it was generated from and gets forwarded, printed and argued over, so the
caveats travel inside the document rather than being left behind in the app.
"""
from __future__ import annotations

import io
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (KeepTogether, PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

INK = colors.HexColor("#2b221b")
MUTED = colors.HexColor("#5d5148")
MOSS = colors.HexColor("#36603a")
RULE = colors.HexColor("#c9cfc0")
TINT = colors.HexColor("#edf0e8")
WARN = colors.HexColor("#f6ecd6")
BAD = colors.HexColor("#f7e4de")

_styles = getSampleStyleSheet()
S_TITLE = ParagraphStyle("t", parent=_styles["Title"], textColor=INK, fontName="Helvetica-Bold",
                         fontSize=20, leading=24, alignment=TA_LEFT, spaceAfter=2)
S_SUB = ParagraphStyle("s", parent=_styles["Normal"], textColor=MUTED, fontSize=9.5, leading=13)
S_H = ParagraphStyle("h", parent=_styles["Heading2"], textColor=MOSS, fontName="Helvetica-Bold",
                     fontSize=12.5, leading=16, spaceBefore=14, spaceAfter=6)
S_BODY = ParagraphStyle("b", parent=_styles["Normal"], textColor=INK, fontSize=9.5, leading=13.5,
                        spaceAfter=5)
S_SMALL = ParagraphStyle("sm", parent=_styles["Normal"], textColor=MUTED, fontSize=8.5, leading=11.5)
S_CELL = ParagraphStyle("c", parent=_styles["Normal"], textColor=INK, fontSize=8.5, leading=11)

MEASURE_ROWS = [
    ("nitrogen", "Nitrogen (N)", "kg/ha"), ("phosphorus", "Phosphorus (P)", "kg/ha"),
    ("potassium", "Potassium (K)", "kg/ha"), ("ph", "pH", ""),
    ("organic_matter", "Organic matter", "%"), ("moisture", "Moisture", "%"),
]


def _table(data, widths, header=True, align_right=()):
    t = Table(data, colWidths=widths, hAlign="LEFT")
    style = [
        ("GRID", (0, 0), (-1, -1), 0.4, RULE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("TEXTCOLOR", (0, 0), (-1, -1), INK),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ]
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), TINT),
                  ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]
    for col in align_right:
        style.append(("ALIGN", (col, 0), (col, -1), "RIGHT"))
    t.setStyle(TableStyle(style))
    return t


def _notice(text, background=TINT):
    t = Table([[Paragraph(text, S_SMALL)]], colWidths=[165 * mm], hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), background),
        ("BOX", (0, 0), (-1, -1), 0.4, RULE),
        ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
    ]))
    return t


def _header(story, title, subtitle, farmer_name):
    story.append(Paragraph(title, S_TITLE))
    story.append(Paragraph(subtitle, S_SUB))
    story.append(Paragraph(
        f"Prepared for {farmer_name} &nbsp;·&nbsp; "
        f"{datetime.now().strftime('%d %B %Y, %H:%M')}", S_SUB))
    story.append(Spacer(1, 4 * mm))
    line = Table([[""]], colWidths=[165 * mm], rowHeights=[0.6])
    line.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), RULE)]))
    story.append(line)


def _readings_table(test):
    rows = [["Measure", "Value", "Unit"]]
    for key, label, unit in MEASURE_ROWS:
        rows.append([label, f"{float(getattr(test, key)):g}", unit])
    return _table(rows, [70 * mm, 35 * mm, 25 * mm], align_right=(1,))


def _footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(22 * mm, 12 * mm,
                      "AI-Powered Soil Analytics System  ·  demonstration report, "
                      "not validated agronomic advice")
    canvas.drawRightString(188 * mm, 12 * mm, f"Page {doc.page}")
    canvas.restoreState()


def _document(buffer, title):
    return SimpleDocTemplate(
        buffer, pagesize=A4,
        leftMargin=22 * mm, rightMargin=22 * mm, topMargin=18 * mm, bottomMargin=20 * mm,
        title=title, author="AI-Powered Soil Analytics System",
    )


def soil_report(farmer, test, analysis: dict, history: dict | None = None) -> bytes:
    """Soil analysis report: readings, score, diagnosis, explainability, history."""
    buffer = io.BytesIO()
    doc = _document(buffer, f"Soil analysis - {test.sample_label}")
    story: list = []

    farm_name = test.farm.name if test.farm else "Not linked to a farm"
    _header(story, "Soil Analysis Report",
            f"{test.sample_label} &nbsp;·&nbsp; {farm_name} &nbsp;·&nbsp; "
            f"sampled {test.sample_date.strftime('%d %B %Y')}", farmer.full_name)

    story.append(Paragraph("Laboratory readings", S_H))
    story.append(_readings_table(test))

    score = analysis["soil_health_score"]
    story.append(Paragraph("Soil health score", S_H))
    story.append(_table([
        ["Score", "Rating", "How it is built"],
        [f"{score['score']:g} / 100", score["rating"],
         Paragraph("Weighted combination of nutrient adequacy, pH, organic matter and moisture. "
                   "A heuristic, not a standardised soil index.", S_CELL)],
    ], [30 * mm, 28 * mm, 107 * mm]))

    diagnosis = analysis["deficiency_diagnosis"]
    story.append(Paragraph("Deficiency diagnosis", S_H))
    confidence = (f"{diagnosis['confidence'] * 100:.1f}%" if diagnosis.get("confidence") is not None
                  else "not applicable")
    story.append(_table([
        ["Finding", "Confidence", "Method"],
        [diagnosis["label_text"], confidence,
         "Gradient boosting" if diagnosis["method"] == "gradient_boosting" else "Threshold rules"],
    ], [60 * mm, 32 * mm, 73 * mm]))
    story.append(Spacer(1, 3 * mm))
    story.append(Paragraph(diagnosis.get("explanation", ""), S_BODY))

    shap_values = diagnosis.get("shap_contributions")
    if shap_values:
        story.append(Paragraph("Why: contribution of each reading", S_H))
        rows = [["Reading", "Contribution", "Effect"]]
        from .deficiency import FEATURE_LABELS

        for feature, value in list(shap_values.items())[:6]:
            rows.append([FEATURE_LABELS.get(feature, feature), f"{value:+.3f}",
                         "towards this finding" if value > 0 else "away from this finding"])
        story.append(_table(rows, [55 * mm, 35 * mm, 75 * mm], align_right=(1,)))
        story.append(Spacer(1, 2 * mm))
        story.append(Paragraph(
            "SHAP values. Positive numbers pushed the diagnosis towards the finding above; "
            "negative numbers pushed against it.", S_SMALL))

    image_prediction = analysis.get("soil_type_from_image")
    fusion_result = analysis.get("hybrid_fusion")
    story.append(Paragraph("Soil type from photograph", S_H))
    if image_prediction and image_prediction.get("available"):
        story.append(_table([
            ["Predicted type", "Confidence"],
            [image_prediction["label_text"], f"{image_prediction['confidence'] * 100:.1f}%"],
        ], [70 * mm, 35 * mm], align_right=(1,)))
    else:
        reason = (image_prediction or {}).get("reason", "No photograph has been linked to this test.")
        story.append(_notice(f"<b>Not available.</b> {reason}", WARN))
    if fusion_result and not fusion_result.get("fused"):
        story.append(Spacer(1, 2 * mm))
        story.append(Paragraph(f"Hybrid fusion: {fusion_result['reason']}", S_SMALL))

    if history and history.get("sufficient_data"):
        story.append(PageBreak())
        story.append(Paragraph("Soil history and degradation", S_H))
        story.append(Paragraph(
            f"{history['test_count']} samples between {history['from_date']} and "
            f"{history['to_date']}. {history['summary']['headline']}", S_BODY))
        rows = [["Measure", "First", "Latest", "Change", "Direction"]]
        for key, label, unit in MEASURE_ROWS:
            m = history["measures"][key]
            rows.append([label, f"{m['first']:g}", f"{m['latest']:g}",
                         f"{m['change']:+g}", m["direction"]])
        story.append(_table(rows, [48 * mm, 25 * mm, 25 * mm, 28 * mm, 39 * mm],
                            align_right=(1, 2, 3)))

        if history["alerts"]:
            story.append(Paragraph("Degradation alerts", S_H))
            for alert in history["alerts"]:
                background = BAD if alert["severity"] == "high" else WARN
                story.append(KeepTogether([
                    _notice(f"<b>[{alert['severity'].upper()}] {alert['title']}</b><br/>"
                            f"{alert['detail']}<br/><i>{alert['action']}</i>", background),
                    Spacer(1, 2.5 * mm),
                ]))
    elif history is not None:
        story.append(Paragraph("Soil history", S_H))
        story.append(_notice(history.get("message", "Not enough samples for a trend yet.")))

    story.append(Spacer(1, 6 * mm))
    story.append(_notice(
        "<b>Limitations.</b> Nutrient values come from the soil test entered by the farmer and are "
        "never estimated from photographs. The deficiency model was trained on synthetic data "
        "generated from published soil-test bands, so its output demonstrates the pipeline rather "
        "than providing a validated diagnosis. Thresholds and scores are not validated for any "
        "specific crop, region or laboratory method. Confirm everything here with a soil testing "
        "laboratory or agricultural extension officer before acting on it.", WARN))

    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return buffer.getvalue()


def advisory_report(farmer, test, advisory: dict) -> bytes:
    """Crop advisory report: ranking, fertiliser quantities, schedule, improvement."""
    buffer = io.BytesIO()
    doc = _document(buffer, f"Crop advisory - {test.sample_label}")
    story: list = []

    farm = advisory.get("farm")
    farm_name = farm["name"] if farm else "Not linked to a farm"
    _header(story, "Crop Advisory Report",
            f"{test.sample_label} &nbsp;·&nbsp; {farm_name} &nbsp;·&nbsp; "
            f"sampled {test.sample_date.strftime('%d %B %Y')}", farmer.full_name)

    story.append(Paragraph("Laboratory readings", S_H))
    story.append(_readings_table(test))

    ranking = advisory["crop_recommendations"]["ranking"]
    story.append(Paragraph("Recommended crops", S_H))
    rows = [["#", "Crop", "Score", "Suitability", "Ideal pH"]]
    for position, crop in enumerate(ranking, 1):
        rows.append([str(position), crop["crop"], f"{crop['score']:g}", crop["suitability"],
                     f"{crop['ph_ideal'][0]:g}–{crop['ph_ideal'][1]:g}"])
    story.append(_table(rows, [10 * mm, 52 * mm, 20 * mm, 45 * mm, 28 * mm], align_right=(2,)))
    if ranking:
        story.append(Spacer(1, 3 * mm))
        story.append(Paragraph(f"<b>Top match: {ranking[0]['crop']}.</b> {ranking[0]['note']}", S_BODY))
        for reason in ranking[0]["reasons"][:3]:
            story.append(Paragraph(f"• {reason}", S_SMALL))

    plan = advisory["fertiliser_plan"]
    story.append(Paragraph(f"Fertiliser requirement for {plan['crop']}", S_H))
    need = plan["nutrient_requirement_kg_ha"]
    story.append(Paragraph(
        f"Target nutrient dose: N {need['N']:g}, P<sub>2</sub>O<sub>5</sub> {need['P2O5']:g}, "
        f"K<sub>2</sub>O {need['K2O']:g} kg per hectare, after adjusting the crop's standard dose for "
        f"what the soil already supplies.", S_BODY))
    rows = [["Product", "kg per hectare", "kg per acre", "50 kg bags per acre"]]
    for key in ("urea", "dap", "mop"):
        product = plan["products"][key]
        rows.append([product["name"], f"{product['per_hectare_kg']:g}",
                     f"{product['per_acre_kg']:g}", str(product["bags_per_acre"])])
    manure = plan["organic_manure"]
    rows.append([manure["name"], f"{manure['tonnes_per_hectare']:g} tonnes",
                 f"{manure['tonnes_per_acre']:g} tonnes", "—"])
    story.append(_table(rows, [62 * mm, 33 * mm, 30 * mm, 30 * mm], align_right=(1, 2, 3)))

    total = plan.get("total_for_field")
    if total:
        story.append(Spacer(1, 3 * mm))
        story.append(Paragraph(
            f"<b>For the whole field ({total['area_acres']:g} acres):</b> "
            f"{total['urea_bags']} bags urea, {total['dap_bags']} bags DAP, "
            f"{total['mop_bags']} bags MOP, {total['fym_tonnes']:g} tonnes FYM.", S_BODY))

    story.append(Paragraph("Application schedule", S_H))
    for stage in plan["schedule"]:
        applied = ", ".join(f"{k.replace('_', ' ')}: {v:g}" for k, v in stage["apply"].items() if v)
        story.append(KeepTogether([
            Paragraph(f"<b>Stage {stage['stage']} — {stage['name']}</b>", S_BODY),
            Paragraph(f"{stage['timing']}", S_SMALL),
            Paragraph(f"Apply: {applied}", S_SMALL),
            Paragraph(f"<i>{stage['why']}</i>", S_SMALL),
            Spacer(1, 3 * mm),
        ]))

    story.append(Paragraph("Soil improvement", S_H))
    for item in plan.get("soil_improvement", []):
        background = BAD if item["severity"] == "high" else WARN if item["severity"] == "medium" else TINT
        story.append(KeepTogether([
            _notice(f"<b>{item['issue']}</b><br/>{item['suggestion']}<br/>"
                    f"<i>{item['why']}</i>", background),
            Spacer(1, 2.5 * mm),
        ]))

    story.append(Spacer(1, 4 * mm))
    story.append(_notice(
        "<b>Limitations.</b> Product nutrient percentages (urea 46% N, DAP 18% N and 46% "
        "P<sub>2</sub>O<sub>5</sub>, MOP 60% K<sub>2</sub>O) are fixed by chemistry. The crop table, the soil-test "
        "adjustment factors and the split between application stages are commonly published "
        "reference values gathered for a demonstration, not figures validated for your district, "
        "crop or season. Confirm quantities with your local agriculture office before buying or "
        "applying fertiliser.", WARN))

    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return buffer.getvalue()
