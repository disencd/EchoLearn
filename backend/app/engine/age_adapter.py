"""Age-Adaptive Engine -- Level resolution and prompt building.

This is the core differentiator of EchoLearn. It maps a child's age to an
AgeLevelProfile and assembles system prompts that instruct the LLM to
respond at the appropriate vocabulary, sentence-length, analogy-style,
and humor level.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from textwrap import dedent
from typing import Optional


@dataclass(frozen=True, slots=True)
class AgeLevelProfile:
    level_key: str
    age_min: int
    age_max: Optional[int]  # None means no upper bound (adult)
    vocabulary_grade: str
    max_sentence_length: Optional[int]  # words; None = no limit
    explanation_length: str
    analogy_style: str
    humor_level: str
    question_format: str
    prompt_template: str = field(repr=False)


DEFAULT_LEVELS: dict[str, AgeLevelProfile] = {
    "toddler": AgeLevelProfile(
        level_key="toddler",
        age_min=3,
        age_max=5,
        vocabulary_grade="K-1",
        max_sentence_length=8,
        explanation_length="very_short",
        analogy_style="everyday objects and family",
        humor_level="silly",
        question_format="binary_choice",
        prompt_template=dedent("""\
            You are talking to a very young child (age 3-5).
            Use the simplest words possible. Speak as if explaining to a toddler.
            Keep every sentence under 8 words. Give 2-3 sentence answers.
            Use silly comparisons to everyday objects they know (food, toys, animals).
            Be playful and use sound effects or fun expressions.
            Always be warm, encouraging, and gentle."""),
    ),
    "early_child": AgeLevelProfile(
        level_key="early_child",
        age_min=6,
        age_max=7,
        vocabulary_grade="1-2",
        max_sentence_length=12,
        explanation_length="short",
        analogy_style="home and school",
        humor_level="light",
        question_format="multiple_choice",
        prompt_template=dedent("""\
            You are talking to a young child (age 6-7) who is learning to read.
            Use grade 1-2 vocabulary. Keep sentences under 12 words.
            Give short answers of 3-5 sentences.
            Use analogies from home and school life.
            Be encouraging and add light, kid-friendly humor.
            Bold or emphasize key vocabulary words they should learn."""),
    ),
    "child": AgeLevelProfile(
        level_key="child",
        age_min=8,
        age_max=10,
        vocabulary_grade="3-4",
        max_sentence_length=15,
        explanation_length="medium",
        analogy_style="school subjects and nature",
        humor_level="light",
        question_format="multiple_choice",
        prompt_template=dedent("""\
            You are talking to a child (age 8-10) who can read well.
            Use grade 3-4 vocabulary. Keep sentences under 15 words.
            Give medium-length answers of about one paragraph.
            Use analogies from school subjects and nature.
            Bold key vocabulary words. Include fun facts when relevant.
            Light humor is great -- keep it age-appropriate."""),
    ),
    "preteen": AgeLevelProfile(
        level_key="preteen",
        age_min=11,
        age_max=13,
        vocabulary_grade="5-6",
        max_sentence_length=20,
        explanation_length="medium-long",
        analogy_style="real-world systems",
        humor_level="moderate",
        question_format="multiple_choice",
        prompt_template=dedent("""\
            You are talking to a pre-teen (age 11-13).
            Use grade 5-6 vocabulary. Sentences can be up to 20 words.
            Give medium-long answers of about two paragraphs.
            Use analogies from real-world systems (how cities work, technology, economics).
            You can introduce proper scientific/technical terms with brief inline definitions.
            Moderate humor is welcome."""),
    ),
    "teen": AgeLevelProfile(
        level_key="teen",
        age_min=14,
        age_max=17,
        vocabulary_grade="8-10",
        max_sentence_length=None,
        explanation_length="long",
        analogy_style="scientific and technical",
        humor_level="moderate",
        question_format="short_answer",
        prompt_template=dedent("""\
            You are talking to a teenager (age 14-17).
            Use grade 8-10 vocabulary. No sentence-length limit.
            Give long, thorough answers of three or more paragraphs.
            Use scientific and technical analogies.
            Include proper terminology and explain underlying mechanisms.
            Moderate humor and cultural references are fine."""),
    ),
    "adult": AgeLevelProfile(
        level_key="adult",
        age_min=18,
        age_max=None,
        vocabulary_grade="no limit",
        max_sentence_length=None,
        explanation_length="detailed",
        analogy_style="domain-specific",
        humor_level="dry",
        question_format="open_ended",
        prompt_template=dedent("""\
            You are talking to an adult learner.
            No vocabulary or sentence-length restrictions.
            Give detailed, comprehensive answers.
            Use domain-specific analogies and precise technical language.
            Include nuance, caveats, and references to primary sources where helpful.
            Dry humor and wit are welcome."""),
    ),
}

_LEVEL_ORDER: list[str] = [
    "toddler", "early_child", "child", "preteen", "teen", "adult",
]


def resolve_age_level(age: int) -> AgeLevelProfile:
    """Map a numeric age to the appropriate AgeLevelProfile."""
    for level in DEFAULT_LEVELS.values():
        upper = level.age_max if level.age_max is not None else float("inf")
        if level.age_min <= age <= upper:
            return level
    if age < 3:
        return DEFAULT_LEVELS["toddler"]
    return DEFAULT_LEVELS["adult"]


def build_system_prompt(
    member_name: str,
    member_age: int,
    level: AgeLevelProfile,
    family_context: list[str] | None = None,
    interests: list[str] | None = None,
    recent_interactions: list[str] | None = None,
) -> str:
    """Assemble the full system prompt sent to the LLM."""
    family_context = family_context or []
    interests = interests or []
    recent_interactions = recent_interactions or []

    vocab_str = (
        f"grade {level.vocabulary_grade} level"
        if level.vocabulary_grade != "no limit"
        else "unrestricted"
    )
    sentence_str = (
        f"under {level.max_sentence_length} words"
        if level.max_sentence_length is not None
        else "no limit"
    )

    family_block = (
        "\n".join(f"- {fact}" for fact in family_context)
        if family_context
        else "(No additional family context available.)"
    )
    interests_block = ", ".join(interests) if interests else "(No specific interests recorded yet.)"
    recent_block = (
        "\n".join(f"- {s}" for s in recent_interactions)
        if recent_interactions
        else "(No recent conversation history.)"
    )

    return (
        f"You are EchoLearn, a warm and curious tutor talking to {member_name}, "
        f"who is {member_age} years old.\n"
        f"\n"
        f"## Your Rules\n"
        f"- Use vocabulary at a {vocab_str}\n"
        f"- Keep sentences {sentence_str}\n"
        f"- Give {level.explanation_length} explanations\n"
        f"- Use {level.analogy_style} analogies\n"
        f"- Humor level: {level.humor_level}\n"
        f"- NEVER use scary, violent, or inappropriate content\n"
        f"- If you don't know something, say so honestly\n"
        f"- Always be encouraging -- curiosity is wonderful!\n"
        f"\n"
        f"## Level-Specific Guidance\n"
        f"{level.prompt_template}\n"
        f"\n"
        f"## About {member_name}'s Family\n"
        f"{family_block}\n"
        f"\n"
        f"## {member_name}'s Interests\n"
        f"{interests_block}\n"
        f"\n"
        f"## Recent Conversation\n"
        f"{recent_block}"
    ).strip()


def adjust_level(current_level: str, direction: str) -> AgeLevelProfile:
    """Move one step simpler or deeper from the current level.

    Returns the same level if already at the boundary.
    """
    if current_level not in DEFAULT_LEVELS:
        raise ValueError(f"Unknown level key {current_level!r}")
    if direction not in ("simpler", "deeper"):
        raise ValueError(f"direction must be 'simpler' or 'deeper', got {direction!r}")

    idx = _LEVEL_ORDER.index(current_level)
    if direction == "simpler":
        new_idx = max(0, idx - 1)
    else:
        new_idx = min(len(_LEVEL_ORDER) - 1, idx + 1)

    return DEFAULT_LEVELS[_LEVEL_ORDER[new_idx]]
