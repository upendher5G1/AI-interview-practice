import logging

from ai.prompts.interview_prompts import FIRST_MOCK_QUESTION, INTERVIEW_QUESTION_SYSTEM_PROMPT, build_interview_question_prompt
from ai.services.ai_service import AIServiceError, AIServiceUnavailable, call_ai_json

logger = logging.getLogger("ai")


def generate_questions(job_role, experience_level, difficulty, interview_type, count=5):
    """
    Returns a list of `count` question strings for the given interview
    parameters. Tries the real AI first; falls back to pulling questions
    from the question bank (falling back further to a small built-in set)
    if no API key is configured or the AI call fails.
    """
    try:
        system_prompt = INTERVIEW_QUESTION_SYSTEM_PROMPT
        user_prompt = build_interview_question_prompt(
            job_role, experience_level, difficulty, interview_type, count
        )
        data = call_ai_json(system_prompt, user_prompt)
        questions = data.get("questions")
        if not isinstance(questions, list) or not questions:
            raise AIServiceError("AI response did not contain a non-empty 'questions' list.")
        return [str(q) for q in questions[:count]], True

    except AIServiceUnavailable:
        logger.info("AI service unavailable — pulling questions from the question bank.")
        return _bank_questions(job_role, difficulty, interview_type, count), False

    except AIServiceError:
        logger.warning("AI question generation failed — pulling questions from the question bank.")
        return _bank_questions(job_role, difficulty, interview_type, count), False


def _bank_questions(job_role, difficulty, interview_type, count):
    from questions.models import Question

    qs = Question.objects.filter(is_active=True)
    if job_role:
        qs = qs.filter(job_role=job_role)
    if difficulty:
        qs = qs.filter(difficulty=difficulty)
    if interview_type:
        qs = qs.filter(interview_type=interview_type)

    texts = list(qs.values_list("text", flat=True)[:count])

    if not texts:
        # Broaden the search if the specific filters returned nothing.
        texts = list(
            Question.objects.filter(is_active=True).values_list("text", flat=True)[:count]
        )

    if not texts:
        texts = [FIRST_MOCK_QUESTION]

    return texts
