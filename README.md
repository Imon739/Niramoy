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
