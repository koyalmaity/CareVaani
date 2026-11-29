"""Temporary Demo Assistant Service (outside backend/app/engine/).

===============================================================================
FUTURE INTELLIGENCE ENGINE INTEGRATION POINT
===============================================================================
All files under `backend/app/engine/` are intentionally empty so you can build
the full CareVaani Intelligence Engine (STT/TTS, language detection, intent
classification, context memory, Claude/mock reasoning, safety validation,
action execution, and response formatting) yourself.

When your Intelligence Engine is ready:
1. Implement your orchestrator inside `backend/app/engine/orchestrator/orchestrator.py`.
2. In `backend/app/routers/voice.py` (or inside `handle_assistant_message` below),
   replace the call to `DemoAssistantService.process_message(...)` with your
   `IntelligenceEngineOrchestrator.process(...)` entry point.
3. Keep safety rules intact: never auto-mark doses taken, never assume dosage,
   never diagnose/prescribe, and always surface emergency 112 guidance.
===============================================================================
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from app.models.conversation import Conversation, Message
from app.models.user import User
from app.schemas.emergency import EmergencyTriggerRequest
from app.schemas.voice import AssistantMessageRequest, AssistantMessageResponse
from app.services import appointment_service, emergency_service, medicine_service, task_service

MEDICAL_DISCLAIMER = (
    "Important: CareVaani is a care companion and is NOT a replacement for qualified "
    "medical professionals. Never change medicine dosage without consulting your doctor."
)

HEALTH_COMPLAINT_KEYWORDS = (
    "pain",
    "fever",
    "headache",
    "dizzy",
    "dizziness",
    "cough",
    "cold",
    "nausea",
    "weak",
    "tired",
    "bukhar",
    "dard",
    "sirdard",
    "khansi",
    "jukam",
    "thakan",
    "kamzori",
    "dukh",
    "taap",
)

MEDICINE_KEYWORDS = (
    "medicine",
    "tablet",
    "pill",
    "dose",
    "dawa",
    "dawai",
    "goli",
    "bp ki dawa",
    "sugar ki dawa",
    "yaad dilana",
    "reminder",
)


class DemoAssistantService:
    """Minimal rule-based demo service providing safe temporary companion responses."""

    @staticmethod
    def _get_or_create_conversation(
        db: Session, user: User, conversation_id: Optional[int], language: str
    ) -> Conversation:
        if conversation_id:
            conv = (
                db.query(Conversation)
                .filter(Conversation.id == conversation_id, Conversation.user_id == user.id)
                .first()
            )
            if conv:
                return conv
        conv = Conversation(
            user_id=user.id,
            title="CareVaani Demo Conversation",
            language=language,
        )
        db.add(conv)
        db.commit()
        db.refresh(conv)
        return conv

    @classmethod
    def process_message(
        cls, db: Session, user: User, payload: AssistantMessageRequest
    ) -> AssistantMessageResponse:
        conv = cls._get_or_create_conversation(db, user, payload.conversation_id, payload.language)
        user_text = payload.text.strip()
        normalized = user_text.lower()

        user_msg = Message(
            conversation_id=conv.id,
            sender="user",
            content=user_text,
            language=payload.language,
            is_emergency=False,
        )
        db.add(user_msg)
        db.flush()

        # 1. Basic demo-level emergency keyword check
        matched_emergency = emergency_service.detect_basic_emergency_phrase(normalized)
        if matched_emergency:
            alert, contacts, is_simulated, label = emergency_service.trigger_emergency_sos(
                db,
                user,
                EmergencyTriggerRequest(
                    reason=f"Emergency phrase detected in demo assistant: '{user_text}'",
                    trigger_phrase=matched_emergency,
                ),
            )
            reply = (
                "Emergency guidance activated! Please stay calm and call 112 immediately. "
                f"{label}"
            )
            if payload.language == "hi-IN":
                reply = (
                    "आपातकालीन सहायता सक्रिय! कृपया शांत रहें और तुरंत 112 पर कॉल करें। "
                    f"({label})"
                )
            elif payload.language == "mr-IN":
                reply = (
                    "आणीबाणी मदत सुरू केली आहे! कृपया शांत राहा आणि ताबडतोब 112 वर कॉल करा. "
                    f"({label})"
                )

            assistant_msg = Message(
                conversation_id=conv.id,
                sender="assistant",
                content=reply,
                language=payload.language,
                is_emergency=True,
            )
            db.add(assistant_msg)
            db.commit()
            return AssistantMessageResponse(
                conversation_id=conv.id,
                reply_text=reply,
                language=payload.language,
                is_emergency=True,
                emergency_details={
                    "alert_id": alert.id,
                    "emergency_number": "112",
                    "instructions": emergency_service.EMERGENCY_INSTRUCTIONS,
                    "notification_label": label,
                    "is_simulated": is_simulated,
                    "contacts_notified": contacts,
                },
            )

        # 2. Basic demo medicine reminder phrasing (never assumes dosage or auto-saves)
        if any(k in normalized for k in MEDICINE_KEYWORDS):
            if "show" in normalized or "list" in normalized or "upcoming" in normalized or "kaunsi" in normalized:
                reminders = medicine_service.get_upcoming_medicine_reminders(db, user.id)
                if reminders:
                    summary = ", ".join(
                        f"{r['medicine_name']} ({r['dosage']}) at {r['time_of_day']}"
                        for r in reminders[:4]
                    )
                    reply = (
                        f"Your active medicine schedule includes: {summary}. "
                        "Please tap 'I Took It' on the Medicines screen after taking a dose."
                    )
                else:
                    reply = (
                        "You have no active medicines saved yet. Would you like to add one? "
                        "Please provide the exact medicine name, dosage, date/frequency, and time."
                    )
                assistant_msg = Message(
                    conversation_id=conv.id,
                    sender="assistant",
                    content=reply,
                    language=payload.language,
                )
                db.add(assistant_msg)
                db.commit()
                return AssistantMessageResponse(
                    conversation_id=conv.id,
                    reply_text=reply,
                    language=payload.language,
                )

            # Example: "Mujhe subah 8 baje BP ki dawa yaad dilana." -> ask for missing details & confirmation
            reply = (
                "I can help set a medicine reminder, but for your safety I never guess your dosage "
                "or save a medicine without your confirmation. Please confirm these 4 details: "
                "(1) Exact Medicine Name, (2) Exact Dosage (e.g., 5mg or 1 tablet), "
                "(3) Schedule/Date, and (4) Reminder Time."
            )
            if payload.language == "hi-IN":
                reply = (
                    "मैं दवा का रिमाइंडर जोड़ने में मदद कर सकता हूँ, लेकिन आपकी सुरक्षा के लिए मैं "
                    "खुराक (dosage) का अंदाज़ा नहीं लगाता। कृपया ये विवरण बताकर पुष्टि करें: "
                    "(1) दवा का सही नाम, (2) खुराक (जैसे 1 गोली या 5mg), (3) तारीख/आवृत्ति, और (4) समय।"
                )
            elif payload.language == "mr-IN":
                reply = (
                    "मी औषधाची आठवण जोडण्यास मदत करू शकतो, पण तुमच्या सुरक्षिततेसाठी मी "
                    "डोसचा अंदाज लावत नाही. कृपया हे तपशील पुष्टी करा: "
                    "(1) औषधाचे अचूक नाव, (2) डोस (उदा. 1 गोळी / 5mg), (3) वेळापत्रक, आणि (4) वेळ."
                )

            assistant_msg = Message(
                conversation_id=conv.id,
                sender="assistant",
                content=reply,
                language=payload.language,
            )
            db.add(assistant_msg)
            db.commit()
            return AssistantMessageResponse(
                conversation_id=conv.id,
                reply_text=reply,
                language=payload.language,
                requires_confirmation=True,
                suggested_action={
                    "type": "medicine_confirmation_needed",
                    "required_fields": ["name", "dosage", "date_or_frequency", "time_of_day"],
                    "raw_request": user_text,
                },
            )

        # 3. Basic health complaint safety guidance (non-diagnostic)
        if any(k in normalized for k in HEALTH_COMPLAINT_KEYWORDS):
            reply = (
                "I hear that you are not feeling well. Please rest, drink clean water if appropriate, "
                "and contact your doctor or a family caregiver if symptoms continue or worsen. "
                "If you experience chest pain, breathing trouble, fainting, or sudden weakness, call 112 immediately."
            )
            if payload.language == "hi-IN":
                reply = (
                    "आपकी तबीयत ठीक न होने की बात सुनकर मुझे चिंता है। कृपया आराम करें, पानी पिएँ "
                    "और यदि लक्षण बने रहें या बढ़ें तो अपने डॉक्टर या परिवार से संपर्क करें। "
                    "यदि सीने में दर्द, सांस लेने में कठिनाई या चक्कर आए तो तुरंत 112 पर कॉल करें।"
                )
            elif payload.language == "mr-IN":
                reply = (
                    "तुम्हाला बरे वाटत नसल्याचे समजले. कृपया विश्रांती घ्या आणि लक्षणे वाढल्यास "
                    "डॉक्टरांशी किंवा कुटुंबीयांशी संपर्क साधा. छातीत दुखणे किंवा श्वास घेण्यास त्रास "
                    "झाल्यास ताबडतोब 112 वर कॉल करा."
                )
            assistant_msg = Message(
                conversation_id=conv.id,
                sender="assistant",
                content=reply,
                language=payload.language,
            )
            db.add(assistant_msg)
            db.commit()
            return AssistantMessageResponse(
                conversation_id=conv.id,
                reply_text=reply,
                language=payload.language,
                disclaimer=MEDICAL_DISCLAIMER,
            )

        # 4. Simple task / appointment schedule summary
        if "task" in normalized or "appointment" in normalized or "doctor" in normalized or "kaam" in normalized:
            pending_tasks = task_service.list_tasks(db, user.id, status_filter="pending")
            appts = appointment_service.list_appointments(db, user.id, status_filter="upcoming")
            reply = (
                f"You currently have {len(pending_tasks)} pending task(s) and "
                f"{len(appts)} upcoming appointment(s). You can view or manage them in 'Tasks & Visits'."
            )
            assistant_msg = Message(
                conversation_id=conv.id,
                sender="assistant",
                content=reply,
                language=payload.language,
            )
            db.add(assistant_msg)
            db.commit()
            return AssistantMessageResponse(
                conversation_id=conv.id,
                reply_text=reply,
                language=payload.language,
            )

        # 5. Greeting or placeholder response in demo mode
        if any(g in normalized for g in ("hello", "hi", "namaste", "namaskar", "good morning", "good evening")):
            reply = f"Namaste {user.full_name}! I am CareVaani (Demo Assistant). How can I support you today?"
            if payload.language == "hi-IN":
                reply = f"नमस्ते {user.full_name} जी! मैं केयरवाणी (डेमो सहायक) हूँ। आज मैं आपकी क्या मदद कर सकता हूँ?"
            elif payload.language == "mr-IN":
                reply = f"नमस्कार {user.full_name}! मी केअरवाणी (डेमो सहाय्यक) आहे. आज मी तुम्हाला कशी मदत करू?"
        else:
            reply = (
                f"[Demo Assistant Mode] You said: \"{user_text}\". "
                "Full conversational AI reasoning will activate once the CareVaani Intelligence Engine "
                "is connected. Meanwhile, you can check medicines, tasks, appointments, or trigger Emergency SOS."
            )

        assistant_msg = Message(
            conversation_id=conv.id,
            sender="assistant",
            content=reply,
            language=payload.language,
        )
        db.add(assistant_msg)
        db.commit()

        return AssistantMessageResponse(
            conversation_id=conv.id,
            reply_text=reply,
            language=payload.language,
        )

