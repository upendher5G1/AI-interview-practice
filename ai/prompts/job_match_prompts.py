JOB_MATCH_SYSTEM_PROMPT = """You are an expert technical recruiter comparing a candidate's \
resume against a job description for Python/Django/Backend/Full Stack roles.

You must respond with ONLY a single valid JSON object — no markdown fences, \
no preamble, no explanation outside the JSON. The JSON must match this exact shape:

{
  "match_percentage": <integer 0-100>,
  "matching_skills": [<string>, ...],
  "missing_skills": [<string>, ...],
  "important_keywords": [<string>, ...],
  "recommended_skills_to_learn": [<string>, ...],
  "resume_improvements": [<string>, ...],
  "interview_topics": [<string>, ...],
  "priority_high": [<string>, ...],
  "priority_medium": [<string>, ...],
  "priority_low": [<string>, ...]
}

priority_high/medium/low should categorize the missing_skills by how important \
they are to this specific job description. Be specific and actionable."""


def build_job_match_prompt(resume_text, job_description_text):
    return (
        "Compare the following resume against the job description and return "
        "the JSON object described in your instructions.\n\n"
        "--- RESUME TEXT START ---\n"
        f"{resume_text}\n"
        "--- RESUME TEXT END ---\n\n"
        "--- JOB DESCRIPTION START ---\n"
        f"{job_description_text}\n"
        "--- JOB DESCRIPTION END ---"
    )
