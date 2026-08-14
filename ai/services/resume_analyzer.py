import logging

from ai.prompts.resume_prompts import RESUME_ANALYSIS_SYSTEM_PROMPT, build_resume_analysis_prompt
from ai.services.ai_service import AIServiceError, AIServiceUnavailable, call_ai_json

logger = logging.getLogger("ai")

REQUIRED_KEYS = {
    "score", "ats_score", "keyword_score", "strengths", "weaknesses",
    "recommendations", "missing_keywords", "detected_skills", "formatting_issues",
}


class ResumeAnalysisResult:
    """Normalized result shape returned by analyze_resume(), regardless of
    whether it came from the real AI or the mock fallback."""

    def __init__(self, data, used_ai):
        self.score = int(data.get("score", 0))
        self.ats_score = int(data.get("ats_score", 0))
        self.keyword_score = int(data.get("keyword_score", 0))
        self.strengths = list(data.get("strengths", []))
        self.weaknesses = list(data.get("weaknesses", []))
        self.recommendations = list(data.get("recommendations", []))
        self.missing_keywords = list(data.get("missing_keywords", []))
        self.detected_skills = list(data.get("detected_skills", []))
        self.formatting_issues = list(data.get("formatting_issues", []))
        self.used_ai = used_ai
        self.raw = data


def _validate_ai_response(data):
    if not isinstance(data, dict):
        raise AIServiceError("AI response was not a JSON object.")
    missing = REQUIRED_KEYS - set(data.keys())
    if missing:
        raise AIServiceError(f"AI response missing required keys: {missing}")
    for score_key in ("score", "ats_score", "keyword_score"):
        value = data[score_key]
        if not isinstance(value, (int, float)) or not (0 <= value <= 100):
            raise AIServiceError(f"AI response field '{score_key}' is not a valid 0-100 score.")


def _mock_analysis(resume_text):
    """
    Deterministic, non-random fallback used when no AI provider is configured.
    Gives a genuinely useful (if generic) analysis based on simple heuristics
    over the extracted text, rather than a random score.
    """
    text_lower = resume_text.lower()
    word_count = len(resume_text.split())

    common_skills = [
        "python", "django", "flask", "sql", "postgresql", "mysql", "git",
        "rest api", "docker", "aws", "javascript", "html", "css", "react",
    ]
    detected = [s for s in common_skills if s in text_lower]

    strengths, weaknesses, recommendations, missing_keywords = [], [], [], []

    if detected:
        strengths.append(f"Resume mentions relevant technical skills: {', '.join(detected)}.")
    else:
        weaknesses.append("No common technical keywords were detected in the resume text.")
        recommendations.append("Add a clear Skills section listing your programming languages and tools.")

    if word_count < 150:
        weaknesses.append("Resume content looks short — may be missing detail on projects or experience.")
        recommendations.append("Expand project and experience descriptions with specifics and outcomes.")
    else:
        strengths.append("Resume has a reasonable amount of content for a technical review.")

    for kw in ("docker", "aws", "rest api"):
        if kw not in text_lower:
            missing_keywords.append(kw)

    base_score = 50 + min(len(detected) * 5, 30)
    ats_score = base_score - 5
    keyword_score = min(len(detected) * 10, 100)

    return {
        "score": min(base_score, 100),
        "ats_score": max(ats_score, 0),
        "keyword_score": keyword_score,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "recommendations": recommendations,
        "missing_keywords": missing_keywords,
        "detected_skills": detected,
        "formatting_issues": [],
    }


def analyze_resume(resume_text, target_role=""):
    """
    Analyzes resume text and returns a ResumeAnalysisResult.
    Tries the real AI service first; falls back to a heuristic mock analysis
    if no API key is configured or the AI call fails, so the feature always
    returns something useful rather than erroring out for the user.
    """
    if not resume_text or not resume_text.strip():
        return ResumeAnalysisResult(
            {
                "score": 0, "ats_score": 0, "keyword_score": 0,
                "strengths": [], "weaknesses": ["No text could be extracted from this resume."],
                "recommendations": ["Re-upload a text-based PDF or DOCX (not a scanned image)."],
                "missing_keywords": [], "detected_skills": [], "formatting_issues": [],
            },
            used_ai=False,
        )

    try:
        system_prompt = RESUME_ANALYSIS_SYSTEM_PROMPT
        user_prompt = build_resume_analysis_prompt(resume_text, target_role)
        data = call_ai_json(system_prompt, user_prompt)
        _validate_ai_response(data)
        return ResumeAnalysisResult(data, used_ai=True)

    except AIServiceUnavailable:
        logger.info("AI service unavailable — using mock resume analysis.")
        return ResumeAnalysisResult(_mock_analysis(resume_text), used_ai=False)

    except AIServiceError:
        logger.warning("AI resume analysis failed — falling back to mock analysis.")
        return ResumeAnalysisResult(_mock_analysis(resume_text), used_ai=False)
