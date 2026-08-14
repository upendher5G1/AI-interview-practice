PROJECT_QUESTIONS_SYSTEM_PROMPT = """You are an expert technical interviewer generating \
project-specific interview questions for a fresher/junior candidate, based on a \
project they built.

You must respond with ONLY a single valid JSON object — no markdown fences, \
no preamble. The JSON must match this exact shape:

{
  "questions": [<string>, <string>, ...]
}

Generate 8-10 specific, probing questions about this exact project — its \
architecture, technology choices, database design, challenges, and how they'd \
scale or improve it. Avoid generic questions that could apply to any project."""


def build_project_questions_prompt(project):
    return (
        f"Project name: {project.name}\n"
        f"Description: {project.description}\n"
        f"Technologies: {project.technologies}\n"
        f"Features: {project.features}\n"
        f"Role: {project.role}\n"
        f"Challenges: {project.challenges}\n"
        f"Database: {project.database}\n"
        f"APIs: {project.apis}\n\n"
        "Return the JSON object described in your instructions."
    )
