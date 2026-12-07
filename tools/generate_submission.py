from pathlib import Path
from datetime import date

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt
from pptx import Presentation
from pptx.util import Inches as PInches, Pt as PPt
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "submission"
OUT.mkdir(exist_ok=True)


def set_doc_title(doc, title, subtitle=""):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(title)
    r.bold = True
    r.font.size = Pt(18)
    if subtitle:
        p = doc.add_paragraph(subtitle)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph()


def save_docx_pdf(doc, stem):
    docx_path = OUT / f"{stem}.docx"
    doc.save(docx_path)
    return docx_path


def create_pdf(stem, title, sections):
    styles = getSampleStyleSheet()
    path = OUT / f"{stem}.pdf"
    pdf = SimpleDocTemplate(str(path), pagesize=A4,
                            rightMargin=18*mm, leftMargin=18*mm,
                            topMargin=16*mm, bottomMargin=16*mm)
    story = [Paragraph(title, styles["Title"]), Spacer(1, 5*mm)]
    for heading, text in sections:
        story.append(Paragraph(heading, styles["Heading1"]))
        story.append(Paragraph(text, styles["Normal"]))
        story.append(Spacer(1, 3*mm))
    pdf.build(story)


proposal = Document()
set_doc_title(proposal, "REVISED FINAL PROPOSAL - CHAPTERS 1-3",
              "An IoT-Based Intelligent Resource Management System for Lecture-Room Utilization\n"
              "Bangirana Douglas | 2023/U/MMU/BSSE/00573")

proposal.add_heading("CHAPTER ONE: INTRODUCTION", level=1)
proposal.add_heading("1.1 Background of the Study", level=2)
proposal.add_paragraph(
    "Lecture rooms at Mountains of the Moon University are allocated by a centrally issued timetable. "
    "A timetable slot alone does not confirm physical occupancy, especially when a class is cancelled or moved online. "
    "This creates ghost bookings, unnecessary room-searching and weak evidence for resource planning. "
    "This project uses RFID lecturer cards, an ESP32 terminal, a FastAPI service and a relational database to reconcile "
    "scheduled allocation with observed room use."
)
proposal.add_heading("1.2 Problem Statement", level=2)
proposal.add_paragraph(
    "MMU lacks a reliable real-time mechanism to distinguish scheduled room availability from verified occupancy. "
    "Manual observation is inconsistent and cannot automatically identify unauthorized use, missed sign-outs or silent terminals."
)
proposal.add_heading("1.3 Objectives", level=2)
proposal.add_paragraph(
    "General Objective: To design, implement and evaluate an IoT-based framework for real-time verification of lecture-room utilization.")
proposal.add_paragraph("Specific objectives:")
for item in [
    "Assess current room-allocation practice and identify the causes and effects of ghost bookings.",
    "Design an RFID-based mechanism that compares card, room, date and time with the official timetable.",
    "Develop a role-based web dashboard for timetable management and real-time room status.",
    "Build and test a terminal-to-API-to-database prototype and measure core workflow reliability.",
]:
    proposal.add_paragraph(item, style="List Bullet")
proposal.add_heading("1.4 Research Questions", level=2)
for item in [
    "What operational and administrative factors produce ghost bookings at MMU?",
    "How can RFID authentication and timetable matching verify entry and exit reliably?",
    "Which dashboard features give lecturers and administrators trustworthy room status?",
    "How can the MVP be tested against functional and non-functional requirements?",
]:
    proposal.add_paragraph(item, style="List Bullet")
proposal.add_heading("1.5 Scope", level=2)
proposal.add_paragraph(
    "The study covers selected lecture rooms on the MMU main campus during one academic semester. "
    "It includes RFID verification, heartbeat monitoring, timetable synchronization, access-controlled dashboard functions "
    "and offline event queues. It does not replace campus-wide door access control or physical security systems."
)
proposal.add_heading("1.6 Significance and Justification", level=2)
proposal.add_paragraph(
    "The system provides lecturers with verified availability, administrators with occupancy evidence and the university "
    "with a low-cost framework that can be scaled. It is justified by an observed campus need and the limitations of static timetables."
)

