import logging
import re

from ai.prompts.job_match_prompts import JOB_MATCH_SYSTEM_PROMPT, build_job_match_prompt
from ai.services.ai_service import AIServiceError, AIServiceUnavailable, call_ai_json

logger = logging.getLogger("ai")

REQUIRED_KEYS = {
    "match_percentage", "matching_skills", "missing_skills", "important_keywords",
    "recommended_skills_to_learn", "resume_improvements", "interview_topics",
    "priority_high", "priority_medium", "priority_low",
}

# A reasonably broad skill vocabulary to scan both texts for in the mock fallback.
COMMON_SKILLS = [
    "python", "django", "flask", "fastapi", "sql", "postgresql", "mysql", "sqlite",
    "git", "github", "rest api", "graphql", "docker", "kubernetes", "aws", "azure",
    "gcp", "javascript", "typescript", "html", "css", "react", "vue", "angular",
    "celery", "redis", "nginx", "linux", "ci/cd", "unit testing", "pytest", "agile",
]


class JobMatchResult:
    def __init__(self, data, used_ai):
        self.match_percentage = int(data.get("match_percentage", 0))
        self.matching_skills = list(data.get("matching_skills", []))
        self.missing_skills = list(data.get("missing_skills", []))
        self.important_keywords = list(data.get("important_keywords", []))
        self.recommended_skills_to_learn = list(data.get("recommended_skills_to_learn", []))
        self.resume_improvements = list(data.get("resume_improvements", []))
        self.interview_topics = list(data.get("interview_topics", []))
        self.priority_high = list(data.get("priority_high", []))
        self.priority_medium = list(data.get("priority_medium", []))
        self.priority_low = list(data.get("priority_low", []))
        self.used_ai = used_ai
        self.raw = data


def _validate_ai_response(data):
    if not isinstance(data, dict):
        raise AIServiceError("AI response was not a JSON object.")
    missing = REQUIRED_KEYS - set(data.keys())
    if missing:
        raise AIServiceError(f"AI response missing required keys: {missing}")
    pct = data["match_percentage"]
    if not isinstance(pct, (int, float)) or not (0 <= pct <= 100):
        raise AIServiceError("AI response field 'match_percentage' is not a valid 0-100 score.")


def _find_skills(text):
    text_lower = text.lower()
    found = set()
    for skill in COMMON_SKILLS:
        if re.search(r"\b" + re.escape(skill) + r"\b", text_lower):
            found.add(skill)
    return found


def _mock_job_match(resume_text, job_description_text):
    """
    Deterministic keyword-overlap fallback used when no AI provider is
    configured. Not a substitute for real semantic matching, but gives a
    genuinely useful signal rather than a random number.
    """
    resume_skills = _find_skills(resume_text)
    jd_skills = _find_skills(job_description_text)

    matching = sorted(resume_skills & jd_skills)
    missing = sorted(jd_skills - resume_skills)

    match_pct = round((len(matching) / len(jd_skills)) * 100) if jd_skills else 0

    # Simple priority split: first half of missing skills = high, rest split medium/low.
    high, medium, low = [], [], []
    for i, skill in enumerate(missing):
        if i < max(1, len(missing) // 3):
            high.append(skill)
        elif i < max(2, 2 * len(missing) // 3):
            medium.append(skill)
        else:
            low.append(skill)

    resume_improvements = []
    if missing:
        resume_improvements.append(
            f"Consider adding experience with: {', '.join(missing[:5])}."
        )
    if not resume_skills:
        resume_improvements.append("Add a clear, keyword-rich Skills section to your resume.")

    return {
        "match_percentage": match_pct,
        "matching_skills": matching,
        "missing_skills": missing,
        "important_keywords": sorted(jd_skills),
        "recommended_skills_to_learn": missing[:5],
        "resume_improvements": resume_improvements,
        "interview_topics": matching[:5] or sorted(jd_skills)[:5],
        "priority_high": high,
        "priority_medium": medium,
        "priority_low": low,
    }


def match_resume_to_job(resume_text, job_description_text):
    """
    Compares resume text against a job description and returns a
    JobMatchResult. Tries the real AI first; falls back to a deterministic
    keyword-overlap heuristic if no API key is configured or the AI call fails.
    """
    if not resume_text.strip() or not job_description_text.strip():
        return JobMatchResult(
            {
                "match_percentage": 0, "matching_skills": [], "missing_skills": [],
                "important_keywords": [], "recommended_skills_to_learn": [],
                "resume_improvements": ["Both a resume and a job description are needed to run a match."],
                "interview_topics": [], "priority_high": [], "priority_medium": [], "priority_low": [],
            },
            used_ai=False,
        )

    try:
        system_prompt = JOB_MATCH_SYSTEM_PROMPT
        user_prompt = build_job_match_prompt(resume_text, job_description_text)
        data = call_ai_json(system_prompt, user_prompt)
        _validate_ai_response(data)
        return JobMatchResult(data, used_ai=True)

    except AIServiceUnavailable:
        logger.info("AI service unavailable — using mock job match analysis.")
        return JobMatchResult(_mock_job_match(resume_text, job_description_text), used_ai=False)

    except AIServiceError:
        logger.warning("AI job match failed — falling back to mock analysis.")
        return JobMatchResult(_mock_job_match(resume_text, job_description_text), used_ai=False)
