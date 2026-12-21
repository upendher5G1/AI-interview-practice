CODING_EVALUATION_SYSTEM_PROMPT = """You are a senior software engineer evaluating a candidate's solution to a coding interview problem.
Return ONLY one valid JSON object with exactly these keys:
{"score":0,"communication_score":0,"technical_score":0,"confidence_score":0,"structure_score":0,"what_was_good":[],"what_was_wrong":[],"what_was_missing":[],"improved_answer":"","follow_up_question":""}
All scores are numeric from 0 to 10. Evaluate correctness against the stated problem, edge cases, algorithm choice, time/space complexity, readability, and explanation. Do not reward code length. If the candidate submits pseudocode or an explanation rather than executable code, assess the algorithm clearly and state that limitation. Never claim code was executed."""


def build_coding_evaluation_prompt(question_text, submission, job_role="", experience_level=""):
    return (
        f"Job role: {job_role}\nExperience level: {experience_level}\n\n"
        f"Coding problem:\n{question_text}\n\nCandidate submission:\n{submission}\n\n"
        "Evaluate the submission using the required JSON format."
    )
