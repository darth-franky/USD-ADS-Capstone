"""Build the canonical modeling article from the official three-section template."""

from __future__ import annotations

import argparse
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import numpy as np
import pandas as pd
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.text.run import Run

from audit_models import load_history


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "ADS Capstone Article Template.docx"
if not TEMPLATE.exists():
    TEMPLATE = Path("/Users/franky/Downloads/ADS Capstone Article Template (1).docx")
LEGACY = ROOT / "other_material/article/archive/early_research_draft.docx"
OUT = ROOT / "data" / "results" / "modeling"
DEST = ROOT / "other_material" / "article"
FINAL = DEST / "generated_article_draft.docx"

BLACK = RGBColor(0, 0, 0)
BLUE = RGBColor(0, 0, 255)
HEADING_BLUE = RGBColor.from_string("0070C0")
LIGHT_BLUE, PALE_BLUE = "D9EAF7", "F4F8FC"
GRAY, GREEN, RED = "D9D9D9", "D9EAD3", "F4CCCC"
TEAM_ATTRIBUTION = "The Capstone team (authors)"
EIA_FIGURE_SOURCE = (
    f"{TEAM_ATTRIBUTION} analyzed CISO hourly demand from Form EIA-930 "
    "(U.S. Energy Information Administration, n.d.)."
)
FIGURE_NOTES = {
    1: f"{EIA_FIGURE_SOURCE} The 30-day curve is a centered average of daily mean demand.",
    2: f"{EIA_FIGURE_SOURCE} Repeated fall daylight-saving hours contribute to the same Pacific clock-hour bin.",
    3: f"{EIA_FIGURE_SOURCE} Color shows mean demand. Hour ending 24 is midnight.",
    4: f"{TEAM_ATTRIBUTION} created this workflow diagram. Model selection uses annual validation.",
    5: (
        f"{TEAM_ATTRIBUTION} plotted saved model predictions and CISO hourly demand from Form EIA-930 "
        "(U.S. Energy Information Administration, n.d.). The dot marks the observed peak on August 21, 2025. "
        "The baseline averages the 48-, 168-, and 336-hour lags."
    ),
    6: (
        f"{TEAM_ATTRIBUTION} analyzed saved model diagnostics and CISO hourly demand from Form EIA-930 "
        "(U.S. Energy Information Administration, n.d.). Panel A shows mean MAE increase over five shuffles, "
        "with whiskers of one standard deviation. "
        "Panel B shows prediction changes after replacing one group at a time with its training medians at the maximum-demand hour."
    ),
}
FIGURE_CALLOUTS = {
    2: (
        "Figure 2 shows that mean summer demand reached 35,164 MWh at 8 p.m. Pacific, compared with "
        "26,041 MWh at the spring peak."
    ),
    3: (
        "Figure 3 shows that August demand averaged 37,924 MWh at 7 p.m. Pacific. "
        "The evening and seasonal patterns support the use of clock-hour and seasonal predictors."
    ),
    4: "Figure 4 summarizes the workflow from EIA-930 acquisition through the historical forecast explorer.",
    5: (
        "Figure 5 illustrates the highest-demand day in the 2025 assessment, chosen to examine a peak miss. "
        "At the hour ending 8 p.m. Pacific, observed demand reached 43,860 MWh and the forest predicted 36,477 MWh."
    ),
    6: (
        "Figure 6 shows which predictor groups the forest relied on and how sensitive its largest-peak forecast "
        "was to changes in those inputs."
    ),
}
EXPLANATION_INTERPRETATION = (
    "Shuffling the demand-lag group increased forest MAE by approximately 2,601 MWh, compared with "
    "661 MWh for weekday and holiday features. Replacing demand-lag values with training medians at the "
    "August peak lowered the forecast by 11,459 MWh, consistent with strong model reliance on historical "
    "demand. Correlated inputs and implausible replacements limit interpretation. The local changes are "
    "sensitivity measures rather than additive feature attributions."
)
PEAK_TABLE_NOTE = (
    "Green marks the smallest error and red the largest in each column. "
    "Peak metrics use the 362 operating days with complete eligible targets."
)
REPRODUCIBILITY_SENTENCE = (
    "An independent rerun reproduced the hourly forecasts and reported metrics to numerical precision."
)


def set_columns(section, count):
    cols = section._sectPr.find(qn("w:cols"))
    if cols is None:
        cols = OxmlElement("w:cols")
        section._sectPr.append(cols)
    cols.clear()
    cols.attrib.clear()
    if count == 1:
        cols.set(qn("w:num"), "1")
        cols.set(qn("w:space"), "0")
    elif count == 2:
        cols.set(qn("w:num"), "2")
        cols.set(qn("w:space"), "720")
        cols.set(qn("w:equalWidth"), "0")
        specs = (("4800", "480"), ("4800", "0"))
        for width, space in specs:
            col = OxmlElement("w:col")
            col.set(qn("w:w"), width)
            col.set(qn("w:space"), space)
            cols.append(col)
    else:
        raise ValueError(count)


def set_geometry(section, title=False):
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.left_margin = Inches(0.75)
    section.right_margin = Inches(0.75)
    section.top_margin = Inches(1.0 if title else 1.042)
    section.bottom_margin = Inches(1.0 if title else 1.111)


def tint(run, color):
    run.font.color.rgb = color


