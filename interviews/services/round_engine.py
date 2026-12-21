"""Question generation, answer evaluation, and scoring for five-round programs."""
import logging
from django.db import transaction

from ai.prompts.round_prompts import ROUND_QUESTION_SYSTEM_PROMPT, build_round_question_prompt
from ai.services.ai_service import AIServiceError, AIServiceUnavailable, call_ai_json
from ai.services.answer_evaluator import evaluate_answer
from ai.services.coding_evaluator import evaluate_coding_submission
from interviews.models import InterviewProgram, InterviewRoundAttempt, RoundAnswer, RoundQuestion
from interviews.services.progression import ROUND_QUESTION_RANGES, complete_round
from questions.models import JobRole

logger = logging.getLogger("ai")

ROUND_COMPETENCIES = {
    "resume": ["Resume ownership", "Project explanation", "Skills validation", "Problem solving", "Career direction"],
    "technical": ["Core concepts", "Applied knowledge", "Debugging", "Architecture", "Best practices"],
    "coding": ["Problem solving", "Algorithm design", "Edge cases", "Complexity", "Code quality"],
    "hr": ["Communication", "Motivation", "Teamwork", "Adaptability", "Self-awareness"],
    "manager": ["Ownership", "Prioritization", "Decision making", "Conflict resolution", "Delivery"],
}


def question_count_for_round(round_type):
    # Start at the minimum of each approved range. The range remains explicit
    # and can be made configurable per program in a later iteration.
    return ROUND_QUESTION_RANGES[round_type][0]