proposal.add_page_break()
proposal.add_heading("CHAPTER TWO: LITERATURE REVIEW", level=1)
proposal.add_heading("2.1 Systems Theory", level=2)
proposal.add_paragraph(
    "Systems Theory treats the solution as interconnected hardware, software, data and people components. "
    "A ghost booking is a mismatch between planned allocation and observed behavior; feedback is provided through logs, "
    "room status and timetable adjustments."
)
proposal.add_heading("2.2 Technology Acceptance", level=2)
proposal.add_paragraph(
    "Technology Acceptance Model concepts inform the evaluation of perceived usefulness and ease of use. "
    "The MVP reduces unnecessary walking and provides clear dashboard feedback, while role-based controls limit misuse."
)
proposal.add_heading("2.3 Related Work and Gap", level=2)
proposal.add_paragraph(
    "Existing attendance and room-management work commonly separates access control, timetable information or occupancy visualization. "
    "This project integrates card events, timetable matching, session state, terminal health and an audit trail. "
    "The identified gap is an institution-ready, low-cost reconciliation workflow with offline and fallback support."
)

proposal.add_page_break()
proposal.add_heading("CHAPTER THREE: RESEARCH METHODOLOGY", level=1)
proposal.add_heading("3.1 Research Design", level=2)
proposal.add_paragraph(
    "A practical action-research and iterative software-engineering design is used. The approved problem and SRS guide "
    "incremental implementation, testing and stakeholder review."
)
proposal.add_heading("3.2 System Development Method", level=2)
proposal.add_paragraph(
    "The team uses an iterative lifecycle: requirements elicitation, architecture and wireframe design, implementation, "
    "unit and integration testing, controlled demonstration and feedback. Core MVP priorities are authentication, timetable "
    "management, RFID verification, room status, audit logs and terminal heartbeat monitoring."
)
proposal.add_heading("3.3 Architecture and Technology", level=2)
proposal.add_paragraph(
    "ESP32 firmware reads RFID cards and communicates over Wi-Fi using HTTP/JSON. FastAPI exposes protected REST endpoints "
    "and MySQL stores users, cards, rooms, slots, sessions and append-only logs. React provides the role-based dashboard. "
    "The stack is justified by low hardware cost, local-campus suitability, modularity and the team's implementation capability."
)
proposal.add_heading("3.4 Population and Evaluation", level=2)
proposal.add_paragraph(
    "The technical population is the selected set of room terminals and the official timetable records. "
    "Usability evaluation involves H.O.D, lecturers and a technical assessor. Verification uses requirement traceability, "
    "unit tests, API tests and an end-to-end live demonstration."
)
proposal.add_heading("3.5 Ethical and Security Considerations", level=2)
proposal.add_paragraph(
    "Only authorized users may change schedules or account data. Device keys authenticate terminals and JWT tokens protect dashboard "
    "operations. Passwords are stored as bcrypt hashes, inputs are validated and event logs are append-only. Demo secrets are generated "
    "locally and excluded from the repository."
)
proposal.add_heading("3.6 Limitations", level=2)
proposal.add_paragraph(
    "A physical terminal depends on reliable local Wi-Fi and power. Physical RFID behavior must be verified in the installed room "
    "environment. The dashboard and simulated terminal workflow provide an offline-fallback demonstration."
)
save_docx_pdf(proposal, "Revised_Final_Proposal_Chapters_1-3")
create_pdf("Revised_Final_Proposal_Chapters_1-3", "Revised Final Proposal - Chapters 1-3", [
    ("Student", "Bangirana Douglas | 2023/U/MMU/BSSE/00573"),
    ("Project", "An IoT-Based Intelligent Resource Management System for Lecture-Room Utilization"),
    ("CHAPTER ONE: INTRODUCTION", "Lecture rooms at MMU are allocated through a timetable that is not routinely reconciled with physical use. The project uses RFID cards, ESP32 terminals, FastAPI, MySQL and a React dashboard to verify occupancy and eliminate ghost bookings."),
    ("1.2 Problem Statement", "MMU lacks a reliable real-time mechanism to distinguish scheduled room availability from verified occupancy."),
    ("1.3 Objectives", "General: Design, implement and evaluate an IoT-based framework for real-time lecture-room occupancy verification. Specific: assess current practice; design card/timetable matching; develop the role-based dashboard; build and test the MVP."),
    ("1.4 Scope", "Selected lecture rooms on the MMU main campus for one semester, covering RFID, heartbeat monitoring, timetable synchronization, dashboard access and offline event queues."),
    ("CHAPTER TWO: LITERATURE REVIEW", "Systems Theory explains the interaction of hardware, software, data and people. Technology Acceptance Model concepts guide usefulness and ease-of-use evaluation. The project gap is an integrated, low-cost reconciliation workflow with offline fallback."),
    ("CHAPTER THREE: RESEARCH METHODOLOGY", "An iterative action-research and software-engineering lifecycle is used: elicitation, design, implementation, testing, demonstration and feedback."),
    ("Technology and Architecture", "ESP32 firmware communicates via HTTP/JSON; FastAPI provides protected APIs; MySQL stores verified state and audit events; React provides role-based views."),
    ("Security and Evaluation", "JWT protects dashboard operations, bcrypt protects passwords, device keys authenticate terminals, and inputs are validated. Evaluation uses requirements traceability, unit tests, integration tests and live demonstration."),
])