def author_block(doc, authors):
    """Keep all three names on one baseline at the template's column positions."""
    widths = (2, 0.5, 2, 0.5, 2)
    table = doc.add_table(rows=1, cols=len(widths))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table_width = table._tbl.tblPr.find(qn("w:tblW"))
    table_width.set(qn("w:type"), "dxa")
    table_width.set(qn("w:w"), str(Inches(sum(widths)).twips))
    for column, cell, width in zip(table.columns, table.rows[0].cells, widths):
        column.width = cell.width = Inches(width)
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP

    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        border = OxmlElement(f"w:{edge}")
        border.set(qn("w:val"), "nil")
        borders.append(border)
    table._tbl.tblPr.insert_element_before(borders, "w:tblLayout")
    margins = OxmlElement("w:tblCellMar")
    for edge in ("top", "left", "bottom", "right"):
        margin = OxmlElement(f"w:{edge}")
        margin.set(qn("w:w"), "0")
        margin.set(qn("w:type"), "dxa")
        margins.append(margin)
    table._tbl.tblPr.append(margins)
    table.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))

    for (name, email), cell in zip(authors, table.rows[0].cells[::2], strict=True):
        lines = (
            name, "Master of Science in Applied Data Science",
            "Shiley Marcos School of Engineering", "University of San Diego", email,
        )
        for index, line in enumerate(lines):
            p = cell.paragraphs[0] if index == 0 else cell.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0 if index < 4 else 4)
            r = p.add_run(line)
            r.bold = index == 0
            if index == 4:
                r.font.size = Pt(8.5)
            tint(r, BLACK)
    return table


def body(doc, text, color=BLACK, italic=False):
    p = doc.add_paragraph(style="Normal")
    # The template's body paragraphs override the Normal style to align left.
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = p.add_run(text)
    r.italic = italic
    tint(r, color)
    return p


def major(doc, text):
    p = doc.add_paragraph(style="Heading 1")
    r = p.add_run(text.upper())
    tint(r, HEADING_BLUE)
    p.paragraph_format.keep_with_next = True
    return p


def subhead(doc, text, new=False, *, level=2):
    p = doc.add_paragraph(style=f"Heading {level}")
    r = p.add_run(text)
    tint(r, BLUE if new else BLACK)
    p.paragraph_format.keep_with_next = True
    return p


def figure_caption(doc, number, title, new=False):
    p = doc.add_paragraph(style="Caption")
    r = p.add_run(f"Figure {number}")
    r.bold = True
    tint(r, BLUE if new else BLACK)
    p.add_run("\n")
    r = p.add_run(title)
    r.italic = True
    tint(r, BLUE if new else BLACK)
    p.paragraph_format.keep_with_next = True


def picture(doc, path, width=3.15):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(path), width=Inches(width))
    p.paragraph_format.keep_with_next = True


def note(doc, text, new=False):
    p = doc.add_paragraph(style="Caption")
    r = p.add_run("Note. ")
    r.italic = True
    tint(r, BLUE if new else BLACK)
    r = p.add_run(text)
    tint(r, BLUE if new else BLACK)
    p.paragraph_format.keep_together = True


def table_caption(doc, number, title, new=False):
    p = doc.add_paragraph(style="Caption")
    r = p.add_run(f"Table {number}")
    r.bold = True
    tint(r, BLUE if new else BLACK)
    p.add_run("\n")
    r = p.add_run(title)
    r.italic = True
    tint(r, BLUE if new else BLACK)
    p.paragraph_format.keep_with_next = True


def shade(cell, fill):
    pr = cell._tc.get_or_add_tcPr()
    shd = pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        pr.append(shd)
    shd.set(qn("w:fill"), fill)


def format_cell(cell, fill, color, bold=False):
    shade(cell, fill)
    pr = cell._tc.get_or_add_tcPr()
    borders = pr.find(qn("w:tcBorders"))
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        pr.append(borders)
    for edge in ("top", "left", "bottom", "right"):
        elem = borders.find(qn(f"w:{edge}"))
        if elem is None:
            elem = OxmlElement(f"w:{edge}")
            borders.append(elem)
        elem.set(qn("w:val"), "single")
        elem.set(qn("w:sz"), "4")
        elem.set(qn("w:color"), GRAY)
    margins = pr.find(qn("w:tcMar"))
    if margins is None:
        margins = OxmlElement("w:tcMar")
        pr.append(margins)
    for name, value in (("top", 50), ("start", 60), ("bottom", 50), ("end", 60)):
        node = margins.find(qn(f"w:{name}"))
        if node is None:
            node = OxmlElement(f"w:{name}")
            margins.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    for p in cell.paragraphs:
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_after = Pt(0)
        for r in p.runs:
            r.bold = bold
            tint(r, color)


def compact_table(doc, headers, rows, widths, new=False, fills=None):
    color = BLUE if new else BLACK
    fills = fills or {}
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table.allow_autofit = False
    total_twips = int(round(sum(widths) * 1440))
    tbl_width = table._tbl.tblPr.find(qn("w:tblW"))
    if tbl_width is None:
        tbl_width = OxmlElement("w:tblW")
        table._tbl.tblPr.append(tbl_width)
    tbl_width.set(qn("w:w"), str(total_twips))
    tbl_width.set(qn("w:type"), "dxa")
    grid_columns = table._tbl.tblGrid.findall(qn("w:gridCol"))
    for index, width in enumerate(widths):
        table.columns[index].width = Inches(width)
        if index < len(grid_columns):
            grid_columns[index].set(qn("w:w"), str(int(round(width * 1440))))
    for col, (cell, label, width) in enumerate(zip(table.rows[0].cells, headers, widths)):
        cell.width = Inches(width)
        cell.text = str(label)
        format_cell(cell, LIGHT_BLUE, color, bold=True)
    repeat = OxmlElement("w:tblHeader")
    repeat.set(qn("w:val"), "true")
    table.rows[0]._tr.get_or_add_trPr().append(repeat)
    for ri, values in enumerate(rows, 1):
        row = table.add_row()
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for ci, (cell, value, width) in enumerate(zip(row.cells, values, widths)):
            cell.width = Inches(width)
            cell.text = str(value)
            fill = fills.get((ri, ci), PALE_BLUE if ri % 2 == 0 else "FFFFFF")
            format_cell(cell, fill, color)
    return table


