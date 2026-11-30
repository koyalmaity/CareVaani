# CareVaani — Your Voice. Your Companion. Your Care.

> **Important Care Disclaimer:** CareVaani is a daily voice companion and care management tool. It is **NOT** a replacement for qualified medical professionals. In any emergency in India, call **112**.

---

## 1. Project Overview

**CareVaani** is an accessible, voice-first elderly care application built primarily for Indian senior citizens aged 50+ who live independently or away from their children, along with a consent-controlled dashboard for family caregivers.

## 2. Problem Statement

Elderly citizens living alone frequently struggle with:
- Forgetting daily medicines and schedules.
- Missing medical appointments.
- Complex smartphone interfaces with small text and confusing menus.
- Loneliness and lack of a conversational companion.
- Difficulty communicating health complaints early.
- Getting fast help during medical emergencies.
- Language barriers across regional Indian languages.

## 3. Proposed Solution

CareVaani provides a high-contrast, `20px+` accessible web application featuring:
- Browser-native **Web Speech API** voice input and text-to-speech in **English (`en-IN`)**, **Hindi (`hi-IN`)**, and **Marathi (`mr-IN`)**, with full text fallback.
- Explicit **Medicine Reminder & Dose Confirmation** workflows (never assumes dosage, never auto-marks doses as taken).
- **Daily Tasks & Medical Appointments** tracking with APScheduler background reminders.
- **Emergency SOS** with basic phrase detection, **112** guidance, and honest notification labelling (`"SIMULATED ALERT — No real message was sent."` when simulated).
- **Consent-Driven Family Dashboard** where elderly users invite family members and toggle granular backend-enforced permissions.
- A clean separation between the temporary `DemoAssistantService` and the **`backend/app/engine/`** Intelligence Engine skeleton (intentionally left completely empty for custom AI implementation).

## 4. Features

- **Home Screen:** Large microphone button, Listening/Thinking/Speaking indicators, transcript, SOS button, upcoming medicines & tasks, and non-diagnostic health symptom check-in.
- **Medicine Management:** Add, edit, delete medicines with explicit dosage and schedules; confirm dose (`I Took It`) or snooze (`Remind Later`).
- **Tasks & Appointments:** Full CRUD, task completion, and upcoming visit management.
- **Family Care Circle:** Invite codes, granular sharing consent toggles, medicine adherence summary, appointments, pending tasks, alerts, and audit activity.
- **Settings:** User profile, preferred language, speaking speed, high-contrast toggle, notification preferences, emergency contacts, and health profile.

## 5. Technology Stack

- **Frontend:** HTML5, CSS3, Vanilla JavaScript, Browser Web Speech API (zero frontend frameworks)
- **Backend:** Python 3.10+, FastAPI, Pydantic, SQLAlchemy, Alembic, APScheduler
- **Database:** PostgreSQL 16
- **AI / Notifications:** Claude API env wiring (reserved for Intelligence Engine), Demo Assistant fallback, Mock Notification Provider + optional Twilio SMS
- **Infrastructure:** Docker, Docker Compose, Nginx

## 6. Project Architecture

```text
Browser (Vanilla HTML/CSS/JS + Web Speech API)
   │
   ├──► Nginx (:3000) ──► FastAPI Backend (:8000)
   │                         ├── Security (JWT + bcrypt + Elder Consent checks)
   │                         ├── Routers (auth, users, medicines, tasks, appointments, emergency, family, history, voice, health)
   │                         ├── Services + APScheduler
   │                         ├── DemoAssistantService (temporary integration boundary)
   │                         ├── Engine Skeleton (backend/app/engine/ — intentionally empty)
   │                         └── Notification Providers (Mock / optional Twilio)
   │
   └──► PostgreSQL 16 (:5432) — 15 tables managed via SQLAlchemy + Alembic
```

## 7. Folder Structure & Implementation Status

### Implemented Files
- `frontend/`: `index.html`, `css/` (`style.css`, `dashboard.css`, `responsive.css`), `js/` (`app.js`, `api.js`, `voice-input.js`, `voice-output.js`, `language.js`, `medicines.js`, `tasks.js`, `appointments.js`, `emergency.js`, `family.js`, `settings.js`), `assets/carevaani-logo.svg`, `Dockerfile`, `nginx.conf`
- `backend/app/`: `main.py`, `config.py`, `database.py`
- `backend/app/engine/speech/`: Implemented `SpeechEngine`, `ProactiveEngine`, `KnowledgeBase`, `FasterWhisperSTT`/`MockSTT`, `GTTSProvider`/`Pyttsx3Provider`/`MockTTS`, `text_cleaner.py`, `elder_content.py`, `config.py`, `models.py`
- `backend/app/engine/actions/`: Implemented `ActionEngine`, `ActionResult`, `medicine_actions.py`, `task_actions.py`, and `emergency_actions.py` (`call_emergency_contact`, `notify_family_call_request`)
- `backend/app/models/`: All 15 entities (`User`, `Profile`, `HealthProfile`, `EmergencyContact`, `Medicine`, `MedicineSchedule`, `DoseLog`, `Task`, `Appointment`, `Conversation`, `Message`, `Alert`, `FamilyMember`, `AccessPermission`, `AuditLog`)
- `backend/app/schemas/`, `backend/app/routers/` (including `voice_routes.py` for `/voice/*`), `backend/app/services/`, `backend/app/notifications/`, `backend/app/scheduler/`, `backend/app/security/`
- `backend/alembic/`: Initial schema migration (`0001_initial_schema.py`)
- `backend/tests/`: Complete `pytest` suite
- `docker-compose.yml`, `.env.example`, `.gitignore`

