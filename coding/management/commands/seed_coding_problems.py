from django.core.management.base import BaseCommand
from django.utils.text import slugify

from coding.models import CodingProblem, ProblemCategory

PROBLEMS = [
    {
        "title": "Factorial",
        "category": ProblemCategory.BEGINNER,
        "statement": "Read an integer n from stdin and print n! (factorial of n).",
        "example_input": "5",
        "example_output": "120",
        "starter_code": "n = int(input())\n# your code here\n",
        "test_cases": [
            {"input": "5", "expected_output": "120"},
            {"input": "0", "expected_output": "1"},
            {"input": "3", "expected_output": "6"},
        ],
    },
    {
        "title": "Fibonacci",
        "category": ProblemCategory.BEGINNER,
        "statement": "Read an integer n from stdin and print the nth Fibonacci number (0-indexed, fib(0)=0, fib(1)=1).",
        "example_input": "6",
        "example_output": "8",
        "starter_code": "n = int(input())\n# your code here\n",
        "test_cases": [
            {"input": "6", "expected_output": "8"},
            {"input": "0", "expected_output": "0"},
            {"input": "1", "expected_output": "1"},
        ],
    },
    {
        "title": "Prime Number",
        "category": ProblemCategory.BEGINNER,
        "statement": "Read an integer n from stdin and print 'Yes' if it is prime, else 'No'.",
        "example_input": "7",
        "example_output": "Yes",
        "starter_code": "n = int(input())\n# your code here\n",
        "test_cases": [
            {"input": "7", "expected_output": "Yes"},
            {"input": "10", "expected_output": "No"},
            {"input": "2", "expected_output": "Yes"},
        ],
    },
    {
        "title": "Palindrome",
        "category": ProblemCategory.BEGINNER,
        "statement": "Read a string from stdin and print 'Yes' if it's a palindrome, else 'No'.",
        "example_input": "madam",
        "example_output": "Yes",
        "starter_code": "s = input()\n# your code here\n",
        "test_cases": [
            {"input": "madam", "expected_output": "Yes"},
            {"input": "hello", "expected_output": "No"},
        ],
    },
    {
        "title": "Reverse String",
        "category": ProblemCategory.BEGINNER,
        "statement": "Read a string from stdin and print it reversed.",
        "example_input": "python",
        "example_output": "nohtyp",
        "starter_code": "s = input()\n# your code here\n",
        "test_cases": [
            {"input": "python", "expected_output": "nohtyp"},
            {"input": "abc", "expected_output": "cba"},
        ],
    },
    {
        "title": "Armstrong Number",
        "category": ProblemCategory.BEGINNER,
        "statement": "Read an integer n from stdin and print 'Yes' if it's an Armstrong number, else 'No'.",
        "example_input": "153",
        "example_output": "Yes",
        "starter_code": "n = int(input())\n# your code here\n",
        "test_cases": [
            {"input": "153", "expected_output": "Yes"},
            {"input": "123", "expected_output": "No"},
        ],
    },
    {
        "title": "Two Sum",
        "category": ProblemCategory.INTERMEDIATE,
        "statement": (
            "Read n integers (space-separated) on the first line and a target on the "
            "second line. Print the 0-indexed positions of the two numbers that add up "
            "to the target, space-separated, in ascending order."
        ),
        "example_input": "2 7 11 15\n9",
        "example_output": "0 1",
        "starter_code": "nums = list(map(int, input().split()))\ntarget = int(input())\n# your code here\n",
        "test_cases": [
            {"input": "2 7 11 15\n9", "expected_output": "0 1"},
            {"input": "3 2 4\n6", "expected_output": "1 2"},
        ],
    },
    {
        "title": "Duplicate Elements",
        "category": ProblemCategory.INTERMEDIATE,
        "statement": "Read space-separated integers and print the duplicate values (space-separated, in order of first duplicate detection).",
        "example_input": "1 2 3 2 4 1",
        "example_output": "2 1",
        "starter_code": "nums = list(map(int, input().split()))\n# your code here\n",
        "test_cases": [
            {"input": "1 2 3 2 4 1", "expected_output": "2 1"},
        ],
    },
    {
        "title": "Anagram Check",
        "category": ProblemCategory.INTERMEDIATE,
        "statement": "Read two strings on separate lines and print 'Yes' if they are anagrams of each other, else 'No'.",
        "example_input": "listen\nsilent",
        "example_output": "Yes",
        "starter_code": "a = input()\nb = input()\n# your code here\n",
        "test_cases": [
            {"input": "listen\nsilent", "expected_output": "Yes"},
            {"input": "hello\nworld", "expected_output": "No"},
        ],
    },
    {
        "title": "Second Largest Element",
        "category": ProblemCategory.INTERMEDIATE,
        "statement": "Read space-separated integers and print the second-largest distinct value.",
        "example_input": "10 5 20 8 20",
        "example_output": "10",
        "starter_code": "nums = list(map(int, input().split()))\n# your code here\n",
        "test_cases": [
            {"input": "10 5 20 8 20", "expected_output": "10"},
        ],
    },
    {
        "title": "Recursion: Sum of Digits",
        "category": ProblemCategory.ADVANCED,
        "statement": "Read an integer n and print the sum of its digits using recursion.",
        "example_input": "1234",
        "example_output": "10",
        "starter_code": "n = int(input())\n# your code here (must use recursion)\n",
        "test_cases": [
            {"input": "1234", "expected_output": "10"},
            {"input": "9", "expected_output": "9"},
        ],
    },
    {
        "title": "Valid Parentheses (Stack)",
        "category": ProblemCategory.ADVANCED,
        "statement": "Read a string of brackets and print 'Yes' if it's validly balanced using a stack, else 'No'.",
        "example_input": "({[]})",
        "example_output": "Yes",
        "starter_code": "s = input()\n# your code here (use a stack)\n",
        "test_cases": [
            {"input": "({[]})", "expected_output": "Yes"},
            {"input": "(]", "expected_output": "No"},
        ],
    },
]


class Command(BaseCommand):
    help = "Seed the coding problem bank with beginner/intermediate/advanced problems."

    def handle(self, *args, **options):
        created = 0
        for p in PROBLEMS:
            _, was_created = CodingProblem.objects.get_or_create(
                title=p["title"],
                defaults={
                    "slug": slugify(p["title"]),
                    "category": p["category"],
                    "difficulty": "easy" if p["category"] == ProblemCategory.BEGINNER else "medium",
                    "statement": p["statement"],
                    "example_input": p["example_input"],
                    "example_output": p["example_output"],
                    "starter_code": p["starter_code"],
                    "test_cases": p["test_cases"],
                },
            )
            if was_created:
                created += 1

        self.stdout.write(self.style.SUCCESS(f"Seed complete. {created} new coding problems created."))
