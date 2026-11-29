"""Authentication router: registration, login, current user, and hackathon demo login."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.emergency_contact import EmergencyContact
from app.models.health_profile import HealthProfile
from app.models.medicine import Medicine
from app.models.medicine_schedule import MedicineSchedule
from app.models.profile import Profile
from app.models.task import Task
from app.models.appointment import Appointment
from app.models.user import User
from app.schemas.user import TokenResponse, UserLogin, UserOut, UserRegister
from app.security.authentication import create_access_token, get_current_user
from app.security.password import hash_password, verify_password
from app.services.audit_service import record_audit

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegister, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        email=email,
        full_name=payload.full_name.strip(),
        role=payload.role,
        hashed_password=hash_password(payload.password),
        is_active=True,
    )
    db.add(user)
    db.flush()

    db.add(
        Profile(
            user_id=user.id,
            preferred_language=payload.preferred_language,
            phone=payload.phone,
        )
    )
    db.add(HealthProfile(user_id=user.id))
    db.commit()
    db.refresh(user)

    record_audit(
        db,
        action="auth.register",
        resource_type="user",
        user_id=user.id,
        actor_user_id=user.id,
        resource_id=str(user.id),
        details=f"Registered {user.role} account",
    )

    token = create_access_token(user_id=user.id, role=user.role)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.post("/login", response_model=TokenResponse)
def login(payload: UserLogin, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated.",
        )

    token = create_access_token(user_id=user.id, role=user.role)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def read_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.post("/demo-login", response_model=TokenResponse)
def demo_login(role: str = "elder", db: Session = Depends(get_db)):
    """Provision or sign in to a safe hackathon demo account without external API keys."""
    if role not in ("elder", "family"):
        raise HTTPException(status_code=400, detail="role must be 'elder' or 'family'")

    demo_email = "asha.sharma@carevaani.demo" if role == "elder" else "rohan.sharma@carevaani.demo"
    demo_name = "Asha Sharma" if role == "elder" else "Rohan Sharma"

    user = db.query(User).filter(User.email == demo_email).first()
    if not user:
        user = User(
            email=demo_email,
            full_name=demo_name,
            role=role,
            hashed_password=hash_password("CareVaaniDemo123!"),
            is_active=True,
        )
        db.add(user)
        db.flush()
        db.add(
            Profile(
                user_id=user.id,
                preferred_language="en-IN",
                age=68 if role == "elder" else 38,
                phone="+91-9876543210",
                city="Pune",
            )
        )
        db.add(
            HealthProfile(
                user_id=user.id,
                blood_group="O+" if role == "elder" else None,
                allergies="None reported",
                chronic_conditions="Mild hypertension" if role == "elder" else None,
                primary_doctor_name="Dr. Deshmukh" if role == "elder" else None,
                primary_doctor_phone="+91-9822001122" if role == "elder" else None,
            )
        )

        if role == "elder":
            med1 = Medicine(
                user_id=user.id,
                name="Amlodipine (BP)",
                dosage="5 mg (1 tablet)",
                instructions="Take after breakfast with water",
            )
            med2 = Medicine(
                user_id=user.id,
                name="Vitamin D3",
                dosage="1000 IU (1 capsule)",
                instructions="Take after lunch",
            )
            db.add_all([med1, med2])
            db.flush()
            db.add_all(
                [
                    MedicineSchedule(medicine_id=med1.id, time_of_day="08:00", frequency="daily"),
                    MedicineSchedule(medicine_id=med2.id, time_of_day="13:30", frequency="daily"),
                ]
            )
            now = datetime.now(timezone.utc)
            db.add_all(
                [
                    Task(
                        user_id=user.id,
                        title="Morning 15-minute walk",
                        description="Gentle walk in the garden",
                        category="wellness",
                        due_at=now + timedelta(hours=2),
                    ),
                    Task(
                        user_id=user.id,
                        title="Drink 2 glasses of warm water",
                        category="hydration",
                        due_at=now + timedelta(hours=1),
                    ),
                ]
            )
            db.add(
                Appointment(
                    user_id=user.id,
                    title="Monthly BP Checkup",
                    doctor_name="Dr. Deshmukh",
                    clinic_location="Sahyadri Clinic, Pune",
                    appointment_at=now + timedelta(days=2),
                    notes="Bring last week's BP log",
                )
            )
            db.add(
                EmergencyContact(
                    user_id=user.id,
                    name="Rohan Sharma",
                    relationship_label="Son",
                    phone="+91-9811122233",
                    email="rohan.sharma@carevaani.demo",
                    priority_order=1,
                    is_primary=True,
                )
            )

        db.commit()
        db.refresh(user)

    token = create_access_token(user_id=user.id, role=user.role)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))

