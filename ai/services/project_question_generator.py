import logging

from ai.prompts.project_prompts import PROJECT_QUESTIONS_SYSTEM_PROMPT, build_project_questions_prompt
from ai.services.ai_service import AIServiceError, AIServiceUnavailable, call_ai_json

logger = logging.getLogger("ai")

# Generic but genuinely useful templates, filled in with the project's own
# details, used when AI generation isn't available.
FALLBACK_TEMPLATES = [
    "Why did you choose {tech} for this project?",
    "Walk me through the architecture of {name}.",
    "How did you design the database schema for {name}?",
    "What was the most difficult challenge you faced while building {name}, and how did you solve it?",
    "How would you scale {name} to handle significantly more users?",
    "What would you improve if you rebuilt {name} today?",
    "How did you implement {apis} in this project?",
    "What testing did you do for {name}?",
]


def generate_project_questions(project):
    """
    Returns a list of question strings for the given Project. Tries the
    real AI first; falls back to filled-in generic templates using the
    project's own stated technologies/details if AI is unavailable.
    """
    try:
        data = call_ai_json(
            PROJECT_QUESTIONS_SYSTEM_PROMPT, build_project_questions_prompt(project)
        )
        questions = data.get("questions")
        if not isinstance(questions, list) or not questions:
            raise AIServiceError("AI response did not contain a non-empty 'questions' list.")
        return [str(q) for q in questions], True

    except AIServiceUnavailable:
        logger.info("AI service unavailable — using template project questions.")
        return _fallback_questions(project), False

    except AIServiceError:
        logger.warning("AI project question generation failed — using template questions.")
        return _fallback_questions(project), False


def _fallback_questions(project):
    tech = project.technologies_list[0] if project.technologies_list else "the tech stack you used"
    questions = []
    for template in FALLBACK_TEMPLATES:
        try:
            questions.append(template.format(
                name=project.name, tech=tech,
                apis=project.apis or "your APIs",
            ))
        except (KeyError, IndexError):
            continue
    return questions
