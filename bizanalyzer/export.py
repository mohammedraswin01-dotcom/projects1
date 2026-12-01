"""PDF and Excel export of a business analysis."""
import io
import re

import pandas as pd

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
    HAS_REPORTLAB = True
except ImportError:  # PDF export is optional; app runs fine without reportlab
    HAS_REPORTLAB = False


def to_pdf(title: str, markdown_text: str) -> bytes:
    if not HAS_REPORTLAB:
        raise RuntimeError("PDF export needs the 'reportlab' package. Run: pip install reportlab")
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, title=title)
    st = getSampleStyleSheet()
    flow = [Paragraph(title, st["Title"]), Spacer(1, 12)]
    for line in markdown_text.splitlines():
        line = line.strip()
        if not line or set(line) <= set("|-: "):
            continue
        safe = line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        safe = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", safe)
        if safe.startswith("## "):
            flow.append(Paragraph(safe[3:], st["Heading2"]))
        elif safe.startswith("### "):
            flow.append(Paragraph(safe[4:], st["Heading3"]))
        elif safe.startswith("|"):
            flow.append(Paragraph(" &nbsp;|&nbsp; ".join(c.strip() for c in safe.strip("|").split("|")), st["Code"]))
        else:
            flow.append(Paragraph(safe.lstrip("-* "), st["BodyText"]))
    doc.build(flow)
    return buf.getvalue()


def to_excel(model: dict | None, projection: pd.DataFrame | None, markdown_text: str) -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        pd.DataFrame({"Analysis": markdown_text.splitlines()}).to_excel(xw, sheet_name="Analysis", index=False)
        if model and model.get("allocation"):
            pd.DataFrame(model["allocation"]).to_excel(xw, sheet_name="Investment", index=False)
        if projection is not None and not projection.empty:
            projection.to_excel(xw, sheet_name="Projection", index=False)
    return buf.getvalue()