### Intentionally Empty Files (Reserved for Remaining Intelligence Engine Modules)
Every `.py` file inside the remaining 8 subpackages of `backend/app/engine/` (plus `engine/__init__.py`) is **0 bytes and completely empty**:
- `backend/app/engine/__init__.py`
- `backend/app/engine/orchestrator/` (`__init__.py`, `orchestrator.py`)
- `backend/app/engine/language/` (`__init__.py`, `language_engine.py`, `language_detection.py`, `translation.py`)
- `backend/app/engine/intent/` (`__init__.py`, `intent_engine.py`, `intent_classifier.py`, `entity_extractor.py`)
- `backend/app/engine/context/` (`__init__.py`, `context_engine.py`, `conversation_manager.py`, `memory_manager.py`)
- `backend/app/engine/reasoning/` (`__init__.py`, `reasoning_engine.py`, `ai_provider.py`, `claude_provider.py`, `mock_provider.py`)
- `backend/app/engine/safety/` (`__init__.py`, `safety_engine.py`, `emergency_detector.py`, `medical_safety.py`, `action_validator.py`)
- `backend/app/engine/actions/` (`__init__.py`, `action_engine.py`, `medicine_actions.py`, `task_actions.py`, `emergency_actions.py`)
- `backend/app/engine/response/` (`__init__.py`, `response_engine.py`, `response_formatter.py`)

## 8. Local Installation Instructions (Without Docker)

1. Create and activate a Python virtual environment inside `backend/`:
   ```bash
   cd backend
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. Ensure PostgreSQL is running and set `DATABASE_URL` (or copy `.env.example` to `.env`).
3. Run database migrations:
   ```bash
   alembic upgrade head
   ```
4. Start FastAPI (serves both API and the CareVaani frontend at `http://localhost:8000`):
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```

## 9. Docker Startup Instructions (Hackathon One-Command Run)

CareVaani starts cleanly **without** creating a `.env` file or adding secret API keys:

```bash
docker compose up --build
# Or if using standalone docker-compose:
docker-compose up --build
```

- **CareVaani Web App (Nginx):** `http://localhost:3000`
- **FastAPI Backend & Interactive Docs:** `http://localhost:8000` and `http://localhost:8000/docs`
- **Health Check:** `http://localhost:8000/health`

## 10. Environment Configuration

Copy `.env.example` to `.env` if you want to customize secrets or enable optional Twilio / Claude keys:

```env
DATABASE_URL=postgresql+psycopg2://carevaani:carevaani@db:5432/carevaani
SECRET_KEY=change-me-in-production
CLAUDE_API_KEY=
TWILIO_ACCOUNT_SID=
TWILIO_AUTH_TOKEN=
TWILIO_PHONE_NUMBER=
```

## 11. Key API Endpoints

- `GET /health` — Backend & PostgreSQL connectivity check
- `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/demo-login`, `GET /api/auth/me`
- `GET/PUT /api/users/profile`, `GET/PUT /api/users/health-profile`
- `GET/POST/PUT/DELETE /api/medicines`, `POST /api/medicines/{id}/confirm`, `POST /api/medicines/{id}/remind-later`
- `GET/POST/PUT/DELETE /api/tasks`, `POST /api/tasks/{id}/complete`
- `GET/POST/PUT/DELETE /api/appointments`
- `GET/POST/DELETE /api/emergency/contacts`, `POST /api/emergency/sos`, `GET /api/emergency/alerts`
- `POST /api/family/invite`, `POST /api/family/join`, `PUT /api/family/permissions/{id}`, `GET /api/family/dashboard/{elder_id}`
- `POST /api/voice/message`, `POST /api/health/guidance`, `GET /api/history/conversations`

## 12. Testing Instructions

```bash
cd backend
pytest -v
```

## 13. Demo Instructions

1. Open `http://localhost:3000` (or `http://localhost:8000`).
2. Click **"Try as Elder (Asha Ji)"** for a pre-seeded senior profile with medicines, tasks, an appointment, and an emergency contact.
3. Test the Voice Companion by tapping the Microphone (or typing `"Mujhe subah 8 baje BP ki dawa yaad dilana"`), confirming a medicine dose (`I Took It`), or testing **Emergency SOS** (shows `112` guidance and `"SIMULATED ALERT — No real message was sent."`).
4. Invite a family member from the **Family** tab, copy the invite code, sign out, click **"Try as Family Member (Rohan)"**, and join using the invite code to test consent-controlled sharing.

## 14. Deployment Instructions

- Set a strong `SECRET_KEY` and production `DATABASE_URL` in environment variables.
- Configure `FRONTEND_ORIGINS` to your production domain(s) and serve behind HTTPS (required by browsers for Web Speech API microphone access outside `localhost`).
- Run `alembic upgrade head` before starting Gunicorn/Uvicorn workers.

## 15. Future Intelligence Engine Integration Guide

The integration boundary is located in:
- `backend/app/routers/voice.py` (`send_companion_message`)
- `backend/app/services/demo_assistant_service.py` (`DemoAssistantService.process_message`)

When you implement the Intelligence Engine inside `backend/app/engine/`:
1. Build your orchestrator pipeline inside `backend/app/engine/orchestrator/orchestrator.py` using your `speech/`, `language/`, `intent/`, `context/`, `reasoning/` (using `settings.claude_api_key` or `mock_provider.py`), `safety/`, `actions/`, and `response/` modules.
2. Update `backend/app/routers/voice.py` to call your `IntelligenceEngineOrchestrator` instead of `DemoAssistantService.process_message(db, current_user, payload)`.
3. Preserve all safety invariants: never assume medicine dosage, never auto-mark doses as taken, never diagnose or prescribe, and always prioritize `112` emergency escalation.