def apply_publication_spacing(doc):
    """Set consistent visual-block spacing without changing the body text style."""
    blocks = list(doc._element.body)
    caption_pattern = re.compile(r"^(Figure|Table) (\d+)\n")
    counts = {"figures": 0, "tables": 0}
    for i, block in enumerate(blocks):
        if block.tag != qn("w:p"):
            continue
        caption = Paragraph(block, doc._body)
        if caption.style.name in ("Heading 2", "Heading 3"):
            caption.alignment = WD_ALIGN_PARAGRAPH.LEFT
        match = caption_pattern.match(caption.text)
        if not match:
            continue
        kind, number_text = match.groups()
        number = int(number_text)
        f = caption.paragraph_format
        f.space_before, f.space_after = Pt(8), Pt(4)
        f.keep_with_next = f.keep_together = True

        if kind == "Figure":
            counts["figures"] += 1
            image = Paragraph(blocks[i + 1], doc._body)
            note_paragraph = Paragraph(blocks[i + 2], doc._body)
            if not note_paragraph.text.startswith("Note. "):
                raise ValueError(f"Figure {number} must be followed by its note.")
            f = image.paragraph_format
            f.space_before, f.space_after = Pt(0), Pt(4)
            f.keep_with_next = True
            f = note_paragraph.paragraph_format
            f.space_before, f.space_after = Pt(0), Pt(8)
            f.keep_together = True
            continue

        counts["tables"] += 1
        table = Table(blocks[i + 1], doc._body)
        following = Paragraph(blocks[i + 2], doc._body)
        has_note = following.text.startswith("Note. ")
        following.paragraph_format.space_before = Pt(4 if has_note else 8)
        if has_note:
            following.paragraph_format.space_after = Pt(8)
            following.paragraph_format.keep_together = True
        for row_number, row in enumerate(table.rows):
            # Keep each model comparison table and its note in one column.
            # Longer data dictionaries repeat their header if they need to flow.
            keep_next = (
                (number in (4, 5, 6) and row_number < len(table.rows) - 1)
                or row_number == 0
                or (has_note and row_number == len(table.rows) - 1)
            )
            for cell in row.cells:
                for p in cell.paragraphs:
                    f = p.paragraph_format
                    f.space_before = f.space_after = Pt(0)
                    f.line_spacing = 1.0
                    f.keep_with_next = keep_next
                    for run in p.runs:
                        run.font.size = Pt(8)
    if counts != {"figures": 6, "tables": 6}:
        raise ValueError(f"Expected six figure and six table blocks, found {counts}")


def set_article_metadata(doc):
    doc.core_properties.title = doc.paragraphs[0].text
    doc.core_properties.author = "Franky Hernandez; Jun Sik Ryu; Nikita Rogers"


def legacy(source, index):
    return source.paragraphs[index].text.strip()


def source_runs_in_reading_order(source_paragraph):
    """Yield ordinary and hyperlinked runs in their displayed order."""
    for child in source_paragraph._p:
        if child.tag == qn("w:r"):
            yield Run(child, source_paragraph)
        elif child.tag == qn("w:hyperlink"):
            for run_element in child.findall(qn("w:r")):
                yield Run(run_element, source_paragraph)