def _fallback_questions(attempt, count):
    program = attempt.program
    roles = [JobRole(role).label for role in program.selected_roles if role in JobRole.values]
    role = ", ".join(roles) or ("the selected role")
    resume = (program.resume.extracted_text or "")
    skills = []
    for token in ("Python", "Django", "React", "JavaScript", "SQL", "PostgreSQL", "MongoDB", "Docker", "AWS", "Java", "Excel", "Sales", "Communication"):
        if token.lower() in resume.lower():
            skills.append(token)
    skill_text = ", ".join(skills[:6]) or "the skills listed on your resume"
    bank = {
        "resume": [
            f"Walk me through your background and explain how it prepares you for {role}.",
            f"Choose one project from your resume. What problem did it solve and what was your contribution?",
            f"You listed {skill_text}. Describe where and how you used these skills.",
            "What was the most difficult challenge in a project or role, and how did you resolve it?",
            "Which achievement on your resume best demonstrates your readiness for this role, and why?",
            "Explain one technical or business decision you made and the alternatives you considered.",
            "What would you improve if you revisited your most important project today?",
            "Which skill on your resume are you strongest in, and how would you demonstrate it?",
            "Tell me about a time you had to learn something quickly to complete a task.",
            "How does your recent experience connect to the responsibilities of this role?",
        ],
        "technical": [
            f"Explain the most important concepts and day-to-day responsibilities of a {role}.",
            "Describe how you would investigate a bug that appears only in production.",
            "How do you decide whether to use a relational database or a document database?",
            "Explain the trade-offs between a simple solution and a more scalable design.",
            "How would you design and validate an API endpoint for a real application?",
            "What testing strategy would you use before releasing a change?",
            "Explain authentication versus authorization with a practical example.",
            "How do you approach performance issues in an application?",
            "Describe a time you received feedback on your technical work and what you changed.",
            "How would you make an application more reliable and easier to maintain?",
            "Explain how you would review a teammate's code constructively.",
            "What security risks would you consider when handling user input and uploaded files?",
        ],
        "coding": [
            "Given a list of integers, return the first pair that adds up to a target. Explain your approach and complexity.",
            "Write a function that checks whether a string is a palindrome, ignoring spaces and letter case.",
            "Given a list of values, count the frequency of each distinct value.",
            "Write a function to remove duplicates from a list while preserving the original order.",
            "Given a string, find the first character that appears only once.",
            "Explain and handle edge cases for an empty input and invalid input in your solution.",
            "Design a function that merges two sorted lists into one sorted list.",
            "Given a list of numbers, find the second-largest distinct value.",
        ],
        "hr": [
            "Tell me about yourself and what motivates you professionally.",
            "Why are you interested in this role and our type of organization?",
            "What are your strongest qualities, and how have you demonstrated them?",
            "What is one area you are actively working to improve?",
            "Describe a disagreement with a teammate and how you handled it.",
            "Tell me about a time you received difficult feedback.",
            "How do you stay organized when you have multiple deadlines?",
            "Describe a situation where you had to adapt to a sudden change.",
            "What kind of team environment helps you do your best work?",
            "Where would you like your career to develop over the next few years?",
            "How do you respond when you do not know the answer to a question?",
        ],
        "manager": [
            "You have two urgent tasks and limited time. How would you prioritize them?",
            "Describe how you would take ownership of a task with unclear requirements.",
            "A delivery is at risk because a dependency is delayed. What would you do?",
            "How would you communicate a mistake that may affect a project deadline?",
            "A teammate disagrees with your proposed approach. How would you resolve it?",
            "How do you balance quality, speed, and scope when deadlines are tight?",
            "Tell me about a decision you made with incomplete information.",
            "How would you measure whether your work delivered the intended outcome?",
            "What support or feedback would help you perform at your best?",
            "If selected, what would your first 30 days of learning and contribution look like?",
        ],
    }
    items = bank[attempt.round_type]
    previous = set(RoundQuestion.objects.filter(
        attempt__program=program, attempt__round_number=attempt.round_number
    ).exclude(attempt=attempt).values_list("text", flat=True))
    # Rotate by attempt and remove all previously asked questions for this round.
    offset = ((attempt.attempt_number - 1) * count) % len(items)
    rotated = items[offset:] + items[:offset]
    fresh = [item for item in rotated if item not in previous]
    # If all built-in prompts have been used, create a new scenario-framed
    # variant rather than silently reusing an earlier exact question.
    variant = 1
    while len(fresh) < count:
        for item in items:
            candidate = f"For a different example (variation {attempt.attempt_number}-{variant}), {item[0].lower() + item[1:]}"
            variant += 1
            if candidate not in previous and all(candidate != x for x in fresh):
                fresh.append(candidate)
            if len(fresh) >= count:
                break
    return [{"text": fresh[i], "competency": ROUND_COMPETENCIES[attempt.round_type][i % 5]} for i in range(count)]


def _generate_with_ai(attempt, count):
    program = attempt.program
    role_labels = [JobRole(role).label for role in program.selected_roles if role in JobRole.values]
    earlier = list(RoundQuestion.objects.filter(
        attempt__program=program,
        attempt__round_number=attempt.round_number,
    ).exclude(attempt=attempt).values_list("text", flat=True))
    earlier_normalized = {text.strip().casefold() for text in earlier}
    prompt = build_round_question_prompt(
        round_type=attempt.get_round_type_display(), roles=role_labels,
        experience_level=program.get_experience_level_display(),
        difficulty=program.get_difficulty_display(), resume_text=program.resume.extracted_text,
        count=count, previous_questions=earlier, attempt_number=attempt.attempt_number,
    )
    data = call_ai_json(ROUND_QUESTION_SYSTEM_PROMPT, prompt, max_tokens=3500)
    raw_questions = data.get("questions") if isinstance(data, dict) else None
    if not isinstance(raw_questions, list):
        raise AIServiceError("AI response did not contain a questions list.")
    cleaned, seen = [], set()
    for item in raw_questions:
        if isinstance(item, str):
            text, competency = item.strip(), "General"
        elif isinstance(item, dict):
            text = str(item.get("text", "")).strip()
            competency = str(item.get("competency", "General"))[:100]
        else:
            continue
        key = text.casefold()
        if text and key not in seen and key not in earlier_normalized:
            cleaned.append({"text": text, "competency": competency})
            seen.add(key)
        if len(cleaned) == count:
            break
    if len(cleaned) < count:
        raise AIServiceError("AI returned fewer unique questions than requested.")
    return cleaned