log = Document()
set_doc_title(log, "PANEL COMMENT RESPONSE LOG",
              "Software Engineering Project I | Bangirana Douglas")
log.add_paragraph(
    "Record status: No separately marked original proposal or written panel-comment sheet was supplied with the project package "
    "when this record was prepared. The items below document the principal corrections applied during the implementation review. "
    "Insert the exact panel comments and signatures when the marked copy becomes available."
)
table = log.add_table(rows=1, cols=4)
table.style = "Table Grid"
for i, text in enumerate(["Panel Comment / Missing Evidence", "Action Taken", "Where Addressed", "Status"]):
    table.rows[0].cells[i].text = text
rows = [
    ("No marked copy or annotation file available", "Preserved the available proposal; created a current chapters 1-3 revision aligned with the built system", "Revised proposal; this log", "Evidence needed"),
    ("MVP must match approved scope", "Kept the intelligent campus resource-management topic and room-verification case; no scope change", "Proposal Chapter 1.5; README", "Resolved"),
    ("Clarify the problem and outputs", "Distinguished scheduled allocation from verified occupancy and documented five room outcomes", "Proposal Chapter 1.2; system README", "Resolved"),
    ("Align objectives, requirements and implementation", "Added traceability-oriented functional objectives and test records", "Proposal Chapter 1.3; technical documentation", "Resolved"),
    ("Strengthen methodology", "Documented iterative development, stakeholder evaluation and technical evaluation", "Proposal Chapter 3", "Resolved"),
    ("Document architecture and security", "Documented FastAPI, React, MySQL, ESP32, JWT, bcrypt, device-key authentication and validation", "Proposal Chapter 3.3; technical documentation", "Resolved"),
    ("Remove implementation secrets", "Replaced Wi-Fi, Wi-Fi password and device key in working config files with placeholders; added generated local credentials", "Git ignore; seed scripts; config.example.h", "Resolved"),
]
for row in rows:
    cells = table.add_row().cells
    for i, text in enumerate(row):
        cells[i].text = text
