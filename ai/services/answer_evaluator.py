import logging

from ai.prompts.evaluation_prompts import ANSWER_EVALUATION_SYSTEM_PROMPT, build_answer_evaluation_prompt
from ai.services.ai_service import AIServiceError, AIServiceUnavailable, call_ai_json

logger = logging.getLogger("ai")

REQUIRED_KEYS = {
    "score", "communication_score", "technical_score", "confidence_score",
    "structure_score", "what_was_good", "what_was_wrong", "what_was_missing",
    "improved_answer", "follow_up_question",
}


class AnswerEvaluationResult:
    def __init__(self, data, used_ai):
        self.score = float(data.get("score", 0))
        self.communication_score = float(data.get("communication_score", 0))
        self.technical_score = float(data.get("technical_score", 0))
        self.confidence_score = float(data.get("confidence_score", 0))
        self.structure_score = float(data.get("structure_score", 0))
        self.what_was_good = list(data.get("what_was_good", []))
        self.what_was_wrong = list(data.get("what_was_wrong", []))
        self.what_was_missing = list(data.get("what_was_missing", []))
        self.improved_answer = str(data.get("improved_answer", ""))
        self.follow_up_question = str(data.get("follow_up_question", ""))
        self.used_ai = used_ai
        self.raw = data


def _validate_ai_response(data):
    if not isinstance(data, dict):
        raise AIServiceError("AI response was not a JSON object.")
    missing = REQUIRED_KEYS - set(data.keys())
    if missing:
        raise AIServiceError(f"AI response missing required keys: {missing}")


def _mock_evaluation(question_text, answer_text):
    """
    Deterministic heuristic fallback: not a substitute for real evaluation,
    but gives useful, non-random signal based on answer length/structure
    so the mock interview flow still works end-to-end without an API key.
    """
    word_count = len(answer_text.split())
    what_was_good, what_was_wrong, what_was_missing = [], [], []

    if word_count < 15:
        what_was_wrong.append("The answer is very short — expand with more detail and examples.")
        base_score = 3.0
    elif word_count < 40:
        what_was_good.append("The answer addresses the question at a reasonable length.")
        base_score = 6.0
    else:
        what_was_good.append("The answer is detailed and thorough.")
        base_score = 7.5

    if "?" in answer_text:
        what_was_wrong.append("Avoid answering a question with another question.")
        base_score -= 0.5

    if not any(kw in answer_text.lower() for kw in ("project", "experience", "example", "built", "worked")):
        what_was_missing.append("A concrete example or project reference would strengthen this answer.")

    base_score = max(0, min(10, base_score))

    return {
        "score": base_score,
        "communication_score": base_score,
        "technical_score": base_score,
        "confidence_score": base_score,
        "structure_score": base_score,
        "what_was_good": what_was_good,
        "what_was_wrong": what_was_wrong,
        "what_was_missing": what_was_missing,
        "improved_answer": (
            f"A stronger answer to '{question_text}' would include a specific example, "
            "the actions you took, and the measurable outcome."
        ),
        "follow_up_question": "Can you walk me through a specific example from your experience?",
    }


def evaluate_answer(question_text, answer_text, job_role="", experience_level=""):
    """
    Evaluates a candidate's answer and returns an AnswerEvaluationResult.
    Tries the real AI first; falls back to a heuristic evaluation if no
    API key is configured or the AI call fails.
    """
    if not answer_text.strip():
        return AnswerEvaluationResult(
            {
                "score": 0, "communication_score": 0, "technical_score": 0,
                "confidence_score": 0, "structure_score": 0,
                "what_was_good": [], "what_was_wrong": ["No answer was provided."],
                "what_was_missing": ["An actual answer to the question."],
                "improved_answer": "", "follow_up_question": "",
            },
            used_ai=False,
        )

    try:
        system_prompt = ANSWER_EVALUATION_SYSTEM_PROMPT
        user_prompt = build_answer_evaluation_prompt(question_text, answer_text, job_role, experience_level)
        data = call_ai_json(system_prompt, user_prompt)
        _validate_ai_response(data)
        return AnswerEvaluationResult(data, used_ai=True)

    except AIServiceUnavailable:
        logger.info("AI service unavailable — using heuristic answer evaluation.")
        return AnswerEvaluationResult(_mock_evaluation(question_text, answer_text), used_ai=False)

    except AIServiceError:
        logger.warning("AI answer evaluation failed — falling back to heuristic evaluation.")
        return AnswerEvaluationResult(_mock_evaluation(question_text, answer_text), used_ai=False)
