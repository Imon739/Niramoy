# NIRAMOY (নিরাময়) — Smart Health & Diet Management System

NIRAMOY is a full-stack Smart Health & Diet Management System built with **HTML5 / CSS3 / Vanilla JavaScript**, **Django + Django REST Framework**, **MySQL**, **Django Allauth (Google OAuth 2.0)**, and **Django Channels**.

## Portals & Features
- **User Portal:** Dashboard with dynamic calorie monitoring & eating habit insights, Health Profile & BMI, Meal/Water/Sleep/Weight Tracking, Dietitian-assigned Nutrition Plans, Health Blog, Weekly/Monthly Reports, and Chat.
- **Dietitian Portal:** Dashboard, My Users, Meal Plans (draft/assign/edit/delete), Blog Management (cover image upload, draft/publish/edit/delete), Messages, and Profile & Settings. (Requires Admin approval before access.)
- **Admin Portal:** Platform overview, User Management, Dietitian Approval Workflow, Food Database management, and Reports.

## Project Structure

```text
Niramoy/
├── backend/
│   ├── manage.py
│   ├── config/          # Django settings, URLs, WSGI/ASGI
│   ├── apps/            # accounts, health, nutrition, blog, communication, reports
│   └── media/           # Uploaded avatars and blog covers
├── frontend/
│   ├── templates/       # Django HTML templates (landing, accounts, dashboards, portals)
│   └── static/          # CSS3, Vanilla JS, and images
├── .env.example
├── requirements.txt
└── README.md
```

## Setup & Run

1. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```
2. **Configure environment:**
   Copy `.env.example` to `.env` and set your MySQL (`niramoy_db`) and Google OAuth credentials (`GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`).
3. **Migrate & Seed Database:**
   ```powershell
   cd backend
   python manage.py migrate
   python manage.py seed_niramoy
   ```
4. **Start the Server:**
   ```powershell
   python manage.py runserver
   ```
   Visit `http://127.0.0.1:8000/`.