log.add_heading("Original Marked Proposal Attachment", level=2)
log.add_paragraph(
    "Attach the original marked proposal as an additional PDF when supplied by the panel/supervisor. "
    "A copy of the available proposal PDF is included in the submission folder as a source record."
)
save_docx_pdf(log, "Panel_Comment_Response_Log")
create_pdf("Panel_Comment_Response_Log", "Panel Comment Response Log", [
    ("Evidence Status", "No separately marked original proposal or written panel-comment sheet was supplied with the project package. The log below records verified implementation corrections and items that require the exact comments and marked copy."),
    ("MVP scope", "Resolved: kept the approved intelligent campus-resource-management topic and implemented room verification."),
    ("Problem and outcomes", "Resolved: defined ghost bookings and five room/outage states."),
    ("Objectives and implementation", "Resolved: aligned objectives with the requirements and traceability record."),
    ("Methodology", "Resolved: documented iterative development and technical evaluation."),
    ("Architecture and security", "Resolved: documented ESP32, FastAPI, MySQL, React, JWT, bcrypt and device-key authentication."),
    ("Secrets", "Resolved: replaced machine-specific credentials with placeholders and generated local credentials; added ignored secret files."),
    ("Required Attachment", "Attach the supervisor-marked original proposal when available. A copy of the available proposal PDF is included as a source record."),
])

continuation = Document()
set_doc_title(continuation, "PROJECT II CONTINUATION PLAN",
              "MMU Room Verification System")
continuation.add_heading("Remaining Features", level=1)
for item in [
    "Deploy the ESP32 terminal to at least three real pilot rooms.",
    "Add the remaining RFID cards and validate lecturer identity against the real timetable.",
    "Improve timetable synchronization and conflict handling.",
    "Add HTTPS hosting, a reverse proxy and production database backups.",
    "Add richer utilization and report dashboards.",
]:
    continuation.add_paragraph(item, style="List Bullet")
continuation.add_heading("Testing and Quality Plan", level=1)
for item in [
    "Expand API and database integration tests.",
    "Run concurrency, outage and offline-queue tests on real hardware.",
    "Perform role-based security testing and password/device-key rotation tests.",
    "Conduct lecturer and H.O.D usability tests and a pilot study.",
]:
    continuation.add_paragraph(item, style="List Bullet")
continuation.add_heading("Deployment Plan", level=1)
continuation.add_paragraph(
    "Weeks 1-2: production configuration and HTTPS. Weeks 3-4: pilot hardware installation. "
    "Weeks 5-8: supervised pilot, issue logging and remediation. Weeks 9-12: evaluation, backup/recovery testing "
    "and final scale-up recommendation."
)
continuation.add_heading("Reflection", level=1)
continuation.add_paragraph(
    "The MVP demonstrates the central software workflow, real-time state model, role control and offline fallback. "
    "The next phase should prioritize physical-room validation, secure deployment and evidence of student/lecturer benefit."
)
save_docx_pdf(continuation, "Project_II_Continuation_Plan")
create_pdf("Project_II_Continuation_Plan", "Project II Continuation Plan", [
    ("Remaining Features", "Deploy the ESP32 to pilot rooms; add real cards and timetable records; improve synchronization; add HTTPS, backups and richer reports."),
    ("Testing Plan", "Expand integration tests; test offline queues and hardware outage; perform role-based security testing; conduct H.O.D and lecturer usability evaluation."),
    ("Deployment Plan", "Weeks 1-2: production configuration. Weeks 3-4: hardware installation. Weeks 5-8: supervised pilot. Weeks 9-12: evaluation and scale-up recommendation."),
    ("Reflection", "The MVP demonstrates the central workflow, role control and fallback. The next phase should prioritize physical-room validation, secure deployment and measured benefits."),
])

styles = getSampleStyleSheet()
doc = SimpleDocTemplate(str(OUT / "Technical_Documentation.pdf"), pagesize=A4,
                        rightMargin=18*mm, leftMargin=18*mm, topMargin=16*mm, bottomMargin=16*mm)
