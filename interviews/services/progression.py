"""Transactional creation and progression rules for five-round interviews."""

from django.db import transaction
from django.utils import timezone

from interviews.models import InterviewProgram, InterviewRoundAttempt

ROUND_SEQUENCE = (
    (1, InterviewRoundAttempt.RoundType.RESUME),
    (2, InterviewRoundAttempt.RoundType.TECHNICAL),
    (3, InterviewRoundAttempt.RoundType.CODING),
    (4, InterviewRoundAttempt.RoundType.HR),
    (5, InterviewRoundAttempt.RoundType.MANAGER),
)

ROUND_QUESTION_RANGES = {
    InterviewRoundAttempt.RoundType.RESUME: (5, 10),
    InterviewRoundAttempt.RoundType.TECHNICAL: (10, 20),
    InterviewRoundAttempt.RoundType.CODING: (5, 10),
    InterviewRoundAttempt.RoundType.HR: (10, 25),
    InterviewRoundAttempt.RoundType.MANAGER: (10, 20),
}


@transaction.atomic
def create_program(*, user, resume, job_category, selected_roles, experience_level, difficulty, passing_score=70):
    """Create a program and its five ordered round slots in one transaction."""
    program = InterviewProgram.objects.create(
        user=user,
        resume=resume,
        job_category=job_category,
        selected_roles=selected_roles,
        experience_level=experience_level,
        difficulty=difficulty,
        passing_score=passing_score,
    )
    InterviewRoundAttempt.objects.bulk_create([
        InterviewRoundAttempt(
            program=program,
            round_number=number,
            round_type=round_type,
            status=(
                InterviewRoundAttempt.Status.AVAILABLE
                if number == 1 else InterviewRoundAttempt.Status.LOCKED
            ),
        )
        for number, round_type in ROUND_SEQUENCE
    ])
    return program


@transaction.atomic
def start_round(*, user, attempt_id):
    attempt = InterviewRoundAttempt.objects.select_for_update().select_related("program").get(
        pk=attempt_id, program__user=user
    )
    if attempt.status != InterviewRoundAttempt.Status.AVAILABLE:
        raise ValueError("This round is not currently available.")
    attempt.status = InterviewRoundAttempt.Status.IN_PROGRESS
    attempt.started_at = timezone.now()
    attempt.save(update_fields=["status", "started_at"])
    return attempt


@transaction.atomic
def complete_round(*, user, attempt_id, score):
    """Record a round result and unlock the next round only after a pass."""
    attempt = InterviewRoundAttempt.objects.select_for_update().select_related("program").get(
        pk=attempt_id, program__user=user
    )
    if attempt.status != InterviewRoundAttempt.Status.IN_PROGRESS:
        raise ValueError("Only an in-progress round can be completed.")
    if score < 0 or score > 100:
        raise ValueError("Score must be between 0 and 100.")

    now = timezone.now()
    passed = score >= attempt.program.passing_score
    attempt.score = score
    attempt.status = (
        InterviewRoundAttempt.Status.PASSED if passed else InterviewRoundAttempt.Status.FAILED
    )
    attempt.completed_at = now
    attempt.save(update_fields=["score", "status", "completed_at"])

    if passed and attempt.round_number < 5:
        next_round = InterviewRoundAttempt.objects.select_for_update().filter(
            program=attempt.program,
            round_number=attempt.round_number + 1,
            attempt_number=1,
        ).first()
        if next_round and next_round.status == InterviewRoundAttempt.Status.LOCKED:
            next_round.status = InterviewRoundAttempt.Status.AVAILABLE
            next_round.save(update_fields=["status"])
    elif passed and attempt.round_number == 5:
        attempt.program.status = InterviewProgram.Status.COMPLETED
        attempt.program.completed_at = now
        attempt.program.save(update_fields=["status", "completed_at"])

    return attempt


@transaction.atomic
def retry_round(*, user, attempt_id):
    """Create a fresh attempt after failure; retries are intentionally unlimited."""
    failed = InterviewRoundAttempt.objects.select_for_update().select_related("program").get(
        pk=attempt_id, program__user=user
    )
    if failed.status != InterviewRoundAttempt.Status.FAILED:
        raise ValueError("Only a failed round can be retried.")
    if failed.program.status == InterviewProgram.Status.COMPLETED:
        raise ValueError("This interview program is already completed.")

    latest = InterviewRoundAttempt.objects.filter(
        program=failed.program, round_number=failed.round_number
    ).order_by("-attempt_number").first()
    if latest.pk != failed.pk:
        raise ValueError("A newer attempt already exists for this round.")

    previous_rounds = InterviewRoundAttempt.objects.filter(
        program=failed.program, round_number__lt=failed.round_number,
        status=InterviewRoundAttempt.Status.PASSED,
    ).values_list("round_number", flat=True).distinct()
    if len(previous_rounds) != failed.round_number - 1:
        raise ValueError("Previous rounds must be passed before retrying this round.")

    return InterviewRoundAttempt.objects.create(
        program=failed.program,
        round_number=failed.round_number,
        round_type=failed.round_type,
        attempt_number=failed.attempt_number + 1,
        status=InterviewRoundAttempt.Status.AVAILABLE,
    )
