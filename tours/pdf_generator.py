import io
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    HRFlowable,
)
from .services import CURRENCY_SYMBOLS


def generate_booking_voucher_pdf(booking, tour_days) -> bytes:
    """
    Generates a styled PDF Travel Voucher & 7-Day Norway Itinerary in memory
    using ReportLab Platypus. Returns raw PDF bytes.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title=f"Norway Tour Voucher - {booking.booking_reference}",
        author="Nordic Fjord Odyssey Travel Agency",
    )

    styles = getSampleStyleSheet()
    fjord_navy = colors.HexColor("#0F2537")
    emerald_teal = colors.HexColor("#1B6B7A")
    slate_gray = colors.HexColor("#4A5568")
    light_bg = colors.HexColor("#F4F8F9")
    accent_gold = colors.HexColor("#D97706")

    agency_style = ParagraphStyle(
        "AgencyHeader",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=10,
        leading=13,
        textColor=emerald_teal,
        spaceAfter=2,
    )
    title_style = ParagraphStyle(
        "DocTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=18,
        leading=22,
        textColor=fjord_navy,
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "DocSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica-Oblique",
        fontSize=10,
        leading=14,
        textColor=slate_gray,
        spaceAfter=10,
    )
    section_heading = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=13,
        leading=16,
        textColor=fjord_navy,
        spaceBefore=10,
        spaceAfter=6,
    )
    day_title_style = ParagraphStyle(
        "DayTitle",
        parent=styles["Heading3"],
        fontName="Helvetica-Bold",
        fontSize=10.5,
        leading=14,
        textColor=emerald_teal,
        spaceBefore=6,
        spaceAfter=2,
    )
    body_style = ParagraphStyle(
        "BodySmall",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#1F2937"),
        spaceAfter=4,
    )
    footer_style = ParagraphStyle(
        "FooterNote",
        parent=styles["Normal"],
        fontName="Helvetica-Oblique",
        fontSize=8,
        leading=11,
        textColor=slate_gray,
        alignment=1,
    )

    elements = []

    # 1. Agency Header & Title
    elements.append(Paragraph("NORDIC FJORD ODYSSEY • OFFICIAL TRAVEL VOUCHER", agency_style))
    elements.append(Paragraph("7 Days in Norway: The Land of Midnight Sun &amp; Emerald Fjords", title_style))
    elements.append(
        Paragraph(
            "A curated spring-summer odyssey through dramatic peaks, cascading waterfalls, and Nordic coastal charm.",
            subtitle_style,
        )
    )
    elements.append(HRFlowable(width="100%", thickness=1.5, color=emerald_teal, spaceAfter=10))

    # 2. Booking Summary Table
    symbol = CURRENCY_SYMBOLS.get(booking.currency, "€")
    if booking.currency == "NOK":
        formatted_total = f"{booking.total_price_converted:,.2f} NOK (kr)  [Base: €{booking.total_price_eur:,.2f}]"
    elif booking.currency == "USD":
        formatted_total = f"${booking.total_price_converted:,.2f} USD  [Base: €{booking.total_price_eur:,.2f}]"
    else:
        formatted_total = f"€{booking.total_price_eur:,.2f} EUR"

    elements.append(Paragraph("Reservation &amp; Traveler Summary", section_heading))

    summary_data = [
        ["Booking Reference:", booking.booking_reference, "Status:", booking.status],
        ["Lead Traveler:", booking.full_name, "Guests Count:", f"{booking.guests_count} Person(s)"],
        ["Contact Email:", booking.email, "Phone:", booking.phone or "Provided on file"],
        [
            "Departure Dates:",
            booking.date_slot.date_range_display,
            "Season Window:",
            booking.date_slot.season_label,
        ],
        [
            "Total Confirmed Price:",
            formatted_total,
            "Booked On:",
            booking.created_at.strftime("%d %b %Y, %H:%M"),
        ],
    ]
    if booking.special_requests:
        summary_data.append(["Special Requests:", booking.special_requests, "", ""])

    summary_table = Table(summary_data, colWidths=[38 * mm, 58 * mm, 32 * mm, 46 * mm])
    table_cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), fjord_navy),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("BACKGROUND", (0, 1), (-1, -1), light_bg),
        ("TEXTCOLOR", (0, 1), (-1, -1), colors.HexColor("#1F2937")),
        ("FONTNAME", (0, 1), (0, -1), "Helvetica-Bold"),
        ("FONTNAME", (2, 1), (2, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]
    if booking.special_requests:
        table_cmds.append(("SPAN", (1, 5), (3, 5)))

    summary_table.setStyle(TableStyle(table_cmds))
    elements.append(summary_table)
    elements.append(Spacer(1, 10))

    # 3. 7-Day Itinerary Overview
    elements.append(Paragraph("Your 7-Day Curated Norway Itinerary", section_heading))

    for day in tour_days:
        elements.append(
            Paragraph(f"Day {day.day_number}: {day.title} ({day.location})", day_title_style)
        )
        elements.append(Paragraph(f"<i>{day.atmosphere_text}</i>", body_style))

        exp_parts = []
        if day.morning_text:
            exp_parts.append(f"<b>{day.morning_label}:</b> {day.morning_text}")
        if day.afternoon_text:
            exp_parts.append(f"<b>{day.afternoon_label}:</b> {day.afternoon_text}")
        if day.evening_text:
            exp_parts.append(f"<b>{day.evening_label}:</b> {day.evening_text}")

        elements.append(Paragraph(" • ".join(exp_parts), body_style))
        elements.append(
            HRFlowable(width="100%", thickness=0.4, color=colors.HexColor("#E2E8F0"), spaceBefore=2, spaceAfter=4)
        )

    elements.append(Spacer(1, 8))
    elements.append(
        Paragraph(
            "Thank you for choosing Nordic Fjord Odyssey! Please present this voucher (digital or printed) "
            "at the Oslo Harbor Welcome Desk on Day 1. Emergency 24/7 Concierge: +47 21 98 76 54 • "
            "concierge@nordicfjordodyssey.no",
            footer_style,
        )
    )

    doc.build(elements)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