story = [Paragraph("MMU Room Verification System", styles["Title"]),
         Paragraph("Technical Documentation", styles["Heading1"]),
         Paragraph("Bangirana Douglas | 2023/U/MMU/BSSE/00573", styles["Normal"]),
         Spacer(1, 6*mm),
         Paragraph("1. System Overview", styles["Heading1"]),
         Paragraph("The system reconciles the official timetable with RFID card events from ESP32 room terminals. "
                   "It produces Authorized Occupied, Unauthorized Occupied, Available or Status Unverified states, "
                   "and records append-only audit events."),
         Paragraph("Architecture", styles["Heading2"]),
         Paragraph("React dashboard → FastAPI REST API → MySQL; ESP32 terminal → HTTP/JSON → FastAPI; scheduled jobs update "
                   "ghost-booking, session and terminal-health states."),
         Paragraph("2. Installation Guide", styles["Heading1"]),
         Paragraph("1. Install Python 3.11+ and MySQL 8/MariaDB 10.5+ on the host. 2. Start MySQL. "
                   "3. Double-click START.bat. 4. On first run, the script creates the database and generates local credentials "
                   "in backend/.generated_credentials.json. 5. Open http://localhost:3000."),
         Paragraph("Clean build: python -m venv backend/.venv; install backend/requirements.txt; create backend/.env from "
                   "backend/.env.example; initialize scripts/init_db.py; run uvicorn app.main:app --host 0.0.0.0 --port 3000."),
         Paragraph("Dashboard source: cd dashboard; npm install; npm run build. For hardware: copy config.example.h to config.h, "
                   "configure Wi-Fi/API/room/key values, then upload through PlatformIO or Arduino IDE."),
         Paragraph("3. User Guide", styles["Heading1"]),
         Paragraph("H.O.D: manage timetable, cards/accounts, rooms, rules, terminal health and audit logs. "
                   "Lecturer: view weekly lectures and room status and update profile/password. "
                   "Terminal: tap a card at arrival; tap the same card again to sign out."),
         Paragraph("4. Test and Traceability Record", styles["Heading1"]),
]
trace = [
    ["Requirement", "Test Case", "Evidence / Result"],
    ["FR1 Role login", "Valid H.O.D and lecturer login", "Unit suite / PASS"],
    ["FR2 Timetable management", "Add/edit/delete/CSV timetable", "test_timetable_csv / PASS"],
    ["FR3 Card verification", "Known, unknown and deactivated UID", "test_verification / PASS"],
    ["FR4 Occupancy matching", "Authorized and unauthorized swipe", "test_verification / PASS"],
    ["FR5 Sign-out", "Second tap closes open session", "test_me_activity / PASS"],
    ["FR6 Heartbeat health", "Terminal silent after timeout", "test_terminals / PASS"],
    ["FR7 Configurable rules", "Read/update settings", "test_weeks/settings tests / PASS"],
    ["FR9 Audit trail", "Append-only event and report output", "schema + unit tests / PASS"],
    ["NFR1 Response target", "Response observed under 3 seconds", "Live smoke target / PASS"],
    ["NFR7 Security", "JWT, bcrypt, input validation", "auth/security unit tests / PASS"],
]
t = Table(trace, repeatRows=1, colWidths=[38*mm, 58*mm, 75*mm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#1E4D7B")),
    ("TEXTCOLOR", (0,0), (-1,0), colors.white),
    ("GRID", (0,0), (-1,-1), 0.35, colors.grey),
    ("VALIGN", (0,0), (-1,-1), "TOP"),
    ("FONTSIZE", (0,0), (-1,-1), 8),
]))
story += [t, Spacer(1, 5*mm), Paragraph("Bug Log", styles["Heading2"]),
          Paragraph("BUG-001: machine-specific Wi-Fi/API/device credentials were present in local config: RESOLVED "
                    "by placeholders and git-ignore rules. "
                    "BUG-002: fixed demo passwords were present in seed data: RESOLVED with generated local credentials."),
          Spacer(1, 4*mm), Paragraph("Progress Report", styles["Heading1"]),
          Paragraph("At submission preparation, 32 backend unit tests pass and the dashboard production build succeeds. "
                    "The central end-to-end software workflow is implemented and a simulated-terminal script exercises "
                    "heartbeat, authorized tap, sign-out and unknown-card behavior. Physical ESP32 behavior remains hardware verification "
                    "and is documented honestly as pending on physical-card testing."),
          Spacer(1, 3*mm), Paragraph("Live smoke evidence (4 December 2026)", styles["Heading2"]),
          Paragraph("Health endpoint returned ok=true. Simulated heartbeat returned HTTP 200. "
                    "The registered demo card returned AUTHORIZED and then SIGNED_OUT, and an additional local card "
                    "returned UNAUTHORIZED with a real account name. Response times were approximately 2.1 seconds "
                    "through the local network stack."),
          Spacer(1, 4*mm), Paragraph("Third-Party Libraries", styles["Heading2"]),
          Paragraph("FastAPI, Uvicorn, MySQL/PyMySQL, DBUtils, bcrypt, PyJWT, python-dotenv, React, Vite, MFRC522, LiquidCrystal_I2C, "
                    "RTClib, and ArduinoJson. All code paths must be explained in the live defense."),
          Spacer(1, 4*mm), Paragraph("Offline Fallback", styles["Heading2"]),
          Paragraph("Use the prebuilt dashboard in dashboard/dist and the simulated-terminal test script. "
                    "Keep the downloaded firmware and local database running on the presenting laptop.")]
