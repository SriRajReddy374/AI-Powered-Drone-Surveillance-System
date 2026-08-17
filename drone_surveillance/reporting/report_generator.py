"""
reporting/report_generator.py
Automated PDF incident report generator.
Produces a structured forensics report from session events.
"""

import os
from datetime import datetime
from typing import List
from fpdf import FPDF
from collections import Counter


class IncidentReport(FPDF):
    """Custom FPDF subclass with styled header/footer."""

    def header(self):
        self.set_font("Helvetica", "B", 13)
        self.set_fill_color(13, 27, 42)       # Navy
        self.set_text_color(255, 255, 255)
        self.cell(0, 12, "  AI Drone Surveillance System - Incident Report",
                  ln=True, fill=True)
        self.set_text_color(0, 0, 0)
        self.ln(4)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(100, 100, 100)
        self.cell(0, 10, f"Page {self.page_no()} | Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                  align="C")


def generate_report(events: list, session_stats: dict,
                    output_path: str = "output/reports/incident_report.pdf") -> str:
    """
    Generate a PDF incident report from alert events.

    Args:
        events: List of AlertEvent objects
        session_stats: Dict with keys: duration_s, total_frames, fps, video_source
        output_path: Where to save the PDF

    Returns:
        Path to generated PDF
    """
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    pdf = IncidentReport()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", "", 10)

    # ── SESSION SUMMARY ──────────────────────────────────────────
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_fill_color(21, 101, 192)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(0, 8, "  Session Summary", ln=True, fill=True)
    pdf.set_text_color(0, 0, 0)
    pdf.ln(3)

    pdf.set_font("Helvetica", "", 10)
    summary_items = [
        ("Report Generated",  datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        ("Video Source",      session_stats.get("video_source", "N/A")),
        ("Session Duration",  f"{session_stats.get('duration_s', 0):.1f} seconds"),
        ("Total Frames",      str(session_stats.get("total_frames", 0))),
        ("Average FPS",       f"{session_stats.get('fps', 0):.1f}"),
        ("Total Detections",  str(session_stats.get("total_detections", 0))),
        ("Total Tracks",      str(session_stats.get("total_tracks", 0))),
        ("Total Alerts",      str(len(events))),
    ]
    for k, v in summary_items:
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(55, 7, k + ":", border="B")
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(0, 7, v, border="B", ln=True)

    pdf.ln(6)

    # ── THREAT LEVEL BREAKDOWN ────────────────────────────────────
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_fill_color(21, 101, 192)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(0, 8, "  Threat Level Breakdown", ln=True, fill=True)
    pdf.set_text_color(0, 0, 0)
    pdf.ln(3)

    level_colors = {
        "CRITICAL": (211, 47, 47),
        "HIGH":     (230, 81, 0),
        "MEDIUM":   (21, 101, 192),
        "LOW":      (46, 125, 50),
    }

    level_counts = Counter(e.threat_level for e in events)
    for level, count in sorted(level_counts.items()):
        r, g, b = level_colors.get(level, (100, 100, 100))
        pdf.set_fill_color(r, g, b)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(35, 7, f"  {level}", fill=True)
        pdf.set_text_color(0, 0, 0)
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(0, 7, f"  {count} event(s)", ln=True)
    pdf.ln(6)

    # ── DETAILED EVENT LOG ────────────────────────────────────────
    if events:
        pdf.set_font("Helvetica", "B", 12)
        pdf.set_fill_color(21, 101, 192)
        pdf.set_text_color(255, 255, 255)
        pdf.cell(0, 8, "  Detailed Event Log", ln=True, fill=True)
        pdf.set_text_color(0, 0, 0)
        pdf.ln(3)

        # Table header
        headers = ["#", "Time", "Track ID", "Class", "Posture", "Status", "Threat", "Location"]
        widths  = [8,   30,     18,          22,      22,        26,       18,       30]

        pdf.set_font("Helvetica", "B", 9)
        pdf.set_fill_color(230, 238, 248)
        for h, w in zip(headers, widths):
            pdf.cell(w, 7, h, border=1, fill=True, align="C")
        pdf.ln()

        pdf.set_font("Helvetica", "", 8)
        for i, event in enumerate(events):
            if i % 2 == 0: pdf.set_fill_color(248, 249, 255)
            else: pdf.set_fill_color(255, 255, 255)

            row_data = [
                str(i + 1),
                event.timestamp[-8:],          
                str(event.track_id),
                event.class_name,
                getattr(event, 'pose_action', 'N/A'), # NEW: From paper
                event.status,
                event.threat_level,
                str(event.location),
            ]

            for j, (val, w) in enumerate(zip(row_data, widths)):
                if j == 6:  # Threat level cell (shifted index)
                    r2, g2, b2 = level_colors.get(val, (100, 100, 100))
                    pdf.set_fill_color(r2, g2, b2)
                    pdf.set_text_color(255, 255, 255)
                    pdf.cell(w, 6, val, border=1, fill=True, align="C")
                    pdf.set_text_color(0, 0, 0)
                    pdf.set_fill_color(248, 249, 255) if i % 2 == 0 else pdf.set_fill_color(255, 255, 255)
                else:
                    pdf.cell(w, 6, val, border=1, fill=True, align="C")
            pdf.ln()

    pdf.ln(8)

    # ── FOOTER NOTE ───────────────────────────────────────────────
    pdf.set_font("Helvetica", "I", 9)
    pdf.set_text_color(100, 100, 100)
    pdf.multi_cell(0, 5,
        "This report was generated automatically by the AI Drone Surveillance System. "
        "All detection events are logged with GPS coordinates (simulated in PC mode), "
        "object class, threat classification, and confidence score. "
        "HIGH and CRITICAL events require immediate operator review."
    )

    pdf.output(output_path)
    print(f"[Report] Saved to: {output_path}")
    return output_path
