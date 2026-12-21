"""AI-assisted review of coding submissions (no code execution in this phase)."""
import logging

from ai.prompts.coding_evaluation_prompts import (
    CODING_EVALUATION_SYSTEM_PROMPT, build_coding_evaluation_prompt,
)
from ai.services.ai_service import AIServiceError, AIServiceUnavailable, call_ai_json
from ai.services.answer_evaluator import AnswerEvaluationResult, REQUIRED_KEYS

logger = logging.getLogger("ai")


def evaluate_coding_submission(question_text, submission, job_role="", experience_level=""):
    try:
        data = call_ai_json(
            CODING_EVALUATION_SYSTEM_PROMPT,
            build_coding_evaluation_prompt(question_text, submission, job_role, experience_level),
            max_tokens=1800,
        )
        if not isinstance(data, dict) or REQUIRED_KEYS - set(data):
            raise AIServiceError("AI coding evaluation returned an incomplete response.")
        return AnswerEvaluationResult(data, used_ai=True)
    except (AIServiceUnavailable, AIServiceError):
        logger.info("Coding AI unavailable; using transparent static fallback evaluation.")
        lower = submission.lower()
        indicators = ("def ", "function ", "return", "for ", "while ", "class ", "=>")
        has_code = any(token in lower for token in indicators)
        score = 7.0 if has_code else 6.0
        good = ["You provided a response to the coding problem."]
        wrong = [] if has_code else ["The submission does not clearly contain executable code or structured pseudocode."]
        missing = ["Run the solution against normal, boundary, and invalid inputs.", "Explain time and space complexity."]
        return AnswerEvaluationResult({
            "score": score,
            "communication_score": 5.0,
            "technical_score": score,
            "confidence_score": 5.0,
            "structure_score": score,
            "what_was_good": good,
            "what_was_wrong": wrong,
            "what_was_missing": missing,
            "improved_answer": "Provide a complete solution, explain the algorithm, and walk through edge cases and complexity.",
            "follow_up_question": "What is the time and space complexity, and how would you test edge cases?",
        }, used_ai=False)