def build_column_figures(directory):
    """Create graphics at their final physical size so labels stay legible."""
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 7.5, "axes.titlesize": 8.5,
        "axes.labelsize": 8, "xtick.labelsize": 7.25, "ytick.labelsize": 7.25,
        "legend.fontsize": 7, "axes.edgecolor": "#35506B",
    })
    data = load_history()
    data["operating_date"] = pd.to_datetime(data["operating_date"])
    # Workbook hour_ending is the ordinal within a local operating day.
    # Group by the actual Pacific clock, labeling ending midnight as 24.
    data["clock_hour"] = data["hour_local"].replace(0, 24)
    paths = {}
    navy, blue, orange = "#172B41", "#0072B2", "#A9541E"

    def save(fig, name):
        paths[name] = directory / f"{name}.png"
        fig.savefig(paths[name], dpi=350, facecolor="white")
        plt.close(fig)

    def line_axes(ax, xlabel, ylabel, legend_columns):
        ax.set(xlabel=xlabel, ylabel=ylabel)
        ax.grid(axis="y", color="#D9E1E8", lw=.55)
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
        ax.legend(frameon=False, ncol=legend_columns, loc="lower center",
                  bbox_to_anchor=(.5, 1.015), columnspacing=.8,
                  handlelength=1.5, borderaxespad=.15)

    daily = data.groupby("operating_date").demand_clean_mwh.agg(["max", "mean"])
    smooth = daily["mean"].rolling(30, center=True, min_periods=1).mean()
    fig, ax = plt.subplots(figsize=(3.15, 2.05), layout="constrained")
    ax.plot(daily.index, daily["max"] / 1000, color="#7189A1", lw=.55,
            alpha=.80, label="Daily peak")
    ax.plot(smooth.index, smooth / 1000, color=navy, lw=1.3, label="30-day average")
    ax.set_xlim(daily.index[0], daily.index[-1])
    ax.set_xticks(pd.to_datetime(["2019-01-01", "2021-01-01", "2023-01-01", "2025-01-01"]),
                  ["2019", "2021", "2023", "2025"])
    ax.set_ylim(17, 54)
    line_axes(ax, "Pacific operating year", "Demand (1,000 MWh)", 2)
    save(fig, "daily")

    seasons = {12: "Winter", 1: "Winter", 2: "Winter", 3: "Spring", 4: "Spring", 5: "Spring", 6: "Summer", 7: "Summer", 8: "Summer", 9: "Fall", 10: "Fall", 11: "Fall"}
    data["season"] = data["month"].map(seasons)
    profiles = data.groupby(["season", "clock_hour"]).demand_clean_mwh.mean().unstack(0)
    fig, ax = plt.subplots(figsize=(3.15, 2.1), layout="constrained")
    for season, color, linestyle in (
        ("Winter", blue, "--"), ("Spring", "#007F63", ":"),
        ("Summer", orange, "-"), ("Fall", "#72508C", "-."),
    ):
        ax.plot(profiles.index, profiles[season] / 1000, label=season, color=color,
                linestyle=linestyle, lw=1.25)
    ax.set_xticks([1, 6, 12, 18, 24])
    ax.set_xlim(1, 24)
    line_axes(ax, "Pacific hour ending", "Mean demand (1,000 MWh)", 4)
    save(fig, "season")

    matrix = data.groupby(["month", "clock_hour"]).demand_clean_mwh.mean().unstack()
    fig, ax = plt.subplots(figsize=(3.15, 2.35), layout="constrained")
    image = ax.imshow(matrix.values / 1000, aspect="auto", cmap="Blues", vmin=19, vmax=38)
    ax.set(xlabel="Pacific hour ending", ylabel="Month")
    ax.set_xticks([0, 5, 11, 17, 23], ["1", "6", "12", "18", "24"])
    ax.set_yticks(range(12), ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])
    cbar = fig.colorbar(image, ax=ax, fraction=.045, pad=.035, ticks=[20, 24, 28, 32, 36])
    cbar.set_label("Mean demand (1,000 MWh)")
    save(fig, "heatmap")

    fig, ax = plt.subplots(figsize=(3.15, 3.15))
    ax.set(xlim=(0, 3.15), ylim=(0, 3.15))
    ax.axis("off")
    stages = [
        ("1  Data acquisition", "EIA-930 CISO hourly data, 2019–2025"),
        ("2  Data preparation", "UTC audit, target mask, lags and summaries"),
        ("3  Modeling", "Annual validation; naive, ridge, forest, boosting"),
        ("4  Evaluation", "Retrospective 2025 hourly and peak errors"),
        ("5  Project artifact", "Historical explorer with limitations"),
    ]
    for i, ((title, detail), y) in enumerate(zip(stages, [2.67, 2.03, 1.39, .75, .11])):
        ax.add_patch(plt.Rectangle((.18, y), 2.79, .43, facecolor="#EFF4FA", edgecolor="#4B647D", lw=.8))
        ax.text(.30, y + .30, title, fontsize=8.3, fontweight="bold", color=navy, va="center")
        ax.text(.30, y + .12, detail, fontsize=7.25, color=navy, va="center")
        if i < 4:
            ax.annotate("", xy=(1.575, y - .18), xytext=(1.575, y - .025), arrowprops=dict(arrowstyle="->", lw=.8, color="#4B647D"))
    fig.tight_layout(pad=0)
    save(fig, "pipeline")

    predictions = pd.read_csv(OUT / "test_predictions.csv", parse_dates=["utc_time"])
    peak = predictions.target.idxmax()
    peak_day = predictions.loc[peak, "operating_date"]
    day = predictions.loc[predictions.operating_date.eq(peak_day)].copy()
    baseline = data.set_index("utc_time").lag_blend
    day["Three-lag baseline"] = day.utc_time.map(baseline)
    day["hour"] = day.utc_time.dt.tz_convert("America/Los_Angeles").dt.hour.replace(0, 24)
    fig, ax = plt.subplots(figsize=(3.15, 1.87), layout="constrained")
    for column, label, color, linestyle in (
        ("target", "Observed", navy, "-"), ("Random forest", "Forest", blue, "--"),
        ("Three-lag baseline", "Three-lag baseline", orange, ":"),
    ):
        ax.plot(day.hour, day[column] / 1000, label=label, color=color,
                linestyle=linestyle, lw=1.35)
    ax.scatter(day.loc[peak, "hour"], day.loc[peak, "target"] / 1000,
               color=navy, s=11, zorder=3)
    ax.set_xlim(1, 24)
    ax.set_xticks([1, 6, 12, 18, 24])
    line_axes(ax, "Pacific hour ending", "Demand (1,000 MWh)", 3)
    save(fig, "peak")

    g = pd.read_csv(OUT / "grouped_permutation.csv")
    l = pd.read_csv(OUT / "local_sensitivity.csv")
    short = {"Demand lags": "Demand lags", "Recent demand summaries": "Recent summaries", "Hour of day": "Clock hour", "Week and holidays": "Week/holidays", "Annual cycle": "Annual cycle"}
    g["label"], l["label"] = g.group.map(short), l.group.map(short)
    fig, axes = plt.subplots(2, 1, figsize=(3.15, 3.65), layout="constrained")
    g = g.sort_values("mae_increase")
    axes[0].barh(g.label, g.mae_increase, color=blue, xerr=g.repeat_sd,
                 error_kw={"elinewidth": .8, "capsize": 2})
    axes[0].set_title("A  Grouped permutation", loc="left", fontweight="bold")
    axes[0].set_xlabel("Increase in forest MAE (MWh)")
    l = l.sort_values("prediction_change")
    axes[1].barh(l.label, l.prediction_change, color=np.where(l.prediction_change >= 0, blue, orange))
    axes[1].axvline(0, color="#40546A", lw=.6)
    axes[1].set_title("B  Local group replacement", loc="left", fontweight="bold")
    axes[1].set_xlabel("Change in predicted demand (MWh)")
    axes[1].set_xticks([-12000, -8000, -4000, 0, 2000], ["−12k", "−8k", "−4k", "0", "2k"])
    for axis in axes:
        axis.spines[["top", "right"]].set_visible(False)
        axis.grid(axis="x", color="#D9E1E8", lw=.5)
        axis.set_axisbelow(True)
    axes[0].xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:,.0f}"))
    save(fig, "explain")
    return paths