@transaction.atomic
def generate_round_questions(*, user, attempt_id):
    attempt = InterviewRoundAttempt.objects.select_for_update().select_related("program__resume").get(
        pk=attempt_id, program__user=user
    )
    if attempt.status != InterviewRoundAttempt.Status.IN_PROGRESS:
        raise ValueError("Start the round before generating questions.")
    existing = list(attempt.questions.all())
    if existing:
        return existing, False
    count = question_count_for_round(attempt.round_type)
    try:
        items = _generate_with_ai(attempt, count)
        used_ai = True
    except (AIServiceUnavailable, AIServiceError):
        logger.info("Using local question bank for %s round attempt %s", attempt.round_type, attempt.pk)
        items = _fallback_questions(attempt, count)
        used_ai = False
    RoundQuestion.objects.bulk_create([
        RoundQuestion(attempt=attempt, order=index, text=item["text"], competency=item["competency"])
        for index, item in enumerate(items, start=1)
    ])
    attempt.question_count = len(items)
    attempt.save(update_fields=["question_count"])
    return list(attempt.questions.all()), used_ai


@transaction.atomic
def submit_round_answer(*, user, question_id, answer_text):
    question = RoundQuestion.objects.select_for_update().select_related(
        "attempt__program"
    ).get(pk=question_id, attempt__program__user=user)
    attempt = question.attempt
    if attempt.status != InterviewRoundAttempt.Status.IN_PROGRESS:
        raise ValueError("Answers can only be submitted while the round is in progress.")
    if hasattr(question, "answer"):
        raise ValueError("An answer has already been submitted for this question.")
    text = (answer_text or "").strip()
    if not text:
        raise ValueError("Answer cannot be empty.")
    role = ", ".join(attempt.program.selected_roles)
    evaluator = evaluate_coding_submission if attempt.round_type == InterviewRoundAttempt.RoundType.CODING else evaluate_answer
    result = evaluator(
        question.text, text, job_role=role,
        experience_level=attempt.program.experience_level,
    )
    answer = RoundAnswer.objects.create(
        question=question, answer_text=text, score=max(0, min(10, result.score)),
        communication_score=max(0, min(10, result.communication_score)),
        technical_score=max(0, min(10, result.technical_score)),
        confidence_score=max(0, min(10, result.confidence_score)),
        structure_score=max(0, min(10, result.structure_score)),
        what_was_good=result.what_was_good, what_was_wrong=result.what_was_wrong,
        what_was_missing=result.what_was_missing, improved_answer=result.improved_answer,
        follow_up_question=result.follow_up_question, used_ai=result.used_ai,
        raw_ai_response=result.raw,
    )
    return answer


@transaction.atomic
def finalize_round(*, user, attempt_id):
    attempt = InterviewRoundAttempt.objects.select_for_update().select_related("program").get(
        pk=attempt_id, program__user=user
    )
    if attempt.status != InterviewRoundAttempt.Status.IN_PROGRESS:
        raise ValueError("Only an in-progress round can be submitted.")
    questions = attempt.questions.all()
    total = questions.count()
    answered = RoundAnswer.objects.filter(question__attempt=attempt).count()
    if total == 0:
        raise ValueError("This round has no questions. Start it again or contact support.")
    if answered != total:
        raise ValueError(f"Answer all {total} questions before completing this round. {answered} answered.")
    average = sum(a.score for a in RoundAnswer.objects.filter(question__attempt=attempt)) / total
    score = round(average * 10, 2)
    completed = complete_round(user=user, attempt_id=attempt.pk, score=score)
    return completed
