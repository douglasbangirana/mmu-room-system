"""Generate the detailed system technical documentation in PDF and editable DOCX."""
from pathlib import Path
from xml.sax.saxutils import escape

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "submission"
OUT.mkdir(exist_ok=True)

SECTIONS = [
    ("1. Document Control", [
        ("p", "Project: An IoT-Based Intelligent Resource Management System for Lecture-Room Utilization"),
        ("p", "Institution: Mountains of the Moon University (MMU), Faculty of Science, Technology and Innovations"),
        ("p", "Student: Bangirana Douglas | Registration: 2023/U/MMU/BSSE/00573"),
        ("p", "Purpose: technical reference for installation, operation, testing and defense of the Project I MVP."),
        ("p", "Documentation basis: the current repository and its checked-in source, configuration examples, SQL schema and tests. Physical terminal acceptance is not claimed unless explicitly stated."),
    ]),
    ("2. Executive Summary", [
        ("p", "The MMU Room Verification System compares observed RFID-card activity with scheduled timetable slots. An ESP32 terminal at a room entrance reads a lecturer's card and contacts a FastAPI service over Wi-Fi using HTTP/JSON. The service validates the terminal and card, matches the lecturer, room, date and time to the timetable, updates the room session and writes an audit event. A React dashboard provides role-based administration and room monitoring. MySQL/MariaDB stores identity, schedules, room sessions, health data and logs."),
        ("p", "The project is designed to avoid interpreting a missed swipe as proof that a room is free. If a scheduled slot passes without verified occupancy, it can become UNVERIFIED; if the terminal heartbeat is stale, the room is UNVERIFIED. The firmware caches the day's timetable and queues events in ESP32 LittleFS while disconnected, then uploads queued events when connectivity returns."),
    ]),
    ("3. Problem, Objectives and Scope", [
        ("h", "3.1 Problem"),
        ("p", "A static timetable shows planned room allocation but does not establish whether a class actually occurred. Cancellations, online delivery, moves and missed sign-outs can leave misleading room status, produce ghost bookings and waste time for lecturers and students."),
        ("h", "3.2 MVP objectives"),
        ("ul", [
            "Authenticate dashboard users and room terminals.",
            "Maintain rooms, lecturer accounts, RFID cards, timetable slots and operating rules.",
            "Verify taps against a room's schedule and record sign-in/sign-out sessions.",
            "Display live room and terminal status; report unverified slots and audit events.",
            "Continue collecting taps during a network outage and synchronize later.",
        ]),
        ("h", "3.3 In scope"),
        ("p", "Role-based web interface, FastAPI REST API, MySQL schema, ESP32 firmware for RFID and status indication, timetable cache synchronization, heartbeat monitoring, basic reporting and a simulated-terminal fallback."),
        ("h", "3.4 Out of scope / not yet evidenced"),
        ("p", "The current MVP is not a door lock/access-control system and does not prove physical attendance for every student. Campus-wide deployment, production HTTPS hosting, long-term availability, load capacity under institutional traffic and physical acceptance testing in all target rooms require subsequent Project II work."),
    ]),
    ("4. Roles and Main Capabilities", [
        ("table", [
            ["Role / actor", "Capabilities"],
            ["H.O.D (administrator)", "Manage rooms and device keys; manage timetable, accounts and RFID cards; update rules; view terminal health, logs, summaries and exports."],
            ["Lecturer", "View room status and personal lecture/activity views; update own contact information and password."],
            ["ESP32 room terminal", "Authenticate with room code + device key; send heartbeat, fetch its room timetable/card cache and report card taps."],
            ["Database / scheduled service", "Persist records and run periodic unverified-slot, auto-close and heartbeat-offline jobs."],
        ]),
        ("p", "Server-side dependencies enforce H.O.D-only routes. Hiding an interface button is not treated as authorization."),
    ]),
    ("5. Architecture", [
        ("p", "Logical flow: RFID card → ESP32 terminal (MFRC522, RTC, LCD, LED, buzzer) → Wi-Fi / HTTP+JSON → FastAPI REST API → MySQL/MariaDB. The browser dashboard uses React and calls the same API. The FastAPI process serves the prebuilt dashboard from dashboard/dist when present."),
        ("table", [
            ["Layer", "Technology / responsibility"],
            ["Device", "ESP32 Arduino firmware; RFID UID reading, display/signals, RTC time, heartbeat, local timetable cache and LittleFS offline queue."],
            ["API", "Python 3, FastAPI and Uvicorn; validation, JWT authentication, device-key authentication, application rules and JSON responses."],
            ["Persistence", "MySQL 8 or MariaDB 10.5+; relational schema, foreign keys, unique constraints, indexes and append-only event log."],
            ["Web UI", "React 18 and Vite; role-dependent pages, dashboard and API access. Production bundle is committed at dashboard/dist."],
            ["Background work", "One in-process async scheduler, every 30 seconds; retain one Uvicorn worker unless scheduler coordination is redesigned."],
        ]),
        ("h", "5.1 Request security"),
        ("p", "Dashboard calls carry Authorization: Bearer <JWT>. Device calls carry X-Room-Code and X-Device-Key. Database access uses parameterized values through the backend database helper. The API returns JSON errors and applies X-Content-Type-Options, X-Frame-Options and Cache-Control response headers."),
        ("h", "5.2 Principal directories"),
        ("table", [
            ["Path", "Purpose"],
            ["backend/app/routers/", "HTTP endpoints by domain: authentication, rooms, terminals, timetable, people, reports."],
            ["backend/app/services/", "Domain rules: swipe processing, verification, timetable import/cache, validation, audit and settings."],
            ["backend/scripts/", "Database initialization, optional seed workflow and terminal simulator."],
            ["dashboard/src/", "React application, pages, API helper and styles."],
            ["database/schema.sql", "MySQL/MariaDB tables, indexes, constraints and audit triggers."],
            ["firmware-arduino-ide/mmu_terminal/", "Arduino IDE firmware and sample config."],
            ["firmware/src/", "PlatformIO firmware and sample config."],
        ]),
    ]),
    ("6. Data Model and Integrity", [
        ("table", [
            ["Table", "Purpose and key rules"],
            ["users", "Lecturer/H.O.D identity, unique email, role, active state and bcrypt password hash."],
            ["rfid_cards", "Unique RFID UID mapped to a user; ACTIVE or DEACTIVATED state."],
            ["rooms", "Unique room code, capacity/projector fields, active flag, SHA-256 device-key hash and latest heartbeat."],
            ["timetable_slots", "User, room, date, start/end time, course and PENDING/VERIFIED/UNVERIFIED status."],
            ["room_sessions", "Observed occupancy, authorization status, opening/closing times and sign-out reason. Generated open_flag + unique room/open key limits each room to one open session."],
            ["event_logs", "Audit record for card events, online/offline transitions and automatic closes. SQL triggers reject update and delete."],
            ["settings", "Runtime verification grace, heartbeat timeout, auto-close and other rule values."],
            ["terminal_status", "Latest reported queue length, Wi-Fi RSSI, uptime, firmware and terminal IP for monitoring."],
        ]),
        ("p", "Integrity is enforced through foreign keys, unique room codes and card UIDs, a unique open-session constraint, indexed schedule/log lookups and application transactions around swipe processing. The room row is locked while a swipe is resolved to reduce conflicting concurrent session changes."),
    ]),
    ("7. Core Business Rules and Workflows", [
        ("h", "7.1 Authorized swipe"),
        ("ol", [
            "Terminal reads and normalizes the UID, obtains a timestamp and submits POST /api/swipe.",
            "API verifies the active room and SHA-256 device-key match; card UID must be 8–20 hexadecimal characters.",
            "Backend finds an active registered card and active user. Unknown/deactivated identities are rejected and audited.",
            "For a new sign-in, API looks for the user's slot for this room and local date. A tap is authorized from (slot start - configured grace) through slot end.",
            "The API creates an AUTHORIZED or UNAUTHORIZED room session, marks a matching slot VERIFIED, records an event and returns the result.",
            "The terminal displays the result and changes LED/buzzer signal; dashboard room status refreshes from the API.",
        ]),
        ("h", "7.2 Sign-out and conflicting open session"),
        ("p", "A second tap by the same lecturer closes that lecturer's open session with SWIPE_OUT. If a different lecturer taps while the room already has an open session, the previous session is closed and flagged as missing sign-out before the new session is created."),
        ("h", "7.3 Offline store-and-forward"),
        ("p", "On network failure, the terminal checks its cached timetable for the current local date, uses available RTC/NTP time and stores the UID/timestamp in LittleFS (subject to QUEUE_MAX). At a later heartbeat cycle, it sends queued events in batches up to QUEUE_BATCH and within a bounded flush time. The server validates queued timestamps and marks late events. Server-side records remain authoritative; local offline feedback is provisional."),
        ("h", "7.4 Status and scheduled jobs"),
        ("table", [
            ["Condition", "Result"],
            ["Fresh heartbeat and no open session", "AVAILABLE"],
            ["Fresh heartbeat and authorized session", "OCCUPIED_AUTHORIZED"],
            ["Fresh heartbeat and unauthorized session", "OCCUPIED_UNAUTHORIZED"],
            ["Heartbeat missing/stale beyond configured timeout", "UNVERIFIED; never present stale room state as available."],
            ["Past timetable slot still PENDING", "Scheduled job marks it UNVERIFIED, a ghost-booking candidate."],
            ["Session exceeds slot end plus configured delay, or unauthorized maximum", "Job closes session as AUTO_CLOSED and flags no-signout."],
            ["Terminal beyond timeout", "Offline transition is logged once until terminal reports again."],
        ]),
        ("p", "Jobs run every 30 seconds within the API process. Scheduler errors are printed and the loop continues. Do not start multiple API workers without moving scheduled work to a single coordinated worker."),
    ]),
    ("8. REST API Reference", [
        ("p", "Unless stated otherwise, successful API responses are JSON. Dashboard errors use an {\"error\": \"...\"} shape. The terminal authenticates on device endpoints; browser routes use JWT. H.O.D indicates server-side administrator authorization."),
        ("table", [
            ["Method / path", "Access", "Purpose"],
            ["POST /api/auth/login", "Public", "Authenticate email/password; returns token and user summary."],
            ["GET /api/auth/me", "JWT", "Return the current active account identity."],
            ["PATCH /api/auth/profile", "JWT", "Update the signed-in user's name/email."],
            ["POST /api/auth/change-password", "JWT", "Verify current password and change own password."],
            ["GET /api/rooms", "JWT", "List active rooms and computed live status; occupant details are H.O.D-only."],
            ["GET /api/rooms/manage", "H.O.D", "List rooms including inactive/admin fields."],
            ["POST /api/rooms", "H.O.D", "Create room; returns a newly generated device key once."],
            ["PATCH /api/rooms/{room_id}", "H.O.D", "Update room name/capacity/projector/active state."],
            ["POST /api/rooms/{room_id}/rotate-key", "H.O.D", "Rotate terminal key; save returned key because only its hash is stored."],
            ["POST /api/swipe", "Device key", "Submit card UID; optional queued timestamp identifies a delayed event."],
            ["POST /api/heartbeat", "Device key", "Update heartbeat and device-health values; returns server time, timetable version and date."],
            ["GET /api/timetable/sync", "Device key", "Return room timetable/card cache and rule/timezone data for offline operation."],
            ["GET /api/timetable", "H.O.D", "List timetable slots."],
            ["GET /api/timetable/export", "H.O.D", "Export timetable CSV."],
            ["POST /api/timetable/upload", "H.O.D", "Parse, validate and import timetable CSV."],
            ["POST /api/timetable", "H.O.D", "Create slot."],
            ["PUT /api/timetable/{slot_id}", "H.O.D", "Update slot."],
            ["DELETE /api/timetable/{slot_id}", "H.O.D", "Delete slot."],
            ["GET /api/cards", "H.O.D", "List registered RFID cards."],
            ["GET /api/cards/recent-unknown", "H.O.D", "List recent unknown card UIDs for registration workflow."],
            ["POST /api/cards", "H.O.D", "Register a card to a user."],
            ["PATCH /api/cards/{card_id}", "H.O.D", "Reassign, activate or deactivate a card."],
            ["GET/POST /api/users", "H.O.D", "List or create accounts."],
            ["PATCH /api/users/{user_id}", "H.O.D", "Change account name, active status or password."],
            ["GET /api/me/lectures", "JWT", "List the signed-in lecturer's lectures."],
            ["GET /api/me/activity", "JWT", "List own check-in/activity history."],
            ["GET /api/terminals", "JWT", "List terminal health."],
            ["GET /api/system", "JWT", "Return system/network information used by terminal setup UI."],
            ["GET /api/logs", "H.O.D", "Filter audit events by dates/room/type/flag; optional CSV output."],
            ["GET /api/summary", "H.O.D", "Summarize verified/unverified/pending slots, exposure and session anomalies."],
            ["GET/PUT /api/settings", "H.O.D", "Read or update bounded numeric operational settings."],
            ["GET /api/health", "Public", "Basic process health response."],
        ]),
        ("p", "Interactive API documentation is available at http://localhost:3000/docs while the backend is running. It should be treated as a development aid, not exposed publicly without an appropriate deployment policy."),
    ]),
    ("9. Installation and First Run", [
        ("h", "9.1 Requirements"),
        ("ul", [
            "Windows host for the supplied START.bat flow; Python available on PATH.",
            "MySQL 8 or MariaDB 10.5+ running locally or reachable from the host.",
            "Node.js/npm only when rebuilding the dashboard from source; the committed dashboard/dist is served without Node.",
            "For hardware: ESP32 DevKit, MFRC522, I2C LCD, DS1307 or DS3231 RTC, active buzzer, RGB LED/resistors and compatible RFID cards.",
        ]),
        ("h", "9.2 Fast Windows startup"),
        ("ol", [
            "Start MySQL (for example via WAMP/XAMPP). Ensure backend/.env has the correct DB_HOST, DB_PORT, DB_USER, DB_PASSWORD and DB_NAME.",
            "Run START.bat from the project root. On first run it creates a Python virtual environment, installs backend/requirements.txt, creates a random JWT secret in backend/.env if absent and initializes schema/demo rows.",
            "Initialization creates backend/.generated_credentials.json locally with generated demo account passwords and device keys. This file is git-ignored; keep it private and do not delete it before recording needed demo login details.",
            "Open http://localhost:3000. Health check: http://localhost:3000/api/health. API docs: http://localhost:3000/docs.",
            "Leave the server window open during use. Stop by closing that server window.",
        ]),
        ("h", "9.3 Manual backend setup"),
        ("code", "cd backend\npython -m venv .venv\n.venv\\Scripts\\python.exe -m pip install -r requirements.txt\ncopy .env.example .env\n# Set a random JWT_SECRET of at least 32 characters and database values\n.venv\\Scripts\\python.exe scripts\\init_db.py\n.venv\\Scripts\\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 3000"),
        ("p", "The root START script runs the initialization and starts Uvicorn on port 3000. Do not run two servers on the same port. Database initialization loads starter rows only once using settings.seed_version; reruns do not reset existing data."),
        ("h", "9.4 Dashboard development build"),
        ("code", "cd dashboard\nnpm install\nnpm run build"),
        ("p", "The API's static mount uses dashboard/dist if that directory exists. A frontend-only Vite development server can be started with npm run dev; configure proxy/API URL as needed for local development."),
    ]),
    ("10. Firmware Setup and Wiring", [
        ("h", "10.1 Configuration"),
        ("ol", [
            "Copy firmware-arduino-ide/mmu_terminal/config.example.h to config.h for Arduino IDE, or firmware/src/config.example.h to firmware/src/config.h for PlatformIO.",
            "Set WIFI_SSID and WIFI_PASS for the trusted 2.4 GHz network, API_BASE to the host LAN address ending in /api, ROOM_CODE and the current device key.",
            "Create/inspect the room in the H.O.D dashboard. Device key is shown once when created or rotated; update firmware configuration after rotation.",
            "Never commit config.h, Wi-Fi passwords, production device keys or backend/.env.",
            "Upload via Arduino IDE following firmware-arduino-ide/README.md or build/upload with PlatformIO in firmware/.",
        ]),
        ("table", [
            ["Component signal", "ESP32 pin / note"],
            ["MFRC522 SDA/SS, SCK, MOSI, MISO, RST", "GPIO 5, 18, 23, 19, 27; MFRC522 is 3.3 V only."],
            ["LCD I2C SDA/SCL", "GPIO 21 / 22; address normally 0x27 (try 0x3F)."],
            ["RTC I2C SDA/SCL", "GPIO 21 / 22 shared with LCD; firmware option selects DS1307 or DS3231."],
            ["Active buzzer", "GPIO 25."],
            ["RGB LED R/G/B", "GPIO 32 / 33 / 14; use a 220-ohm resistor per channel and match common-anode/cathode setting."],
            ["Ground", "Join module grounds; verify board/module voltage before power-on."],
        ]),
        ("h", "10.2 Device result indications"),
        ("table", [
            ["Outcome", "LCD / LED / buzzer (firmware behavior)"],
            ["Authorized sign-in", "AUTHORIZED (IN), green, one beep."],
            ["Sign-out", "SIGNED OUT, cyan, two short beeps."],
            ["Not on timetable", "UNAUTHORIZED, blinking amber, three short beeps."],
            ["Saved offline", "OFFLINE indicator (asterisk marks saved tap), amber, short/long pattern."],
            ["Rejected/error", "CARD REJECTED or error, red blink, long beep."],
        ]),
    ]),
    ("11. User Operations", [
        ("h", "11.1 H.O.D"),
        ("ol", [
            "Sign in with the generated H.O.D credentials stored locally after initialization.",
            "Create/check rooms and copy each newly issued device key into the matching terminal configuration.",
            "Create lecturer accounts, register RFID UIDs, and add/import timetable slots for the correct room/date.",
            "Review Rooms for current status; Terminals for heartbeat, RSSI, uptime, firmware and queued events.",
            "Use Logs and Summary to filter audit activity and export CSV. Configure grace, silence and auto-close rules under settings/room setup.",
            "Rotate a key or reset a password after exposure; update the affected terminal/user configuration.",
        ]),
        ("h", "11.2 Lecturer"),
        ("ul", [
            "View room status and personal lecture schedule/check-ins.",
            "Tap the same registered card to sign in and again to sign out.",
            "Use profile settings to update own contact details or password.",
        ]),
        ("h", "11.3 Demo workflow without hardware"),
        ("code", "test-without-hardware.bat"),
        ("p", "The script sends a heartbeat, taps demo UID 04A1B2C3 twice, then sends an unknown UID. It requires the demo data and valid terminal key in the local database. For manual steps, run backend/.venv/Scripts/python.exe scripts/simulate_terminal.py with heartbeat or swipe <UID>. The simulator reads the local ignored credentials file for its device key."),
    ]),
    ("12. Configuration Reference", [
        ("table", [
            ["Setting", "Purpose / default"],
            ["TZ", "Campus timezone; default Africa/Kampala."],
            ["JWT_SECRET", "Required secret; minimum 32 characters. Generated for first-run local setup."],
            ["JWT_EXPIRES_HOURS", "JWT lifetime; default 8."],
            ["DB_HOST / DB_PORT / DB_USER / DB_PASSWORD / DB_NAME", "MySQL connection configuration; database name defaults to mmu_rooms."],
            ["DB_POOL_SIZE", "Connection pool limit; default 32, allowed 1..64."],
            ["grace_minutes", "How early before timetable start a tap is authorized; default 15."],
            ["heartbeat_timeout_seconds", "Silence threshold before room becomes unverified; default 90."],
            ["autoclose_delay_minutes", "Delay after a slot end before an open scheduled session is auto-closed; default 10."],
            ["unauth_max_minutes", "Maximum duration for an unauthorized open session; default 180."],
            ["HEARTBEAT_MS / QUEUE_MAX / QUEUE_BATCH", "Firmware heartbeat interval (30 s), offline queue cap (500) and queue batch size (10)."],
        ]),
    ]),
    ("13. Security, Privacy and Operational Safeguards", [
        ("ul", [
            "Passwords are stored as bcrypt hashes; database values are not plaintext passwords.",
            "JWTs are signed with HS256 and rechecked against active user state on protected requests.",
            "H.O.D access is checked by API dependencies; lecturers cannot rely on UI-only restrictions.",
            "Room keys are generated with cryptographic randomness, stored server-side as SHA-256 hashes and compared using a constant-time comparison.",
            "Card values and request inputs are validated; SQL uses placeholders for data values.",
            "Event log SQL triggers prohibit update/delete to maintain an append-only audit record.",
            "Secrets and local machine settings are excluded through git-ignore rules and example config files.",
            "LAN HTTP is suitable only for controlled demonstration; it does not provide transport encryption. For deployment, use HTTPS/reverse proxy or trusted VPN and do not expose MySQL or the development API directly to the public internet.",
            "Use synthetic/demo identities for presentations where possible; audit records can contain card UID and lecturer identity and should be handled as sensitive institutional data.",
        ]),
    ]),
    ("14. Testing, Traceability and Acceptance", [
        ("p", "Baseline captured during project preparation: 32 backend unittest cases passed; dashboard Vite production build passed. A live local health check returned ok=true. Simulated terminal test exercised HTTP 200 heartbeat, AUTHORIZED sign-in, SIGNED_OUT second tap, and UNAUTHORIZED response for a registered card with no matching slot. This does not constitute a physical-device acceptance test."),
        ("table", [
            ["Req. area", "Representative test / check", "Result / limit"],
            ["Verification logic", "Matching slot; early grace; too early/late; no slot; back-to-back slot selection.", "Unit tests in test_verification.py passed."],
            ["Room states", "Fresh/stale heartbeat and open session state calculations.", "Unit tests in test_verification.py and test_terminals.py passed."],
            ["Timetable CSV", "Header normalization, import parse/validation and export formatting.", "test_timetable_csv.py passed."],
            ["Profile input", "Reject blank name and invalid email; scope changes to signed-in user.", "test_profile.py passed."],
            ["Login limiting", "Successful logins from shared address do not consume failure budget.", "test_login_rate_limit.py passed."],
            ["Date/time utilities", "Week ranges across midweek and month boundary; timezone serialization.", "test_weeks.py and test_encoding.py passed."],
            ["Schema initialization", "SQL splitter preserves trigger bodies and statements.", "test_sqlsplit.py passed."],
            ["Terminal health input", "Bound/clean device health values and terminal state shaping.", "test_terminals.py passed."],
            ["End-to-end simulation", "Health; heartbeat; authorized tap; sign-out; unauthorized tap.", "Observed locally; no physical reader in this test."],
            ["Frontend build", "npm run build using Vite.", "Passed during project verification."],
            ["Hardware", "Real RFID reader, display, RTC, Wi-Fi outage and flash queue on ESP32.", "Not verified in this assessment run; complete before claiming physical acceptance."],
        ]),
        ("h", "14.1 Run the backend tests"),
        ("code", "cd backend\n.venv\\Scripts\\python.exe -m unittest discover -s tests -t ."),
        ("h", "14.2 Acceptance checklist"),
        ("ul", [
            "Health endpoint returns ok=true.",
            "Valid user login and role restrictions work.",
            "H.O.D can create a room and receives a one-time device key.",
            "A registered card with a current matching slot signs in as AUTHORIZED; repeat tap signs out.",
            "No matching slot produces UNAUTHORIZED; unknown/deactivated card is rejected.",
            "A fresh terminal heartbeat is visible; stale heartbeat never implies available.",
            "Audit log captures events and can be filtered/exported.",
            "Offline queue survives a network outage and later synchronizes in the hardware test.",
        ]),
    ]),
    ("15. Troubleshooting", [
        ("table", [
            ["Symptom", "Checks / action"],
            ["Port 3000 already in use", "Close the existing server instance; identify the process using that port before restarting."],
            ["Cannot reach MySQL", "Start MySQL; check backend/.env host, port, user and password; confirm the mmu_rooms database user can create/select schema."],
            ["Login unavailable", "Check first-run initialization completed and use the local generated credentials file. Reset password through H.O.D if a valid admin account is available."],
            ["Device credentials invalid", "Confirm X-Room-Code matches active room code and X-Device-Key matches current key; update config after key rotation."],
            ["Terminal stays offline", "Check 2.4 GHz Wi-Fi, host LAN IP in API_BASE, API health endpoint, firewall and Wi-Fi client isolation."],
            ["LCD blank", "Check I2C address (0x27/0x3F), contrast, SDA/SCL and power."],
            ["RFID reader not found", "Check SPI connections and 3.3 V supply; do not power MFRC522 with 5 V."],
            ["RTC invalid or time wrong", "Check RTC wiring and battery; firmware uses server time on successful sync and NTP seeding when available."],
            ["Terminal says offline / queues grow", "Check backend availability and LAN; monitor queue length in Terminals; reconnect and allow batches to upload."],
            ["Room shows unverified", "Check heartbeat timestamps and configured timeout; inspect terminal health and the relevant logs."],
        ]),
    ]),
    ("16. Known Limitations and Risks", [
        ("ul", [
            "No physical ESP32/card reader acceptance evidence is claimed here; the software simulation is separate from sensor/hardware verification.",
            "The scheduler runs in-process; multi-worker deployments could execute duplicate scheduled work without a single scheduler.",
            "Default setup is local HTTP. Public/internet deployment requires TLS, hardened hosting, backups and secrets management.",
            "The device's cached timetable is date/version-specific; long outages or incorrect RTC/timezone can affect local provisional decisions.",
            "Fixed local demo data is provided for reproducibility. Production must load approved timetable/person data and replace demo credentials/keys.",
            "Capacity/performance must be measured under real usage; pool defaults are configuration choices, not a measured campus service-level guarantee.",
        ]),
    ]),
    ("17. Maintenance, Backup and Recovery", [
        ("ul", [
            "Back up MySQL using an approved MySQL/MariaDB backup method before schema changes or data maintenance; store backups separately and test a restore.",
            "Keep backend/.env and backend/.generated_credentials.json in protected local storage; include them in a secure backup only if policy permits, never in source control.",
            "Record the firmware version, terminal room code and key rotation date in an access-controlled inventory.",
            "Review terminal silence, queue lengths and flagged logs routinely; resolve weak Wi-Fi/power before interpreting occupancy metrics.",
            "After updating firmware or dashboard source, rerun backend tests and dashboard build and repeat the end-to-end simulator scenario.",
        ]),
    ]),
    ("18. Third-Party Software and Acknowledgements", [
        ("table", [
            ["Area", "Dependencies used"],
            ["Backend", "FastAPI, Uvicorn, PyMySQL, DBUtils, bcrypt, PyJWT, python-dotenv, cryptography and tzdata."],
            ["Frontend", "React, React DOM, Vite and Vite React plugin."],
            ["Firmware", "Arduino/ESP32 core, MFRC522, LiquidCrystal_I2C, RTClib and ArduinoJson; ESP32 LittleFS and Wi-Fi/HTTP libraries."],
            ["Database", "MySQL 8 or MariaDB 10.5+."],
            ["Documentation generation", "python-docx, ReportLab and python-pptx are used by the local artifact generator; they are not runtime system dependencies."],
        ]),
        ("p", "Use the upstream licenses and acknowledge framework/library authors in formal distribution. No copied third-party code snippet is represented as original work. The student should be ready to explain the project's own code paths and the role of each dependency."),
    ]),
    ("19. Project II Continuation", [
        ("ol", [
            "Prepare production configuration: HTTPS reverse proxy, environment-specific secrets, backup and restore plan, monitoring and least-privilege database account.",
            "Deploy terminals in a small set of approved pilot rooms; validate wiring, RFID UID behavior, timekeeping, Wi-Fi coverage and queue durability.",
            "Populate authorized timetable/person/card data and define data retention and privacy procedures with MMU stakeholders.",
            "Run functional, security, outage/recovery, concurrency and usability testing; maintain a dated bug and change log.",
            "Measure useful outcomes such as time to locate an available room, verified/unverified slot counts and terminal availability; compare with baseline and report limitations.",
            "Address pilot feedback and document a scale-up decision before campus-wide rollout.",
        ]),
    ]),
    ("Appendix A. Defense Demonstration Script", [
        ("ol", [
            "Start MySQL and run START.bat; show the API health response.",
            "Sign in as H.O.D and show a room's terminal state and current timetable.",
            "Run test-without-hardware.bat or simulate_terminal.py heartbeat; show the terminal online.",
            "Tap/demo the registered UID with a valid current slot; explain card lookup, time-window match, transaction/session creation and audit event.",
            "Tap the same UID again; show sign-out and AVAILABLE status.",
            "Use a UID without a slot to demonstrate UNAUTHORIZED and audit behavior; unknown UID demonstrates rejection if unregistered.",
            "Explain how terminal cache and queue work during network loss; clearly distinguish simulator evidence from actual hardware evidence.",
            "Discuss data model, authentication, deployment limitations and Project II plan.",
        ]),
    ]),
    ("Appendix B. Source of Truth", [
        ("p", "Implementation details in this guide are grounded in backend/app/routers, backend/app/services, backend/app/jobs.py, database/schema.sql, dashboard/src, firmware-arduino-ide/mmu_terminal/main.cpp, firmware configuration examples, the root README and backend/tests. For any discrepancy, use the running code and current configuration as the authority, then update this guide."),
        ("p", "Prepared 4 December 2026."),
    ]),
]


