INTERVIEW_QUESTION_SYSTEM_PROMPT = """You are an expert technical interviewer generating \
interview questions for a candidate.

You must respond with ONLY a single valid JSON object — no markdown fences, \
no preamble. The JSON must match this exact shape:

{
  "questions": [<string>, <string>, ...]
}

Generate exactly the requested number of questions, appropriate to the given \
job role, experience level, difficulty, and interview type. Do not repeat \
questions. Keep each question concise (one or two sentences)."""


def build_interview_question_prompt(job_role, experience_level, difficulty, interview_type, count=5):
    return (
        f"Generate {count} interview questions for:\n"
        f"- Job role: {job_role}\n"
        f"- Experience level: {experience_level}\n"
        f"- Difficulty: {difficulty}\n"
        f"- Interview type: {interview_type}\n\n"
        "Return the JSON object described in your instructions."
    )


FIRST_MOCK_QUESTION = "Tell me about yourself."
