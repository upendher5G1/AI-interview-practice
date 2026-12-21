ROUND_QUESTION_SYSTEM_PROMPT = """You are a senior interviewer designing a realistic structured job interview.
Return ONLY valid JSON in this exact shape: {\"questions\": [{\"text\": \"...\", \"competency\": \"...\"}]}.
Generate exactly the requested number of distinct, role-specific questions. Match the round type and candidate experience level. Questions must be answerable by the candidate and must not assume experience they do not have. Use the resume context when supplied. Do not include answers, numbering, markdown, or duplicate questions."""


def build_round_question_prompt(*, round_type, roles, experience_level, difficulty, resume_text, count, previous_questions=(), attempt_number=1):
    resume_text = (resume_text or "")[:10000]
    previous = "\n".join(f"- {q}" for q in previous_questions[:80]) or "None"
    return (
        f"Round: {round_type}\nJob roles: {', '.join(roles)}\n"
        f"Experience level: {experience_level}\nDifficulty: {difficulty}\n"
        f"Attempt number: {attempt_number}\nRequired question count: {count}\n\n"
        f"Resume context:\n{resume_text or 'No readable resume text available.'}\n\n"
        f"Do not repeat these earlier questions:\n{previous}\n\n"
        "Generate questions appropriate to this round. For the Resume round, probe the candidate's actual resume, projects, skills, and decisions. "
        "For Technical, assess role-specific concepts and practical knowledge. For Coding, ask programming/problem-solving tasks with clear requirements. "
        "For HR, assess motivation, communication, teamwork, strengths, weaknesses, and workplace scenarios. For Manager, assess ownership, prioritization, decisions, conflict, delivery, and growth."
    )