def add_page_number(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#637083"))
    canvas.drawString(18 * mm, 10 * mm, "MMU Room Verification System | Technical Documentation")
    canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {doc.page}")
    canvas.restoreState()


def build_pdf(path):
    base = getSampleStyleSheet()
    title_style = ParagraphStyle("DocTitle", parent=base["Title"], fontName="Helvetica-Bold",
                                 fontSize=22, leading=27, textColor=colors.HexColor("#173B63"),
                                 alignment=TA_CENTER, spaceAfter=12)
    h1 = ParagraphStyle("Section", parent=base["Heading1"], fontName="Helvetica-Bold",
                        fontSize=14, leading=18, textColor=colors.HexColor("#173B63"),
                        spaceBefore=12, spaceAfter=7, keepWithNext=True)
    h2 = ParagraphStyle("Subsection", parent=base["Heading2"], fontName="Helvetica-Bold",
                        fontSize=10.5, leading=13, textColor=colors.HexColor("#245B8E"),
                        spaceBefore=8, spaceAfter=4, keepWithNext=True)
    body = ParagraphStyle("Body", parent=base["BodyText"], fontName="Helvetica",
                          fontSize=8.7, leading=12, spaceAfter=5)
    small = ParagraphStyle("Small", parent=body, fontSize=7.1, leading=9)
    code = ParagraphStyle("Code", parent=body, fontName="Courier", fontSize=7.1,
                          leading=9, leftIndent=6, rightIndent=6, backColor=colors.HexColor("#F2F5F8"),
                          borderPadding=5, spaceBefore=3, spaceAfter=7)
    bullet = ParagraphStyle("Bullet", parent=body, leftIndent=12, firstLineIndent=-7, spaceAfter=2)
    header = ParagraphStyle("TableHead", parent=small, fontName="Helvetica-Bold",
                            textColor=colors.white)
    story = [
        Spacer(1, 25 * mm),
        Paragraph("MOUNTAINS OF THE MOON UNIVERSITY", title_style),
        Paragraph("MMU ROOM VERIFICATION SYSTEM", title_style),
        Paragraph("DETAILED TECHNICAL DOCUMENTATION", title_style),
        Spacer(1, 7 * mm),
        Paragraph("An IoT-Based Intelligent Resource Management System for Lecture-Room Utilization", body),
        Paragraph("Bangirana Douglas | 2023/U/MMU/BSSE/00573", body),
        Paragraph("BSE4101 / Software Engineering Project I", body),
        Spacer(1, 4 * mm),
        Paragraph("System handbook, installation instructions, API reference, testing record and operational guide", body),
        PageBreak(),
        Paragraph("Contents", h1),
    ]
    for title, _ in SECTIONS:
        story.append(Paragraph(escape(title), body))
    story.append(PageBreak())

    for title, blocks in SECTIONS:
        story.append(Paragraph(escape(title), h1))
        for kind, content in blocks:
            if kind == "h":
                story.append(Paragraph(escape(content), h2))
            elif kind == "p":
                story.append(Paragraph(escape(content), body))
            elif kind == "code":
                story.append(Paragraph(escape(content).replace("\n", "<br/>"), code))
            elif kind in ("ul", "ol"):
                for i, item in enumerate(content, 1):
                    marker = "&#8226;" if kind == "ul" else f"{i}."
                    story.append(Paragraph(f"{marker} {escape(item)}", bullet))
            elif kind == "table":
                data = []
                for ridx, row in enumerate(content):
                    style = header if ridx == 0 else small
                    data.append([Paragraph(escape(str(cell)), style) for cell in row])
                widths = [None] * len(content[0])
                available = A4[0] - 36 * mm
                if len(widths) == 2:
                    widths = [available * 0.28, available * 0.72]
                elif len(widths) == 3:
                    widths = [available * 0.24, available * 0.36, available * 0.40]
                elif len(widths) == 4:
                    widths = [available * 0.22, available * 0.28, available * 0.34, available * 0.16]
                else:
                    widths = [available / len(widths)] * len(widths)
                tbl = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
                tbl.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E4D7B")),
                    ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#B7C2CF")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F4F7FA")]),
                ]))
                story.append(KeepTogether([tbl, Spacer(1, 4)]))
        story.append(Spacer(1, 3))

    pdf = SimpleDocTemplate(str(path), pagesize=A4, rightMargin=18*mm, leftMargin=18*mm,
                            topMargin=17*mm, bottomMargin=17*mm,
                            title="MMU Room Verification System - Detailed Technical Documentation",
                            author="Bangirana Douglas")
    pdf.build(story, onFirstPage=add_page_number, onLaterPages=add_page_number)


