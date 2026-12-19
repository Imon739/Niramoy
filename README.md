# NIRAMOY (নিরাময়) — Smart Health & Diet Management System

NIRAMOY is a full-stack Smart Health & Diet Management System built with **HTML5 / CSS3 / Vanilla JavaScript**, **Django + Django REST Framework**, **TiDB Cloud / MySQL**, **Django Allauth (Google OAuth 2.0)**, and **Django Channels (WebSockets + Daphne)**.

## Project Structure

```text
Niramoy/
├── Backend/
│   ├── manage.py
│   ├── requirements.txt
│   ├── scripts/
│   │   └── seed_db.py
│   ├── src/
│   │   ├── config/          # settings.py, urls.py, asgi.py, wsgi.py
│   │   ├── middleware/      # role-based permissions
│   │   ├── modules/         # accounts, health, nutrition, blog, communication, reports
│   │   └── utils/           # firebase_auth, upload validation
│   └── uploads/             # avatars, blog_covers
├── Frontend/
│   ├── templates/           # Django HTML templates
│   └── static/              # CSS3, Vanilla JS, and images
├── .env.example
├── .gitignore
└── README.md
```

## Setup & Run

1. **Install dependencies:**
   ```powershell
   pip install -r Backend/requirements.txt
   ```
2. **Configure environment:**
   Copy `.env.example` to `.env` and configure your TiDB Cloud / MySQL database credentials, `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, and `ADMIN_EMAIL`.
3. **Migrate & Seed Database:**
   ```powershell
   cd Backend
   python manage.py migrate
   python manage.py seed_niramoy
   ```
4. **Start the ASGI Server (HTTP + WebSockets):**
   ```powershell
   python manage.py runserver
   ```
   Visit `http://127.0.0.1:8000/`.

## Authentication-only mode

Feature freezes are enabled by default for health profiles and tracking, nutrition tracking,
food database operations, meal plans, messaging, blog writing and engagement, real-time
notifications, advanced filtering, exports, and reports/analytics. The existing account,
registration, login/logout, Google OAuth, role, dietitian approval, and account-management
flows remain available. Existing templates and static assets are unchanged.

The backend returns HTTP 503 with `This feature is temporarily unavailable.` for frozen API
operations and feature-admin pages. Feature pages remain rendered with the standard
unavailable notice, and their write requests are rejected. No tables or migrations are
removed or modified. To restore a feature, set its corresponding key in
`config.feature_flags.FROZEN_FEATURES` to `False`; for a deployment-specific override, define
`FROZEN_FEATURES` in Django settings with the desired key set to `False`.
