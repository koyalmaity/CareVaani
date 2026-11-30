"""Proactive companion: medicine/appointment/task reminders, daily routine, boredom
suggestions, 'call your children' nudges and technology tips.

It never talks by itself. It creates Announcements and hands them to `on_announce`,
which the SpeechEngine turns into audio and the device/app plays.
"""
import asyncio
import logging
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Awaitable, Callable, Optional

from .config import SpeechSettings
from .elder_content import (FAMILY_NUDGES, ROUTINE, SUGGESTIONS, TECH_TIPS,
                            SuggestionRotator)
from .models import Announcement

log = logging.getLogger("carevaani.proactive")
AnnounceCb = Callable[[Announcement], Awaitable[None]]


@dataclass
class Reminder:
    user_id: str
    kind: str                       # medicine | appointment | task | routine
    texts: dict                     # {"hi": "...", "en": "..."}
    time_of_day: str                # "HH:MM" 24h
    days: Optional[list] = None     # [0..6] Monday=0, None = every day
    on_date: Optional[str] = None   # "YYYY-MM-DD" for one-off (appointments)
    priority: int = 2
    last_fired: Optional[str] = None  # "YYYY-MM-DD"


@dataclass
class UserState:
    language: str = "hi"
    last_interaction: datetime = field(default_factory=datetime.now)
    last_suggestion: datetime = datetime.min
    last_family_call: Optional[datetime] = None
    family_name: str = "बेटा"        # e.g. "Rahul" / "बेटी"
    tech_tip_date: Optional[str] = None


class ProactiveEngine:
    def __init__(self, settings: SpeechSettings, on_announce: Optional[AnnounceCb] = None):
        self.s = settings
        self.on_announce = on_announce
        self.reminders: list[Reminder] = []
        self.state: dict[str, UserState] = defaultdict(UserState)
        self.pending: dict[str, deque] = defaultdict(deque)
        self._rot = SuggestionRotator()
        self._task: Optional[asyncio.Task] = None

    # ------------------------------------------------------------------ API
    def add_reminder(self, r: Reminder):
        for existing in self.reminders:
            if (
                existing.user_id == r.user_id
                and existing.kind == r.kind
                and existing.time_of_day == r.time_of_day
                and existing.on_date == r.on_date
                and existing.texts == r.texts
            ):
                return
        self.reminders.append(r)

    def add_medicine(self, user_id, name, time_of_day, hi=None, en=None):
        self.add_reminder(Reminder(
            str(user_id), "medicine",
            {"hi": hi or f"{name} की दवा लेने का समय हो गया है। खाने के बाद ले लीजिए।",
             "en": en or f"It's time for your {name} medicine. Please take it now."},
            time_of_day, priority=3))

    def add_appointment(self, user_id, doctor, date_str, time_of_day="09:00"):
        self.add_reminder(Reminder(
            str(user_id), "appointment",
            {"hi": f"आज {doctor} के साथ आपका अपॉइंटमेंट है। समय पर तैयार हो जाइए।",
             "en": f"You have an appointment with {doctor} today. Please get ready on time."},
            time_of_day, on_date=date_str, priority=3))

    def add_default_routine(self, user_id):
        uid = str(user_id)
        for key, t in (("water", "10:30"), ("lunch", "13:00"), ("walk", "17:00"),
                       ("water", "15:30"), ("dinner", "20:00"), ("sleep", "21:30")):
            self.add_reminder(Reminder(uid, "routine", ROUTINE[key], t, priority=1))

    def note_interaction(self, user_id: str, language: Optional[str] = None):
        uid = str(user_id)
        st = self.state[uid]
        st.last_interaction = datetime.now()
        if language:
            st.language = language.split("-")[0].lower().strip()

    def note_family_call(self, user_id: str):
        self.state[str(user_id)].last_family_call = datetime.now()

    def set_family_name(self, user_id: str, name: str):
        self.state[str(user_id)].family_name = name

    def pop_pending(self, user_id: str) -> list[Announcement]:
        q = self.pending[str(user_id)]
        items = list(q)
        q.clear()
        return items

    # ----------------------------------------------------------- lifecycle
    def start(self):
        if not self._task:
            self._task = asyncio.create_task(self._loop())

    async def stop(self):
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None

    async def _loop(self):
        while True:
            try:
                await self.tick(datetime.now())
            except Exception:  # noqa: BLE001
                log.exception("proactive tick failed")
            await asyncio.sleep(self.s.tick_seconds)

    # ---------------------------------------------------------------- tick
    async def tick(self, now: datetime):
        today = now.strftime("%Y-%m-%d")
        hhmm = now.strftime("%H:%M")

        # 1. Scheduled reminders
        for r in self.reminders:
            if r.last_fired == today or r.time_of_day > hhmm:
                continue
            if r.on_date and r.on_date != today:
                continue
            if r.days is not None and now.weekday() not in r.days:
                continue
            # don't fire a reminder more than 30 min late (e.g. server was off)
            due = datetime.strptime(f"{today} {r.time_of_day}", "%Y-%m-%d %H:%M")
            if now - due > timedelta(minutes=30):
                r.last_fired = today
                continue
            r.last_fired = today
            lang = self.state[r.user_id].language
            await self._emit(Announcement(r.user_id, r.kind, r.texts.get(lang) or r.texts["en"], lang, r.priority))

        # 2. Soft nudges per user (skipped in quiet hours)
        if self._is_quiet(now):
            return
        for uid, st in list(self.state.items()):
            lang = st.language if st.language in ("hi", "en") else "en"

            idle = now - st.last_interaction
            since_sugg = now - st.last_suggestion
            if (idle > timedelta(minutes=self.s.idle_minutes_before_suggestion)
                    and since_sugg > timedelta(minutes=self.s.idle_minutes_before_suggestion)):
                text = self._rot.next(uid, SUGGESTIONS[lang], "sugg")
                st.last_suggestion = now
                await self._emit(Announcement(uid, "suggestion", text, lang, 1))
                continue

            if self._family_call_due(st, now) and since_sugg > timedelta(hours=3):
                text = self._rot.next(uid, FAMILY_NUDGES[lang], "family").format(name=st.family_name)
                st.last_suggestion = now
                st.last_family_call = st.last_family_call or now - timedelta(days=self.s.family_call_after_days)
                await self._emit(Announcement(uid, "call_family", text, lang, 2))
                continue

            if hhmm >= self.s.tech_tip_time and st.tech_tip_date != today and since_sugg > timedelta(hours=1):
                st.tech_tip_date = today
                st.last_suggestion = now
                await self._emit(Announcement(uid, "tech_tip", self._rot.next(uid, TECH_TIPS[lang], "tech"), lang, 1))

    # -------------------------------------------------------------- helpers
    def _family_call_due(self, st: UserState, now: datetime) -> bool:
        last = st.last_family_call
        return last is None or (now - last) > timedelta(days=self.s.family_call_after_days)

    def _is_quiet(self, now: datetime) -> bool:
        start, end = self.s.quiet_hours
        return now.hour >= start or now.hour < end

    async def _emit(self, a: Announcement):
        self.pending[a.user_id].append(a)
        if self.on_announce:
            await self.on_announce(a)