def build_docx(path):
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Inches(0.65)
    section.bottom_margin = Inches(0.65)
    section.left_margin = Inches(0.75)
    section.right_margin = Inches(0.75)
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10)
    normal.font.color.rgb = RGBColor(40, 50, 62)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("MOUNTAINS OF THE MOON UNIVERSITY\n")
    r.bold = True
    r.font.size = Pt(16)
    r.font.color.rgb = RGBColor(23, 59, 99)
    r = p.add_run("MMU ROOM VERIFICATION SYSTEM\nDETAILED TECHNICAL DOCUMENTATION")
    r.bold = True
    r.font.size = Pt(20)
    doc.add_paragraph("An IoT-Based Intelligent Resource Management System for Lecture-Room Utilization").alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph("Bangirana Douglas | 2023/U/MMU/BSSE/00573 | BSE4101").alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_page_break()
    doc.add_heading("Contents", 1)
    for title, _ in SECTIONS:
        doc.add_paragraph(title)

    for title, blocks in SECTIONS:
        doc.add_heading(title, 1)
        for kind, content in blocks:
            if kind == "h":
                doc.add_heading(content, 2)
            elif kind == "p":
                doc.add_paragraph(content)
            elif kind == "code":
                p = doc.add_paragraph()
                run = p.add_run(content)
                run.font.name = "Consolas"
                run.font.size = Pt(8)
            elif kind in ("ul", "ol"):
                style = "List Bullet" if kind == "ul" else "List Number"
                for item in content:
                    doc.add_paragraph(item, style=style)
            elif kind == "table":
                table = doc.add_table(rows=1, cols=len(content[0]))
                table.style = "Table Grid"
                for col, value in enumerate(content[0]):
                    table.rows[0].cells[col].text = value
                    for run in table.rows[0].cells[col].paragraphs[0].runs:
                        run.bold = True
                for row in content[1:]:
                    cells = table.add_row().cells
                    for col, value in enumerate(row):
                        cells[col].text = value
        doc.add_paragraph()

    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer.add_run("MMU Room Verification System | Detailed Technical Documentation | 4 December 2026")
    doc.save(path)


pdf_path = OUT / "Technical_Documentation.pdf"
docx_path = OUT / "Technical_Documentation.docx"
build_pdf(pdf_path)
build_docx(docx_path)
print(f"Generated:\n{pdf_path}\n{docx_path}")
