"""Create a concise PowerPoint presentation from the cleaned database
and charts."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parent
DATABASE = ROOT / "transport.db"
CHARTS = ROOT / "static" / "charts"
PHOTOS = ROOT / "static" / "photos"
OUTPUT = ROOT / "Public_Transportation_Analysis.pptx"
INK = RGBColor(23, 47, 54)
TEAL = RGBColor(23, 107, 112)
MUTED = RGBColor(94, 120, 124)
CORAL = RGBColor(237, 119, 90)
GOLD = RGBColor(249, 194, 79)
PALE_TEAL = RGBColor(222, 241, 238)


def get_metadata(connection: sqlite3.Connection) -> dict[str, str]:
    return dict(connection.execute(
        "SELECT metric, value FROM project_metadata"))


def add_title(slide, title: str, subtitle: str = "") -> None:
    box = slide.shapes.add_textbox(
        Inches(0.65), Inches(0.4), Inches(12), Inches(0.75))
    paragraph = box.text_frame.paragraphs[0]
    paragraph.text = title
    paragraph.font.name = "Aptos Display"
    paragraph.font.size = Pt(28)
    paragraph.font.bold = True
    paragraph.font.color.rgb = INK
    if subtitle:
        sub = slide.shapes.add_textbox(
            Inches(0.68), Inches(1.12), Inches(11.9), Inches(0.45))
        p = sub.text_frame.paragraphs[0]
        p.text = subtitle
        p.font.name = "Aptos"
        p.font.size = Pt(12)
        p.font.color.rgb = MUTED


def add_bullets(
    slide,
    items: list[str],
    left=0.9,
    top=1.9,
    width=11.5,
    height=4.8,
    size=21,
) -> None:
    box = slide.shapes.add_textbox(
        Inches(left), Inches(top), Inches(width), Inches(height))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    for index, text in enumerate(items):
        paragraph = (
            frame.paragraphs[0]
            if index == 0
            else frame.add_paragraph()
        )
        paragraph.text = f"- {text}"
        paragraph.font.name = "Aptos"
        paragraph.font.size = Pt(size)
        paragraph.font.color.rgb = INK
        paragraph.space_after = Pt(17)


def add_chart(slide, name: str, left: float, top: float, width: float) -> None:
    path = CHARTS / name
    if not path.is_file():
        raise FileNotFoundError(f"Generate chart first: {path}")
    slide.shapes.add_picture(str(path), Inches(
        left), Inches(top), width=Inches(width))


def add_photo(slide, name: str, left: float, top: float, width: float) -> None:
    path = PHOTOS / name
    if not path.is_file():
        raise FileNotFoundError(f"Add the credited photo first: {path}")
    slide.shapes.add_picture(str(path), Inches(
        left), Inches(top), width=Inches(width))


def add_example_metric(
    slide,
    left: float,
    top: float,
    value: str,
    label: str,
    color: RGBColor,
) -> None:
    card = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE,
        Inches(left),
        Inches(top),
        Inches(4.35),
        Inches(0.72),
    )
    card.fill.solid()
    card.fill.fore_color.rgb = color
    card.line.fill.background()

    value_box = slide.shapes.add_textbox(
        Inches(left + 0.12),
        Inches(top + 0.08),
        Inches(1.25),
        Inches(0.52),
    )
    value_paragraph = value_box.text_frame.paragraphs[0]
    value_paragraph.text = value
    value_paragraph.font.name = "Aptos Display"
    value_paragraph.font.size = Pt(19)
    value_paragraph.font.bold = True
    value_paragraph.font.color.rgb = INK

    label_box = slide.shapes.add_textbox(
        Inches(left + 1.4),
        Inches(top + 0.12),
        Inches(2.8),
        Inches(0.48),
    )
    label_paragraph = label_box.text_frame.paragraphs[0]
    label_paragraph.text = label
    label_paragraph.font.name = "Aptos"
    label_paragraph.font.size = Pt(11)
    label_paragraph.font.color.rgb = INK


def main() -> None:
    if not DATABASE.is_file():
        raise FileNotFoundError(
            "Run clean_data.py before creating the presentation.")
    connection = sqlite3.connect(DATABASE)
    try:
        metadata = get_metadata(connection)
        date_range = connection.execute(
            "SELECT MIN(operating_date), MAX(operating_date) "
            "FROM daily_summary"
        ).fetchone()
        peak_hour = connection.execute(
            "SELECT operating_hour, avg_passengers "
            "FROM hourly_summary "
            "ORDER BY avg_passengers DESC LIMIT 1"
        ).fetchone()
        top_line = connection.execute(
            "SELECT line_id, avg_passengers, observation_count "
            "FROM line_summary WHERE observation_count >= 1000 "
            "ORDER BY avg_passengers DESC LIMIT 1"
        ).fetchone()
        top_stop = connection.execute(
            "SELECT stop_id, avg_passengers, observation_count "
            "FROM stop_summary WHERE observation_count >= 1000 "
            "ORDER BY avg_passengers DESC LIMIT 1"
        ).fetchone()
        directions = connection.execute(
            "SELECT trip_direction, avg_passengers "
            "FROM direction_summary ORDER BY trip_direction"
        ).fetchall()
    finally:
        connection.close()

    presentation = Presentation()
    presentation.slide_width = Inches(13.333)
    presentation.slide_height = Inches(7.5)
    blank = presentation.slide_layouts[6]

    slide = presentation.slides.add_slide(blank)
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = RGBColor(12, 67, 73)
    title_box = slide.shapes.add_textbox(
        Inches(0.9), Inches(1.4), Inches(11.4), Inches(2.2))
    title_frame = title_box.text_frame
    title_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = title_frame.paragraphs[0]
    p.text = "Public Transportation\nData Analysis"
    p.font.name = "Aptos Display"
    p.font.size = Pt(38)
    p.font.bold = True
    p.font.color.rgb = RGBColor(243, 250, 246)
    sub = slide.shapes.add_textbox(
        Inches(0.95), Inches(4.05), Inches(10.5), Inches(0.7))
    p = sub.text_frame.paragraphs[0]
    p.text = "FDE Mini Project · Project 21"
    p.font.size = Pt(20)
    p.font.color.rgb = RGBColor(167, 214, 198)
    team_box = slide.shapes.add_textbox(
        Inches(0.95), Inches(5.55), Inches(11.4), Inches(1.0))
    team_frame = team_box.text_frame
    team_label = team_frame.paragraphs[0]
    team_label.text = "TEAM MEMBERS · SECTION 5"
    team_label.font.name = "Aptos"
    team_label.font.size = Pt(11)
    team_label.font.bold = True
    team_label.font.color.rgb = RGBColor(167, 214, 198)
    team_names = team_frame.add_paragraph()
    team_names.text = "N. Varshini  |  V. Praharsha"
    team_names.font.name = "Aptos"
    team_names.font.size = Pt(16)
    team_names.font.color.rgb = RGBColor(243, 250, 246)

    slide = presentation.slides.add_slide(blank)
    add_title(
        slide,
        "Project objective",
        (
            "Understand how passenger loads vary across operating times, "
            "lines, stops and directions."
        ),
    )
    add_bullets(slide, [
        (
            "Explore passenger-demand patterns in the supplied "
            "public-transport records."
        ),
        (
            "Clean the data, preserve meaningful peaks, and store the result "
            "in SQLite."
        ),
        (
            "Use SQL and Matplotlib to surface descriptive insights in an "
            "interactive web dashboard."
        ),
        (
            "Support exploration—not claim causes or infer location names "
            "absent from the source."
        ),
    ])

    slide = presentation.slides.add_slide(blank)
    add_title(
        slide,
        "Dataset at a glance",
        f"Supplied Parquet dataset · {date_range[0]} to {date_range[1]}",
    )
    add_bullets(slide, [
        (
            f"Raw size: {int(metadata['source_rows']):,} rows and "
            "19 source columns."
        ),
        (
            f"Cleaned records: {int(metadata['cleaned_rows']):,}; "
            f"{int(metadata['duplicate_rows_removed']):,} "
            "exact duplicates removed."
        ),
        (
            f"{int(metadata['operating_days']):,} operating dates and "
            f"{int(metadata['active_lines']):,} distinct line IDs."
        ),
        (
            "Key fields: operating day, line ID, stop ID, departure time, "
            "direction, vehicle seats and passengers."
        ),
        (
            "Passenger values are stop-level observations; the dataset does "
            "not identify unique people or provide stop names/coordinates."
        ),
    ], size=19)

    slide = presentation.slides.add_slide(blank)
    add_title(slide, "Data preparation methodology",
              "Cleaning decisions are reproducible in clean_data.py.")
    add_bullets(slide, [
        (
            "Parsed operating dates and derived ISO date, hour-of-day and "
            "vehicle load factor fields."
        ),
        (
            "Removed exact duplicate rows; converted infinite values and "
            "invalid seat/passenger values to missing."
        ),
        (
            f"Median-imputed "
            f"{int(metadata['missing_numeric_values_imputed']):,} missing "
            "numeric values after duplicate removal."
        ),
        (
            f"Flagged {int(metadata['passenger_outliers_flagged']):,} "
            "passenger outliers above the Tukey fence "
            f"({float(metadata['passenger_outlier_fence']):.1f}); "
            "retained them as possible real peaks."
        ),
        (
            "All source dimensions are numeric IDs or time fields, so no "
            "additional categorical encoding was needed."
        ),
    ], size=18)

    slide = presentation.slides.add_slide(blank)
    add_title(slide, "Implementation")
    add_bullets(slide, [
        (
            "Data layer: pandas + PyArrow load and clean the provided "
            "Parquet source."
        ),
        (
            "Database: SQLite stores the cleaned row-level dataset and "
            "compact daily, monthly, hourly, line, stop and direction "
            "summaries."
        ),
        (
            "Analysis: six SQL insight queries cover temporal trends, busy "
            "hours, route/stop rankings, direction comparisons and outliers."
        ),
        (
            "Backend: Flask serves summary data and renders server-side "
            "SQL results."
        ),
        (
            "Frontend: responsive charts, date/line/stop filters, searchable "
            "rankings, CSV export and four color themes."
        ),
    ], size=19)

    slide = presentation.slides.add_slide(blank)
    add_title(
        slide,
        "When is demand highest?",
        (
            "Hourly and monthly passenger averages are weighted by "
            "observation counts."
        ),
    )
    add_chart(slide, "hourly_load.png", 0.65, 1.55, 6.1)
    add_chart(slide, "monthly_trend.png", 6.65, 1.55, 6.0)
    text = slide.shapes.add_textbox(
        Inches(1.0), Inches(6.5), Inches(11.3), Inches(0.45))
    p = text.text_frame.paragraphs[0]
    p.text = (
        f"Highest average load occurs around {peak_hour[0]:02d}:00 "
        f"({peak_hour[1]:.1f} passengers per stop observation)."
    )
    p.alignment = PP_ALIGN.CENTER
    p.font.size = Pt(15)
    p.font.color.rgb = TEAL

    slide = presentation.slides.add_slide(blank)
    add_title(slide, "Where are average loads highest?",
              "Rankings require at least 1,000 observations per line or stop.")
    add_chart(slide, "top_lines.png", 0.75, 1.45, 6.0)
    add_chart(slide, "top_stops.png", 6.55, 1.45, 6.0)
    add_bullets(
        slide,
        [
            (
                f"Highest ranked line: {top_line[0]} "
                f"(average {top_line[1]:.1f} passengers per stop observation)."
            ),
            (
                f"Highest ranked stop ID: {top_stop[0]} "
                f"(average {top_stop[1]:.1f})."
            ),
        ],
        left=1.05,
        top=6.0,
        height=1.0,
        size=15,
    )

    slide = presentation.slides.add_slide(blank)
    add_title(slide, "Direction comparison and outcomes",
              "Seat utilization = passenger count ÷ recorded vehicle seats.")
    add_chart(slide, "direction_utilization.png", 0.75, 1.55, 5.7)
    direction_text = ", ".join(
        f"Direction {item[0]}: {item[1]:.1f}" for item in directions)
    add_bullets(slide, [
        f"Average passengers per stop observation — {direction_text}.",
        (
            "The dashboard surfaces time periods and parts of the network "
            "for further service-planning review."
        ),
        (
            "Observed associations are descriptive; service frequency, "
            "geography and causal explanations are not present in the "
            "supplied dataset."
        ),
        (
            "Local demo URL: http://127.0.0.1:5000 "
            "(deployment requires a hosting provider)."
        ),
    ], left=6.6, top=2.0, width=5.6, height=4.7, size=17)

    slide = presentation.slides.add_slide(blank)
    add_title(
        slide,
        "Real-life example: plan for the afternoon peak",
        (
            "Illustrative service-planning scenario; the photos are not "
            "from the source dataset."
        ),
    )
    add_photo(slide, "london_bus.jpg", 0.65, 1.85, 3.55)
    add_photo(slide, "seattle_city_bus.jpg", 4.35, 1.85, 3.55)

    for left, text in (
        (0.65, "London street bus"),
        (4.35, "Seattle city bus, 1953"),
    ):
        caption = slide.shapes.add_textbox(
            Inches(left),
            Inches(4.65),
            Inches(3.55),
            Inches(0.28),
        )
        paragraph = caption.text_frame.paragraphs[0]
        paragraph.text = text
        paragraph.font.name = "Aptos"
        paragraph.font.size = Pt(10)
        paragraph.font.color.rgb = MUTED

    heading = slide.shapes.add_textbox(
        Inches(8.15),
        Inches(1.78),
        Inches(4.35),
        Inches(0.32),
    )
    heading_paragraph = heading.text_frame.paragraphs[0]
    heading_paragraph.text = "What the dataset highlights"
    heading_paragraph.font.name = "Aptos Display"
    heading_paragraph.font.size = Pt(16)
    heading_paragraph.font.bold = True
    heading_paragraph.font.color.rgb = TEAL

    add_example_metric(
        slide,
        8.15,
        2.2,
        f"{peak_hour[0]:02d}:00",
        f"busiest hour · {peak_hour[1]:.1f} avg passengers",
        GOLD,
    )
    add_example_metric(
        slide,
        8.15,
        3.05,
        f"Line {top_line[0]}",
        f"{top_line[1]:.1f} avg · {top_line[2]:,} observations",
        PALE_TEAL,
    )
    add_example_metric(
        slide,
        8.15,
        3.9,
        f"Stop {top_stop[0]}",
        f"{top_stop[1]:.1f} avg · {top_stop[2]:,} observations",
        CORAL,
    )
    action = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE,
        Inches(0.65),
        Inches(5.05),
        Inches(11.85),
        Inches(0.88),
    )
    action.fill.solid()
    action.fill.fore_color.rgb = TEAL
    action.line.fill.background()
    action_text = slide.shapes.add_textbox(
        Inches(0.88),
        Inches(5.2),
        Inches(11.4),
        Inches(0.55),
    )
    action_paragraph = action_text.text_frame.paragraphs[0]
    action_paragraph.text = (
        "Practical next step: validate with local counts, review "
        "peak-hour capacity, then measure again after any service change."
    )
    action_paragraph.font.name = "Aptos"
    action_paragraph.font.size = Pt(15)
    action_paragraph.font.bold = True
    action_paragraph.font.color.rgb = RGBColor(255, 255, 255)

    credits = slide.shapes.add_textbox(
        Inches(0.7),
        Inches(6.08),
        Inches(12),
        Inches(1.0),
    )
    credits_frame = credits.text_frame
    credits_frame.word_wrap = True
    credit_lines = (
        (
            "Photos: “Knightsbridge, London” by Nick-K (Nikos Koutoulas), "
            "CC BY 2.0; “City bus, 1953” by Seattle Municipal Archives, "
            "CC BY 2.0."
        ),
        "Sources: flickr.com/photos/33284937@N04/8634743968 and "
        "flickr.com/photos/24256351@N04/2859835729 · "
        "creativecommons.org/licenses/by/2.0/",
        (
            "Example values are descriptive signals only; the dataset "
            "contains no verified stop names, locations, schedules, or "
            "causal evidence."
        ),
    )
    for index, text in enumerate(credit_lines):
        paragraph = (
            credits_frame.paragraphs[0]
            if index == 0
            else credits_frame.add_paragraph()
        )
        paragraph.text = text
        paragraph.font.name = "Aptos"
        paragraph.font.size = Pt(8)
        paragraph.font.color.rgb = MUTED

    slide = presentation.slides.add_slide(blank)
    add_title(
        slide,
        "Dashboard overview",
        (
            "The live dashboard combines filters, key metrics, charts, "
            "and ranked results."
        ),
    )
    filter_cards = (
        ("DATE RANGE", "Choose start and end dates", PALE_TEAL),
        ("LINE", "Select a route or all lines", GOLD),
        ("STOP", "Select a stop or all stops", RGBColor(252, 228, 219)),
        ("ACTIONS", "Apply filters · Download CSV", RGBColor(225, 232, 247)),
    )
    card_width = 2.88
    for index, (label, value, color) in enumerate(filter_cards):
        left = 0.65 + index * 3.05
        card = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE,
            Inches(left),
            Inches(1.65),
            Inches(card_width),
            Inches(0.62),
        )
        card.fill.solid()
        card.fill.fore_color.rgb = color
        card.line.fill.background()
        text_box = slide.shapes.add_textbox(
            Inches(left + 0.12),
            Inches(1.72),
            Inches(card_width - 0.24),
            Inches(0.49),
        )
        frame = text_box.text_frame
        frame.clear()
        label_paragraph = frame.paragraphs[0]
        label_paragraph.text = label
        label_paragraph.font.name = "Aptos"
        label_paragraph.font.size = Pt(8)
        label_paragraph.font.bold = True
        label_paragraph.font.color.rgb = TEAL
        value_paragraph = frame.add_paragraph()
        value_paragraph.text = value
        value_paragraph.font.name = "Aptos"
        value_paragraph.font.size = Pt(9)
        value_paragraph.font.color.rgb = INK

    chart_cards = (
        ("monthly_trend.png", 0.65, 2.48, 3.82, 1.82, 3.48),
        ("hourly_load.png", 4.75, 2.48, 3.82, 1.82, 3.48),
        ("top_lines.png", 8.85, 2.48, 3.82, 1.82, 3.48),
        ("top_stops.png", 1.05, 4.48, 5.3, 2.55, 4.5),
        ("direction_utilization.png", 6.98, 4.48, 5.3, 2.55, 4.35),
    )
    for name, left, top, width, height, image_width in chart_cards:
        card = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE,
            Inches(left),
            Inches(top),
            Inches(width),
            Inches(height),
        )
        card.fill.solid()
        card.fill.fore_color.rgb = RGBColor(248, 250, 250)
        card.line.color.rgb = PALE_TEAL
        add_chart(
            slide,
            name,
            left + (width - image_width) / 2,
            top + 0.06,
            image_width,
        )

    note = slide.shapes.add_textbox(
        Inches(0.75),
        Inches(7.05),
        Inches(11.9),
        Inches(0.2),
    )
    note_paragraph = note.text_frame.paragraphs[0]
    note_paragraph.text = (
        "Presentation preview is static; date, line, and stop filters "
        "are interactive in the web dashboard."
    )
    note_paragraph.font.name = "Aptos"
    note_paragraph.font.size = Pt(8)
    note_paragraph.font.italic = True
    note_paragraph.font.color.rgb = MUTED

    slide = presentation.slides.add_slide(blank)
    add_title(
        slide,
        "Project completion checklist",
        "All local review and submission checks are complete.",
    )
    add_bullets(slide, [
        "Verified all five dashboard charts render without overflow.",
        (
            "Tested filters, CSV export, ranking search, navigation, and "
            "theme switching."
        ),
        "Checked dashboard statistics against the SQLite row-level records.",
        (
            "Tested the Flask page, JSON API, health check, and "
            "invalid-filter responses."
        ),
        "Prepared the final presentation and downloadable source package.",
        "Completed the final review of the dashboard and submission files.",
        (
            "Public hosting is not configured; it was not required for "
            "this local submission."
        ),
    ], size=18)

    for slide in presentation.slides:
        if slide is not presentation.slides[0]:
            band = slide.shapes.add_shape(
                MSO_SHAPE.RECTANGLE,
                Inches(0),
                Inches(7.34),
                Inches(13.333),
                Inches(0.16),
            )
            band.fill.solid()
            band.fill.fore_color.rgb = TEAL
            band.line.fill.background()

    presentation.save(OUTPUT)
    print(f"Created presentation: {OUTPUT}")


if __name__ == "__main__":
    main()
