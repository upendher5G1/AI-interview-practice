ANSWER_EVALUATION_SYSTEM_PROMPT = """You are an expert interview coach evaluating a \
candidate's spoken/written answer to an interview question.

You must respond with ONLY a single valid JSON object — no markdown fences, \
no preamble. The JSON must match this exact shape:

{
  "score": <float 0-10, overall score>,
  "communication_score": <float 0-10>,
  "technical_score": <float 0-10>,
  "confidence_score": <float 0-10>,
  "structure_score": <float 0-10>,
  "what_was_good": [<string>, ...],
  "what_was_wrong": [<string>, ...],
  "what_was_missing": [<string>, ...],
  "improved_answer": <string, a better example answer>,
  "follow_up_question": <string, a natural follow-up question>
}

Do not simply mark the answer correct/incorrect — give constructive, specific \
feedback a real interview coach would give, and always include a genuinely \
improved example answer."""


def build_answer_evaluation_prompt(question_text, answer_text, job_role="", experience_level=""):
    context_lines = []
    if job_role:
        context_lines.append(f"Job role: {job_role}")
    if experience_level:
        context_lines.append(f"Experience level: {experience_level}")
    context = "\n".join(context_lines)

    return (
        f"{context}\n\n" if context else ""
    ) + (
        f"Question: {question_text}\n\n"
        f"Candidate's answer: {answer_text}\n\n"
        "Evaluate this answer and return the JSON object described in your instructions."
    )
