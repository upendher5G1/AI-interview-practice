from django.core.management.base import BaseCommand
from django.utils.text import slugify

from questions.models import Category, Difficulty, InterviewType, JobRole, Question, Topic

SEED_DATA = {
    "Python": {
        "topics": ["Basics", "OOP", "Advanced"],
        "questions": [
            ("What is Python?", "easy", "General"),
            ("Difference between list and tuple.", "easy", "Basics"),
            ("What are decorators?", "medium", "Advanced"),
            ("What is inheritance?", "medium", "OOP"),
            ("What are generators?", "medium", "Advanced"),
        ],
    },
    "Django": {
        "topics": ["Architecture", "ORM", "Middleware"],
        "questions": [
            ("What is Django?", "easy", "Architecture"),
            ("Explain Django MVT architecture.", "medium", "Architecture"),
            ("What is middleware?", "medium", "Middleware"),
            ("What are Django models?", "easy", "ORM"),
            (
                "Difference between select_related() and prefetch_related().",
                "hard",
                "ORM",
            ),
        ],
    },
    "SQL": {
        "topics": ["Joins", "Clauses", "Normalization"],
        "questions": [
            ("What is a JOIN?", "easy", "Joins"),
            ("Difference between WHERE and HAVING.", "medium", "Clauses"),
            ("What is normalization?", "medium", "Normalization"),
            ("Find the second-highest salary.", "hard", "Clauses"),
            ("Difference between DELETE, DROP and TRUNCATE.", "medium", "Clauses"),
        ],
    },
    "HR": {
        "topics": ["General"],
        "questions": [
            ("Tell me about yourself.", "easy", "General"),
            ("Why should we hire you?", "easy", "General"),
            ("What are your strengths?", "easy", "General"),
            ("What are your weaknesses?", "easy", "General"),
            ("Why do you want this job?", "easy", "General"),
            ("Where do you see yourself in 5 years?", "easy", "General"),
            ("Why should we select you?", "easy", "General"),
            ("Are you willing to relocate?", "easy", "General"),
            ("Tell me about your project.", "medium", "General"),
            ("Explain a challenge you faced.", "medium", "General"),
            ("Why did you choose Python?", "easy", "General"),
        ],
    },
}

CATEGORY_INTERVIEW_TYPE = {
    "Python": InterviewType.TECHNICAL,
    "Django": InterviewType.TECHNICAL,
    "SQL": InterviewType.SQL,
    "HR": InterviewType.HR,
}


class Command(BaseCommand):
    help = "Seed the question bank with starter Category/Topic/Question data."

    def handle(self, *args, **options):
        created_questions = 0

        for category_name, payload in SEED_DATA.items():
            category, _ = Category.objects.get_or_create(
                name=category_name,
                defaults={"slug": slugify(category_name)},
            )

            topics = {}
            for topic_name in payload["topics"]:
                topic, _ = Topic.objects.get_or_create(
                    category=category,
                    slug=slugify(topic_name),
                    defaults={"name": topic_name},
                )
                topics[topic_name] = topic

            interview_type = CATEGORY_INTERVIEW_TYPE.get(category_name, InterviewType.TECHNICAL)

            for text, difficulty, topic_name in payload["questions"]:
                _, was_created = Question.objects.get_or_create(
                    category=category,
                    text=text,
                    defaults={
                        "topic": topics.get(topic_name),
                        "difficulty": difficulty,
                        "interview_type": interview_type,
                        "job_role": JobRole.PYTHON_DEVELOPER
                        if category_name in ("Python", "Django")
                        else "",
                    },
                )
                if was_created:
                    created_questions += 1

        self.stdout.write(
            self.style.SUCCESS(f"Seed complete. {created_questions} new questions created.")
        )
