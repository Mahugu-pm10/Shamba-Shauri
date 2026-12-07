"""
backend/reports.py - generates a downloadable "Farm Advisory Report" PDF
summarising a farmer's latest assessment, diagnosis and guidance.
"""

from __future__ import annotations

import io
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    ListFlowable, ListItem, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

from .engine import crop_knowledge

LEAF = colors.HexColor("#2F5233")
RUST = colors.HexColor("#A1481F")
SOIL = colors.HexColor("#4A3728")
LINE = colors.HexColor("#DFE3D8")


def _styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="ShambaTitle", fontSize=20, leading=24, textColor=LEAF, spaceAfter=4))
    styles.add(ParagraphStyle(name="ShambaSubtitle", fontSize=10, textColor=colors.grey, spaceAfter=14))
    styles.add(ParagraphStyle(name="SectionHeading", fontSize=13, leading=16, textColor=SOIL, spaceBefore=14, spaceAfter=6))
    styles.add(ParagraphStyle(name="BodyText2", fontSize=9.5, leading=14, textColor=colors.HexColor("#2A2A2A")))
    return styles


def generate_pdf_report(farmer: dict, ctx: dict) -> io.BytesIO:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4, topMargin=18 * mm, bottomMargin=16 * mm, leftMargin=18 * mm, rightMargin=18 * mm,
        title=f"Farm Advisory Report - {farmer['full_name']}",
    )
    styles = _styles()
    story = [
        Paragraph("Shamba Shauri", styles["ShambaTitle"]),
        Paragraph(
            f"AI Agricultural Advisory Agent &nbsp;|&nbsp; Report generated "
            f"{datetime.now().strftime('%d %B %Y, %H:%M')}", styles["ShambaSubtitle"],
        ),
    ]

    if not ctx.get("has_assessment"):
        story.append(Paragraph("No field assessment has been recorded yet.", styles["BodyText2"]))
        doc.build(story)
        buf.seek(0)
        return buf

    a = ctx["assessment"]
    info_table = Table(
        [
            ["Farmer", farmer["full_name"], "Phone", farmer["phone_number"]],
            ["Crop", crop_knowledge.CROP_LABELS[a["crop"]], "County", a["county"]],
            ["Planting date", a["planting_date"], "Growth stage", ctx["guidance"]["stage_info"]["growth_stage"]],
        ],
        colWidths=[26 * mm, 62 * mm, 26 * mm, 56 * mm],
    )
    info_table.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("TEXTCOLOR", (0, 0), (0, -1), colors.grey),
        ("TEXTCOLOR", (2, 0), (2, -1), colors.grey),
        ("FONTNAME", (1, 0), (1, -1), "Helvetica-Bold"),
        ("FONTNAME", (3, 0), (3, -1), "Helvetica-Bold"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LINEBELOW", (0, -1), (-1, -1), 0.5, LINE),
    ]))
    story.append(info_table)
    story.append(Spacer(1, 10))

    story.append(Paragraph("Reported Conditions", styles["SectionHeading"]))
    cond_rows = [
        ["Soil", f"{a['soil_type'].replace('_',' ').title()}, {a['soil_condition'].replace('_',' ')}"],
        ["Rainfall", a["rainfall"].title()],
        ["Irrigation", a["irrigation"].replace("_", " ").title()],
        ["Fertiliser applied", a["fertilizer_applied"].replace("_", " ").title()],
        ["Symptoms observed", ", ".join(s.replace("_", " ") for s in sorted(a["symptoms"])) or "None selected"],
    ]
    cond_table = Table(cond_rows, colWidths=[45 * mm, 125 * mm])
    cond_table.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 9.5),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LINEBELOW", (0, 0), (-1, -2), 0.3, LINE),
    ]))
    story.append(cond_table)

    story.append(Paragraph("Yield Outlook", styles["SectionHeading"]))
    outlook = ctx["yield_outlook"]
    story.append(Paragraph(f"<b>{outlook['outlook']}</b> - " + "; ".join(outlook["reasons"]) + ".", styles["BodyText2"]))

    diag = ctx["diagnosis"]
    if diag["direct_observations"]:
        story.append(Paragraph("Reported Observations", styles["SectionHeading"]))
        for obs in diag["direct_observations"]:
            story.append(Paragraph(f"<b>{obs['name']}</b>: {obs['explanation']}", styles["BodyText2"]))
            story.append(ListFlowable(
                [ListItem(Paragraph(x, styles["BodyText2"])) for x in obs["actions"]],
                bulletType="bullet", start="circle",
            ))
            story.append(Spacer(1, 4))

    if diag["candidates"]:
        story.append(Paragraph("Possible Diagnoses (most likely first)", styles["SectionHeading"]))
        for c in diag["candidates"]:
            color = RUST if c["confidence"] == "likely" else SOIL
            story.append(Paragraph(f"<b><font color='{color.hexval()}'>{c['name']} ({c['confidence']})</font></b>", styles["BodyText2"]))
            story.append(Paragraph(c["explanation"], styles["BodyText2"]))
            story.append(ListFlowable(
                [ListItem(Paragraph(x, styles["BodyText2"])) for x in c["actions"]],
                bulletType="bullet", start="circle",
            ))
            story.append(Spacer(1, 4))

    if diag["clarifying_questions"]:
        story.append(Paragraph("Follow-up Questions to Narrow This Down", styles["SectionHeading"]))
        story.append(ListFlowable(
            [ListItem(Paragraph(q, styles["BodyText2"])) for q in diag["clarifying_questions"]],
            bulletType="bullet", start="circle",
        ))

    story.append(Paragraph("General Guidance", styles["SectionHeading"]))
    guide = ctx["guidance"]
    for label, key in [("Soil & planting", "soil_and_planting"), ("Irrigation", "irrigation"),
                       ("Fertiliser", "fertilizer"), ("Harvesting", "harvesting")]:
        if guide[key]:
            story.append(Paragraph(f"<b>{label}</b>", styles["BodyText2"]))
            story.append(ListFlowable(
                [ListItem(Paragraph(x, styles["BodyText2"])) for x in guide[key]],
                bulletType="bullet", start="circle",
            ))

    if ctx.get("county_info"):
        story.append(Paragraph("Local Conditions", styles["SectionHeading"]))
        ci = ctx["county_info"]
        story.append(Paragraph(f"<b>{a['county']}</b> ({ci['zone']}): {ci['rainfall_pattern']}. {ci['notes']}", styles["BodyText2"]))

    story.append(Spacer(1, 10))
    story.append(Paragraph(
        "This report is generated from a rule-based analysis of the conditions and symptoms the farmer "
        "reported. Diagnoses marked 'possible' are not confirmed; consult a local agricultural extension "
        "officer for in-field confirmation of serious or uncertain cases.",
        ParagraphStyle(name="Disclaimer", fontSize=8, textColor=colors.grey),
    ))

    doc.build(story)
    buf.seek(0)
    return buf