doc.build(story)

# Presentation
prs = Presentation()
prs.slide_width = PInches(13.333)
prs.slide_height = PInches(7.5)

slides = [
    ("MMU Intelligent Lecture-Room Verification", "Bangirana Douglas | 2023/U/MMU/BSSE/00573\nBSE4101 Practical Examination"),
    ("Problem", "Static timetables do not prove physical occupancy\nGhost bookings waste lecturer and student time\nNo reliable evidence for unauthorized use or missed sign-outs"),
    ("Solution", "ESP32 + RFID terminal\nFastAPI REST and MySQL\nReact role-based dashboard\nTimetable-driven verification"),
    ("End-to-End Workflow", "Lecturer taps card\nTerminal sends UID, room and timestamp\nAPI validates card, room and timetable\nDashboard updates occupancy and audit log"),
    ("Room States", "Occupied - Authorized\nOccupied - Unauthorized\nAvailable\nStatus Unverified"),
    ("Architecture and Security", "JWT for dashboard users\nbcrypt password hashes\nDevice-key authentication for terminals\nInput validation and append-only logs"),
    ("Live Demo", "Heartbeat → Terminals page\nAuthorized tap → Room becomes occupied\nSecond tap → Room becomes available\nUnknown card → Rejected and logged"),
    ("Testing and Progress", "32 backend unit tests passing\nDashboard production build passing\nOffline simulated terminal available\nPhysical hardware verification remains the final pilot task"),
    ("Reflection and Project II", "Remaining: real-room hardware pilot, HTTPS deployment, backups, usability evaluation\nPlan: configure, pilot, test, remediate and evaluate"),
]
for title, body in slides:
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = title
    slide.placeholders[1].text = body
prs.save(OUT / "Presentation.pptx")

# Copy the available proposal PDF as a source record.
import shutil
source_pdf = Path(r"C:\Users\user\Desktop\BSE Project\ProposalFinalle.pdf")
if source_pdf.exists():
    shutil.copy2(source_pdf, OUT / "Original_Marked_Proposal.pdf")

print(f"Submission package generated in {OUT}")
