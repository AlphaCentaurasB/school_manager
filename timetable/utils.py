# ================================
# timetable/utils.py (FULL)
# ================================
from __future__ import annotations
from collections import defaultdict
from datetime import time
import uuid

from django.db import transaction

from academics.models import TeachingAssignment
from .models import (
    DAYS,
    GradeLessonSetting,
    SchoolDayConfig,
    SubjectRequirement,
    PeriodSlot,
    Lesson,
    add_minutes,
)


# ------------------------------------------------------------
# Internal: Build/refresh PeriodSlots for a classroom
# ------------------------------------------------------------
@transaction.atomic
def _ensure_period_slots(classroom) -> list[PeriodSlot]:
    """
    Rebuilds PeriodSlot rows for Monday–Friday using SchoolDayConfig and the
    per-grade lesson duration. It skips over short break and lunch windows.
    Returns the list of created slots.
    """
    # Determine duration (default 40 when not set)
    duration_obj = getattr(classroom, "lesson_setting", None)
    duration_min = duration_obj.lesson_duration if duration_obj else 40

    created: list[PeriodSlot] = []

    for day, _label in DAYS:
        cfg = (
            SchoolDayConfig.objects.filter(classroom=classroom, day_of_week=day).first()
            or SchoolDayConfig(
                classroom=classroom,
                day_of_week=day,
                start_time=time(8, 0),
                end_time=time(16, 0),
                short_break_start=time(10, 40),
                short_break_end=time(11, 0),
                lunch_start=time(13, 0),
                lunch_end=time(14, 0),
            )
        )

        # Clear existing day slots to keep schedule consistent with latest config
        PeriodSlot.objects.filter(classroom=classroom, day_of_week=day).delete()

        current = cfg.start_time
        index = 1

        def in_breaks(t: time) -> bool:
            for b_start, b_end in cfg.breaks():
                if b_start <= t < b_end:
                    return True
            return False

        while add_minutes(current, duration_min) <= cfg.end_time:
            # If we are inside a break, jump forward to the end of that break
            if in_breaks(current):
                for b_start, b_end in cfg.breaks():
                    if b_start <= current < b_end:
                        current = b_end
                        break
                continue

            end_t = add_minutes(current, duration_min)

            # If this slot would cross a break, jump to end of that break and retry
            jumped = False
            for b_start, b_end in cfg.breaks():
                if current < b_start < end_t:
                    current = b_end
                    jumped = True
                    break
            if jumped:
                continue

            slot = PeriodSlot.objects.create(
                classroom=classroom,
                day_of_week=day,
                index=index,
                start_time=current,
                end_time=end_t,
            )
            created.append(slot)
            index += 1
            current = end_t

    return created


# ------------------------------------------------------------
# Public: Generate timetable for one classroom and term
# ------------------------------------------------------------
@transaction.atomic
def generate_timetable_for_classroom(*, term, classroom) -> dict:
    """
    1) Rebuilds the period slots for the classroom (Mon–Fri)
    2) Loads SubjectRequirement (creates defaults from TeachingAssignment if absent)
    3) Greedy schedules per day, placing high priority first
    4) Avoids teacher double-booking; classroom conflicts are inherently avoided
    5) Places double lessons where allowed and contiguous slots exist

    Returns a summary dict with counts of unplaced lesson units per subject.
    """
    # 1) Rebuild period slots
    slots = _ensure_period_slots(classroom)

    # 2) Load subject requirements or derive defaults
    reqs = list(
        SubjectRequirement.objects.filter(classroom=classroom).select_related("subject")
    )

    if not reqs:
        # Bootstrap from TeachingAssignment subjects for this class+term
        subj_ids = (
            TeachingAssignment.objects.filter(classroom=classroom, term=term)
            .values_list("subject_id", flat=True)
            .distinct()
        )
        for sid in subj_ids:
            SubjectRequirement.objects.create(
                classroom=classroom,
                subject_id=sid,
                lessons_per_week=5,
                allow_double=False,
                priority=3,
            )
        reqs = list(
            SubjectRequirement.objects.filter(classroom=classroom).select_related("subject")
        )

    # 3) Map each subject to its (single) TeachingAssignment for this class+term
    assignments = (
        TeachingAssignment.objects.filter(classroom=classroom, term=term)
        .select_related("teacher", "subject")
    )
    subject_to_assignment = {a.subject_id: a for a in assignments}

    # 4) Reset any prior timetable for this classroom+term
    Lesson.objects.filter(classroom=classroom, term=term).delete()

    # 5) Prepare slot access: group by day
    by_day: dict[int, list[PeriodSlot]] = defaultdict(list)
    for s in slots:
        by_day[s.day_of_week].append(s)
    for d in by_day:
        by_day[d].sort(key=lambda s: s.index)

    # 6) Prepare demand list (sorted by priority descending, then allow_double)
    demand = []
    for r in reqs:
        demand.append({
            "req": r,
            "remaining": r.lessons_per_week,
        })
    demand.sort(key=lambda x: (x["req"].priority, x["req"].allow_double), reverse=True)

    # 7) Track teacher occupancy by (day,index)
    teacher_busy: dict[tuple[int, int], set[int]] = defaultdict(set)

    def can_place(assign: TeachingAssignment | None, slot: PeriodSlot) -> bool:
        if assign is None:
            return False
        if assign.teacher_id in teacher_busy[(slot.day_of_week, slot.index)]:
            return False
        if Lesson.objects.filter(term=term, period=slot).exists():
            return False
        return True

    # 8) Iterate day by day, slot by slot, placing highest-priority feasible demand
    for day in range(0, 5):
        day_slots = by_day.get(day, [])
        i = 0
        while i < len(day_slots):
            slot = day_slots[i]
            placed = False

            for d in demand:
                if d["remaining"] <= 0:
                    continue
                r: SubjectRequirement = d["req"]
                assign = subject_to_assignment.get(r.subject_id)

                # Try to place a double lesson first if allowed and next slot free
                if r.allow_double and i + 1 < len(day_slots):
                    slot2 = day_slots[i + 1]
                    if can_place(assign, slot) and can_place(assign, slot2):
                        gid = uuid.uuid4().hex[:12]
                        Lesson.objects.create(
                            classroom=classroom,
                            term=term,
                            assignment=assign,
                            period=slot,
                            double_group_id=gid,
                        )
                        Lesson.objects.create(
                            classroom=classroom,
                            term=term,
                            assignment=assign,
                            period=slot2,
                            double_group_id=gid,
                        )
                        teacher_busy[(slot.day_of_week, slot.index)].add(assign.teacher_id)
                        teacher_busy[(slot2.day_of_week, slot2.index)].add(assign.teacher_id)
                        d["remaining"] = max(0, d["remaining"] - 2)
                        i += 2
                        placed = True
                        break

                # Otherwise try a single lesson
                if can_place(assign, slot):
                    Lesson.objects.create(
                        classroom=classroom,
                        term=term,
                        assignment=assign,
                        period=slot,
                    )
                    teacher_busy[(slot.day_of_week, slot.index)].add(assign.teacher_id)
                    d["remaining"] = max(0, d["remaining"] - 1)
                    i += 1
                    placed = True
                    break

            if not placed:
                # Leave free and move on
                i += 1

    # 9) Summarize unmet demand
    unplaced = {d["req"].subject.name: d["remaining"] for d in demand if d["remaining"] > 0}

    return {
        "classroom": classroom.name,
        "term": str(term),
        "unplaced": unplaced,
        "total_lessons": Lesson.objects.filter(classroom=classroom, term=term).count(),
    }
