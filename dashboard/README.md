# Dashboard (React)

`dist/` holds the pre-built site that the backend serves, so you do not need Node to run the system.

To change the interface: edit files in `src/`, then rebuild.

Lecturers have separate Dashboard, My lectures, and My check-ins pages. The weekly lecture page shows all scheduled lectures and their check-in/completion status; personal check-in history is shown on its own sidebar page.

The H.O.D. Timetable page generates an import-ready demo CSV for the next Monday–Friday each time it is downloaded. Its lecturer, room, time, and course entries stay constant while the dates move forward each week. CSV imports support comma, semicolon, or tab separators and common header variations such as `Lecturer Email`, `Room Code`, `Start Time`, and `Course Name`. Times may be entered as `8:00` or `08:00`.

The login screen and sidebar use the supplied university logo. The dark theme switches to a logo variant with only the university title recolored white.
On desktop, use the three-line button in the top bar to switch between the full sidebar and the compact icon rail.
Select the account card to update your own name and email address or change your password. Log out with the power button in the top bar.

    npm install
    npm run build        (writes dist/)

For live editing while you work: `npm run dev` (opens http://localhost:5173 and talks to the backend on port 3000).