def main(template_path=TEMPLATE):
    source = Document(LEGACY)
    template_path = Path(template_path)
    if not template_path.exists():
        raise FileNotFoundError(f"official article template not found: {template_path}")
    doc = Document(template_path)
    original_section_properties = doc._element.body.findall(".//" + qn("w:sectPr"))
    footer_references = [
        deepcopy(node)
        for node in original_section_properties[0].findall(qn("w:footerReference"))
    ]
    for child in list(doc._element.body):
        if child.tag != qn("w:sectPr"):
            doc._element.body.remove(child)
    set_columns(doc.sections[0], 1)
    set_geometry(doc.sections[0], title=True)

    p = doc.add_paragraph(style="DocHead")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Forecasting California's Day-Ahead Electricity Demand")
    r.bold = True
    tint(r, BLACK)
    p = doc.add_paragraph(style="Normal")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tint(p.add_run("A Machine-Learning Decision-Support Tool for Peak-Load Planning"), BLACK)

    author_section = doc.add_section(WD_SECTION.CONTINUOUS)
    set_columns(author_section, 1)
    set_geometry(author_section)
    authors = [("Franky Hernandez", "franciscohernandez@sandiego.edu"), ("Jun Sik Ryu", "junsikryu@sandiego.edu"), ("Nikita Rogers", "nikitarogers@sandiego.edu")]
    author_block(doc, authors)

    article_section = doc.add_section(WD_SECTION.CONTINUOUS)
    set_columns(article_section, 2)
    set_geometry(article_section)

    summary = json.loads((OUT / "summary.json").read_text())
    selection = json.loads((OUT / "selection.json").read_text())
    audit = json.loads((OUT / "modeling_audit.json").read_text())
    scores = pd.read_csv(OUT / "model_scores.csv")
    validation = pd.read_csv(OUT / "validation_scores.csv")
    protocol = json.loads((OUT / "protocol.json").read_text())
    audit_scores = pd.read_csv(OUT / "modeling_audit_scores.csv")

    def score(model, partition):
        return scores[(scores.model == model) & (scores.partition == partition)].iloc[0]

    weekly, ridge = score("Weekly naive", "Test 2025"), score("Ridge", "Test 2025")
    forest, boosting = score("Random forest", "Test 2025"), score("Gradient boosting", "Test 2025")
    train_forest = score("Random forest", "Train (apparent)")
    audit_row = lambda name: audit_scores[(audit_scores.year == 2025) & (audit_scores.model == name)].iloc[0]
    three_lag = audit_row("Three-lag baseline")
    enhanced = audit_row("Boosting with buffered raw history and added features")
    eia = audit_row("EIA published forecast (different timing)")
    forest_common = audit_row("Random forest (EIA common rows)")

    major(doc, "Abstract")
    body(doc, "This study evaluates whether historical demand and calendar information can support transparent day-ahead electricity-demand planning in the California Independent System Operator footprint. The analysis audits 61,368 hourly records from 2019–2025, constructs predictors available at a noon prior-day cutoff, and compares a weekly seasonal-naive baseline, ridge regression, random forest, and histogram gradient boosting under expanding annual validation. The original protocol selected random forest, which achieved a retrospective 2025 mean absolute error of 1,066 MWh, compared with 1,567 MWh for the weekly baseline and 1,305 MWh for a stronger three-lag audit baseline. Daily peak magnitude and timing also improved over the weekly baseline, but large underprediction on the highest-demand days limits operational readiness. The resulting historical explorer is therefore positioned as a reproducible decision-support and diagnostic artifact rather than a real-time grid scheduling system.", BLUE)
    major(doc, "Keywords")
    body(doc, "California electricity demand; day-ahead forecasting; time-series regression; random forest; model evaluation", BLUE, italic=True)

    major(doc, "Introduction")
    body(doc, legacy(source, 6))
    intro = legacy(source, 7).replace("with 2025 reserved as an untouched final holdout if the data audit supports this division.", "with 2025 used for retrospective assessment after validation-based model selection. Earlier exploratory work examined 2025, so this period is not an untouched prospective holdout.")
    body(doc, intro, BLUE)
    major(doc, "Background")
    for i in range(9, 12):
        body(doc, legacy(source, i))
    objectives = legacy(source, 12).replace(
        "Chronological development periods will be used for model selection, with 2025 reserved as an untouched final holdout if the data audit supports this division.",
        "Chronological development periods were used for model selection, with 2025 used for retrospective assessment after the validation design was fixed.",
    ).replace("held-out evaluation", "retrospective evaluation")
    body(doc, objectives, BLUE)
    major(doc, "Literature Review")
    body(doc, legacy(source, 14))
    for heading, indices in ((15, (16, 17)), (18, (19, 20)), (21, (22, 23, 24))):
        subhead(doc, legacy(source, heading))
        for i in indices:
            body(doc, legacy(source, i))

    major(doc, "Data Understanding")
    subhead(doc, "Data Summary")
    body(doc, legacy(source, 28))
    body(doc, legacy(source, 29))
    table_caption(doc, 1, "Variables Used in Data Understanding and Modeling")
    rows = []
    for i, row in enumerate(source.tables[1].rows[1:], 1):
        values = [c.text.strip() for c in row.cells]
        if i == 3:
            values = ["Raw and adjusted demand", "Target / history", "Eligible raw observations are the supervised target; cleaned adjusted demand supplies lagged history features."]
        rows.append([f"{values[0]}\n({values[1]})", values[2]])
    compact_table(doc, ["Variable and role", "Definition and use"], rows, [1.0, 2.1])

    subhead(doc, "Exploratory Data Analysis")
    body(doc, legacy(source, 32))
    table_caption(doc, 2, "Data Quality Audit and Treatment")
    rows = []
    for row in source.tables[2].rows[1:]:
        issue, count, share, treatment = [c.text.strip() for c in row.cells]
        rows.append([issue, f"{count}\n{share}", treatment])
    compact_table(doc, ["Issue", "Count / share", "Treatment"], rows, [.85, .58, 1.67])
    body(doc, legacy(source, 34))

    with TemporaryDirectory(prefix="article-") as tmp:
        figures = build_column_figures(Path(tmp))
        body(doc, legacy(source, 38))
        figure_caption(doc, 1, "CISO Daily Demand from 2019 Through 2025")
        picture(doc, figures["daily"])
        note(doc, FIGURE_NOTES[1], new=True)
        body(doc, FIGURE_CALLOUTS[2], BLUE)
        figure_caption(doc, 2, "Average Hourly Demand by Season")
        picture(doc, figures["season"])
        note(doc, FIGURE_NOTES[2], new=True)
        body(doc, FIGURE_CALLOUTS[3], BLUE)
        figure_caption(doc, 3, "Mean Demand by Month and Pacific Clock Hour")
        picture(doc, figures["heatmap"])
        note(doc, FIGURE_NOTES[3], new=True)
        body(doc, legacy(source, 45))

        major(doc, "Methodology")
        body(doc, FIGURE_CALLOUTS[4], BLUE)
        figure_caption(doc, 4, "End-to-End Forecasting and Evaluation Pipeline", new=True)
        picture(doc, figures["pipeline"])
        note(doc, FIGURE_NOTES[4], new=True)
        subhead(doc, "Data Preparation")
        body(doc, legacy(source, 48))
        preparation_history = legacy(source, 49).replace(
            "Model development will use 2019–2023 for initial training, 2024 for chronological validation and tuning, and 2025 as the untouched final holdout. Expanding or blocked validation will preserve time order, and no transformation will be fitted on validation or holdout data.",
            "Model development uses expanding annual validation across 2022–2024 followed by retrospective assessment in 2025. Scaling and imputation parameters are estimated inside each training window, and no transformation is fitted on validation or assessment data.",
        )
        body(doc, preparation_history, BLUE)
        body(doc, legacy(source, 50).replace("and will include a sensitivity check that excludes transition days.", "and include an hourly-error sensitivity check excluding transition days."), BLUE)
        body(doc, "The full-history workbook is a revised retrospective source rather than a publication-vintage archive. EIA describes actual demand as typically available about one hour after the operating interval and its public day-ahead forecast as released on the target-day morning. The project’s noon prior-day cutoff therefore excludes the EIA forecast as a predictor and uses it only as a separately timed retrospective reference (U.S. Energy Information Administration, n.d.).", BLUE)

        subhead(doc, "Feature Engineering")
        body(doc, legacy(source, 52))
        table_caption(doc, 3, "Engineered Feature Groups")
        rows = []
        for row in source.tables[3].rows[1:]:
            group, fields, rationale = [c.text.strip() for c in row.cells]
            rows.append([f"{group}\n{fields}", rationale])
        compact_table(doc, ["Feature group and fields", "Rationale and availability"], rows, [1.25, 1.85])
        feature_text = legacy(source, 54).replace("The first 168 rows cannot contain every historical feature and are excluded from model fitting, leaving 61,200 feature-complete rows before the observed-target filter.", "The first 168 rows cannot contain every historical feature. Training-only median imputation supports ridge and random forest, while histogram gradient boosting handles missing predictors natively.")
        body(doc, feature_text, BLUE)

        subhead(doc, "Modeling", new=True)
        subhead(doc, "Prediction Task and Temporal Design", new=True, level=3)
        body(doc, "The supervised regression task predicts every hourly demand value for the next Pacific operating day using information available at noon on the preceding day. The hourly curve also determines each day’s maximum demand and the hour at which it occurs. Expanding-window validation treats 2022, 2023, and 2024 as separate annual assessment periods. Each model is fitted using only earlier complete operating days whose final UTC timestamp precedes the first forecast origin for that year; random shuffling is not used.", BLUE)
        body(doc, f"The final development fit contains {summary['train_rows']:,} eligible targets through {summary['train_end']}; the 2025 retrospective assessment contains {summary['test_valid']:,} eligible hourly targets. Daily peak metrics use {summary['test_days']} complete operating days. The test year had been examined during prior EDA, so the results are retrospective evidence rather than a genuinely untouched prospective test. No real-time reporting-delay or source-vintage archive is modeled, and operational claims require later prospective validation.", BLUE)
        body(doc, "The expanding annual scheme requires repeated model fits and therefore costs more than a single chronological split, but it better approximates deployment and exposes year-to-year variation. Three large annual folds were retained instead of a dense rolling-origin search to balance robustness and computational cost. The selected forest's annual validation MAE has a standard deviation of 8.9 MWh across the three folds; that stability is encouraging but does not replace evaluation across additional years or regimes.", BLUE)
        subhead(doc, "Models and Selection", new=True, level=3)
        body(doc, "The primary experiment compares four approaches. A weekly seasonal-naive baseline repeats demand from 168 hours earlier, with causal fallbacks when necessary. Ridge regression supplies an interpretable additive benchmark with training-only median imputation and standardization. A 100-tree random forest and histogram gradient boosting represent nonlinear interactions; forest inputs receive training-only imputation, while boosting handles missing predictors directly. Implementations use scikit-learn 1.8.0 and random seed 599 for the tree ensembles (Pedregosa et al., 2011).", BLUE)
        body(doc, "A limited development-only search compares ridge penalties of 1 and 100, random-forest minimum leaf sizes of 5 and 20, and boosting maximum leaf counts of 15 and 31. Boosting uses 200 iterations, learning rate 0.08, L2 regularization 1, and no automatic early stopping. Mean annual validation MAE selects both configuration and model. The selected settings are ridge alpha 100, forest leaf size 5, and boosting 31 leaves. Random forest has the lowest mean validation MAE (1,133.2 MWh), compared with 1,143.9 MWh for boosting, 1,239.4 MWh for ridge, and 1,789.4 MWh for weekly naive; it therefore remains the submitted protocol’s selected model.", BLUE)

        tuning = []
        labels = {"alpha": "Alpha", "min_samples_leaf": "Min leaf", "max_leaf_nodes": "Max leaves"}
        for model in ("Ridge", "Random forest", "Gradient boosting"):
            for ci, config in enumerate(protocol["configurations"][model]):
                mae = validation.loc[(validation.model == model) & (validation.config == ci), "mae"].mean()
                param, value = next(iter(config.items()))
                selected = selection["selected_configs"][model] == ci
                tuning.append([model.replace("Random forest", "Forest").replace("Gradient boosting", "Boosting"), f"{labels[param]} {value:g}{' *' if selected else ''}", f"{mae:,.1f}"])
        table_caption(doc, 4, "Hyperparameter Comparison Across Validation Years", new=True)
        compact_table(doc, ["Model", "Configuration", "Mean MAE"], tuning, [.88, 1.15, 1.07], new=True)
        note(doc, "Mean MAE is the unweighted average across 2022–2024. An asterisk identifies the selected setting; the narrow search does not establish a global optimum.", new=True)
        subhead(doc, "Project Artifact", new=True)
        body(doc, "The historical Streamlit explorer integrates observed and predicted hourly curves, daily peak comparisons, error summaries, model-selection evidence, and explicit data-quality notices. It supports review of the experiment and its failure cases; it does not issue real-time forecasts or dispatch instructions and is not validated for grid scheduling.", BLUE)

        major(doc, "Evaluation")
        subhead(doc, "Metrics, Success Criterion, and Generalization", new=True)
        body(doc, "Hourly MAE is the primary selection metric because it expresses average error in MWh. RMSE emphasizes large misses, and MAPE supports relative comparison because eligible demand is positive. Daily peak MAE compares predicted and observed maxima, while timing error measures the absolute distance between their earliest UTC occurrences. The team’s proposal defined success directionally: history-and-calendar models should outperform a seasonal-naive baseline on held-out data, judged using hourly errors and daily peak magnitude and timing; it did not specify a numeric acceptance margin.", BLUE)

        models = (("Weekly naive", "Weekly naive"), ("Ridge", "Ridge"), ("Random forest", "Forest"), ("Gradient boosting", "Boosting"))
        rows = []
        for full, short in models:
            for partition, split in (("Train (apparent)", "Train"), ("Test 2025", "2025")):
                s = score(full, partition)
                rows.append([f"{short}\n{split}", f"{int(s.n):,}", f"{s.mae:,.1f}", f"{s.rmse:,.1f}", f"{s.mape:.2f}"])
        fills = {}
        for column, metric in ((2, "mae"), (3, "rmse"), (4, "mape")):
            values = [getattr(score(full, "Test 2025"), metric) for full, _ in models]
            for row_number, value in zip((2, 4, 6, 8), values):
                fills[(row_number, column)] = GREEN if value == min(values) else RED if value == max(values) else (PALE_BLUE if row_number % 2 == 0 else "FFFFFF")
        table_caption(doc, 5, "Aligned Training and 2025 Assessment Errors", new=True)
        rows = [[row[0], row[2], row[3], row[4]] for row in rows]
        compact_table(doc, ["Model / split", "MAE", "RMSE", "MAPE %"], rows, [1.12, .68, .72, .58], new=True, fills={(r, c - 1): fill for (r, c), fill in fills.items() if c > 1})
        note(doc, "Training values are apparent fit errors, not cross-validation estimates. Green marks the lowest and red the highest 2025 value in each metric column.", new=True)

        rows, peak_values, timing_values = [], [], []
        for full, short in models:
            s = score(full, "Test 2025")
            rows.append([short, f"{s.peak_mae:,.1f}", f"{s.timing_mae:.2f}"])
            peak_values.append(s.peak_mae)
            timing_values.append(s.timing_mae)
        fills = {}
        for ri, (pv, tv) in enumerate(zip(peak_values, timing_values), 1):
            fills[(ri, 1)] = GREEN if pv == min(peak_values) else RED if pv == max(peak_values) else (PALE_BLUE if ri % 2 == 0 else "FFFFFF")
            fills[(ri, 2)] = GREEN if tv == min(timing_values) else RED if tv == max(timing_values) else (PALE_BLUE if ri % 2 == 0 else "FFFFFF")
        table_caption(doc, 6, "Daily Peak Errors in the 2025 Assessment", new=True)
        compact_table(doc, ["Model", "Peak MAE (MWh)", "Timing (h)"], rows, [1.05, 1.1, .95], new=True, fills=fills)
        note(doc, PEAK_TABLE_NOTE, new=True)

        hourly_gain = 100 * (weekly.mae - forest.mae) / weekly.mae
        stronger_gain = 100 * (three_lag.mae - forest.mae) / three_lag.mae
        body(doc, f"The directional hourly hypothesis is met retrospectively. Random forest reduces 2025 MAE by {hourly_gain:.1f}% relative to weekly naive and by {stronger_gain:.1f}% relative to a post hoc arithmetic mean of 48-, 168-, and 336-hour lags ({forest.mae:,.0f} versus {three_lag.mae:,.0f} MWh). It also improves daily peak MAE ({forest.peak_mae:,.0f} versus {weekly.peak_mae:,.0f} MWh) and timing error ({forest.timing_mae:.2f} versus {weekly.timing_mae:.2f} hours) over weekly naive. These gains satisfy the proposal’s directional criterion but do not establish operational readiness.", BLUE)
        forest_ci = summary["mae_95ci"]["Random forest"]
        boost_ci = summary["mae_95ci"]["Gradient boosting"]
        body(doc, f"A paired circular moving-block bootstrap resamples seven consecutive calendar days over 2,000 replicates. Forest MAE has a conditional 95% interval of {forest_ci[0]:,.0f}–{forest_ci[1]:,.0f} MWh and boosting has an interval of {boost_ci[0]:,.0f}–{boost_ci[1]:,.0f} MWh. The paired forest-minus-boosting interval is {audit['forest_minus_boosting_mae_interval'][0]:,.1f} to {audit['forest_minus_boosting_mae_interval'][1]:,.1f} MWh and includes zero, so the retrospective difference is not decisive. Forest’s apparent training MAE of {train_forest.mae:,.0f} MWh versus 2025 MAE of {forest.mae:,.0f} MWh also indicates a substantial generalization gap.", BLUE)
        body(doc, FIGURE_CALLOUTS[5], BLUE)
        figure_caption(doc, 5, "Observed and Forecast Demand on the Highest-Demand Assessment Day", new=True)
        picture(doc, figures["peak"])
        note(doc, FIGURE_NOTES[5], new=True)

        subhead(doc, "Failure Analysis and Model Explanation", new=True)
        body(doc, "Forest MAE ranges from 737 MWh in winter to 1,346 MWh in summer. The training-period 90th percentile of complete-day peaks is 38,752 MWh; on the 20 assessment days above that threshold, forest peak MAE rises to 3,415 MWh and average peak bias is −2,379 MWh. This underprediction at stressful times is consequential for planning. Weather forecasts, temperature interactions, and asymmetric loss are appropriate next experiments, but their operational value has not been established here.", BLUE)
        body(doc, "Sensitivity checks leave the average-error conclusion intact. Removing the two daylight-saving transition days gives forest MAE of 1,067 MWh over 8,663 hours; restoring one additional discontinuity-flagged target gives 1,068 MWh over 8,712 hours. These checks do not test retraining on unfiltered histories or prove that every excluded observation is erroneous.", BLUE)
        body(doc, FIGURE_CALLOUTS[6], BLUE)
        figure_caption(doc, 6, "Global Model Reliance and Local Sensitivity", new=True)
        picture(doc, figures["explain"])
        note(doc, FIGURE_NOTES[6], new=True)
        body(doc, EXPLANATION_INTERPRETATION, BLUE)

        subhead(doc, "Post Hoc Audit and External Context", new=True)
        body(doc, f"{REPRODUCIBILITY_SENTENCE} A conservative audit refit that uses raw in-range history, a two-hour availability buffer, no EIA-filled or centered-heuristic values in predictors, and the original boosting features/configuration yields 2025 MAE of 1,064.0 MWh. Adding a 336-hour lag, recent 24-hour change, and forecast lead lowers retrospective MAE to {enhanced.mae:,.1f} MWh and mean validation MAE to 1,101.5 MWh, with lower fold MAE than the submitted forest in all three annual validation periods. On the same 20 high-demand days, the enhanced model's peak MAE is 3,079 MWh and average peak bias is −2,318 MWh. Because this enhancement followed prior exposure to 2025, it is a candidate for future validation rather than a replacement for the original protocol’s random-forest selection.", BLUE)
        body(doc, f"On 8,663 common hourly rows, the EIA workbook's published forecast series has MAE of {eia.mae:,.0f} MWh compared with {forest_common.mae:,.0f} MWh for forest; on 360 common complete days, its peak MAE is {eia.peak_mae:,.0f} MWh compared with {forest_common.peak_mae:,.0f} MWh. This workbook series is not an as-issued forecast archive, has different timing and historical-vintage conditions, and may reflect different target-day information. It is therefore context rather than a fair model-selection comparison and was never used as a predictor.", BLUE)

    major(doc, "Acknowledgments")
    body(doc, "The authors used OpenAI ChatGPT and OpenAI Codex (OpenAI; https://chatgpt.com/ and https://openai.com/codex/) to support literature discovery, code development and debugging, methodological review, analytical cross-checking, figure and table planning, and drafting or revising portions of the Introduction, Data Understanding, Methodology, Modeling, Evaluation, and Acknowledgments sections. Exact model versions were not consistently recorded across all work sessions. Numerical claims in this milestone were checked against saved predictions, validation outputs, reproducibility code_library/tests, and independent rerun audits; citations and interpretations remain subject to team review. The tools did not approve the manuscript, and the authors retain responsibility for its methods, conclusions, and final submission.", BLUE)

    major(doc, "References")
    references = [(legacy(source, i), source.paragraphs[i]) for i in range(59, 70)]
    pedregosa = "Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., Blondel, M., Prettenhofer, P., Weiss, R., Dubourg, V., Vanderplas, J., Passos, A., Cournapeau, D., Brucher, M., Perrot, M., & Duchesnay, É. (2011). Scikit-learn: Machine learning in Python. Journal of Machine Learning Research, 12, 2825–2830. https://jmlr.org/papers/v12/pedregosa11a.html"
    references.append((pedregosa, None))
    for reference, source_paragraph in sorted(references, key=lambda item: item[0].casefold()):
        p = doc.add_paragraph(style="Normal")
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.left_indent = Inches(.5)
        p.paragraph_format.first_line_indent = Inches(-.5)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.keep_together = True
        if source_paragraph is not None:
            for source_run in source_runs_in_reading_order(source_paragraph):
                run = p.add_run(source_run.text)
                run.bold = source_run.bold
                run.italic = source_run.italic
                tint(run, BLACK)
        else:
            before, journal = reference.split("Journal of Machine Learning Research", 1)
            tint(p.add_run(before), BLUE)
            run = p.add_run("Journal of Machine Learning Research, 12")
            run.italic = True
            tint(run, BLUE)
            tint(p.add_run(journal.split(", 12", 1)[-1] if ", 12" in journal else journal), BLUE)

    for i, section in enumerate(doc.sections):
        if i:
            section.footer.is_linked_to_previous = True
    for footer_reference in footer_references:
        doc.sections[0]._sectPr.insert(0, deepcopy(footer_reference))
    if len(doc.sections) != 3:
        raise RuntimeError(f"expected 3 sections, found {len(doc.sections)}")
    apply_publication_spacing(doc)
    set_article_metadata(doc)
    DEST.mkdir(parents=True, exist_ok=True)
    doc.save(FINAL)
    print(FINAL)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--template",
        type=Path,
        default=TEMPLATE,
        help=f"path to the official article template (default: {TEMPLATE})",
    )
    parser.add_argument(
        "--figures-dir",
        type=Path,
        help="export only the six manuscript figures to this directory",
    )
    args = parser.parse_args()
    if args.figures_dir is not None:
        args.figures_dir.mkdir(parents=True, exist_ok=True)
        for path in build_column_figures(args.figures_dir).values():
            print(path)
    else:
        main(args.template)
