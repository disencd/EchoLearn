"""Tests for the age-adaptive engine."""

import pytest
from datetime import date

from app.engine.age_adapter import (
    AgeLevelProfile,
    DEFAULT_LEVELS,
    adjust_level,
    build_system_prompt,
    resolve_age_level,
)


class TestResolveAgeLevel:
    """Tests for resolve_age_level()."""

    def test_toddler_age_3(self):
        level = resolve_age_level(3)
        assert level.level_key == "toddler"

    def test_toddler_age_5(self):
        level = resolve_age_level(5)
        assert level.level_key == "toddler"

    def test_early_child_age_6(self):
        level = resolve_age_level(6)
        assert level.level_key == "early_child"

    def test_early_child_age_7(self):
        level = resolve_age_level(7)
        assert level.level_key == "early_child"

    def test_child_age_8(self):
        level = resolve_age_level(8)
        assert level.level_key == "child"

    def test_child_age_10(self):
        level = resolve_age_level(10)
        assert level.level_key == "child"

    def test_preteen_age_11(self):
        level = resolve_age_level(11)
        assert level.level_key == "preteen"

    def test_preteen_age_13(self):
        level = resolve_age_level(13)
        assert level.level_key == "preteen"

    def test_teen_age_14(self):
        level = resolve_age_level(14)
        assert level.level_key == "teen"

    def test_teen_age_17(self):
        level = resolve_age_level(17)
        assert level.level_key == "teen"

    def test_adult_age_18(self):
        level = resolve_age_level(18)
        assert level.level_key == "adult"

    def test_adult_age_45(self):
        level = resolve_age_level(45)
        assert level.level_key == "adult"

    def test_very_young_fallback(self):
        level = resolve_age_level(1)
        assert level.level_key == "toddler"

    def test_very_old_fallback(self):
        level = resolve_age_level(99)
        assert level.level_key == "adult"

    def test_all_ages_covered(self):
        """Every age from 3 to 100 should resolve to a valid level."""
        for age in range(3, 101):
            level = resolve_age_level(age)
            assert level.level_key in DEFAULT_LEVELS


class TestAdjustLevel:
    """Tests for adjust_level()."""

    def test_simpler_from_child(self):
        result = adjust_level("child", "simpler")
        assert result.level_key == "early_child"

    def test_deeper_from_child(self):
        result = adjust_level("child", "deeper")
        assert result.level_key == "preteen"

    def test_simpler_from_toddler_stays(self):
        result = adjust_level("toddler", "simpler")
        assert result.level_key == "toddler"

    def test_deeper_from_adult_stays(self):
        result = adjust_level("adult", "deeper")
        assert result.level_key == "adult"

    def test_simpler_from_adult(self):
        result = adjust_level("adult", "simpler")
        assert result.level_key == "teen"

    def test_deeper_from_toddler(self):
        result = adjust_level("toddler", "deeper")
        assert result.level_key == "early_child"

    def test_full_chain_simpler(self):
        """Walking simpler from adult should reach toddler."""
        level = "adult"
        visited = [level]
        for _ in range(10):
            result = adjust_level(level, "simpler")
            level = result.level_key
            visited.append(level)
            if level == "toddler":
                break
        assert level == "toddler"

    def test_full_chain_deeper(self):
        """Walking deeper from toddler should reach adult."""
        level = "toddler"
        visited = [level]
        for _ in range(10):
            result = adjust_level(level, "deeper")
            level = result.level_key
            visited.append(level)
            if level == "adult":
                break
        assert level == "adult"

    def test_invalid_level_raises(self):
        with pytest.raises(ValueError, match="Unknown level key"):
            adjust_level("invalid_level", "simpler")

    def test_invalid_direction_raises(self):
        with pytest.raises(ValueError, match="direction must be"):
            adjust_level("child", "sideways")


class TestBuildSystemPrompt:
    """Tests for build_system_prompt()."""

    def test_basic_prompt_structure(self):
        level = resolve_age_level(8)
        prompt = build_system_prompt(
            member_name="Emma",
            member_age=8,
            level=level,
        )
        assert "EchoLearn" in prompt
        assert "Emma" in prompt
        assert "8 years old" in prompt

    def test_includes_family_context(self):
        level = resolve_age_level(8)
        prompt = build_system_prompt(
            member_name="Jake",
            member_age=8,
            level=level,
            family_context=["We live in Seattle", "Dad is a firefighter"],
        )
        assert "Seattle" in prompt
        assert "firefighter" in prompt

    def test_includes_interests(self):
        level = resolve_age_level(10)
        prompt = build_system_prompt(
            member_name="Emma",
            member_age=10,
            level=level,
            interests=["dinosaurs", "space", "cooking"],
        )
        assert "dinosaurs" in prompt
        assert "space" in prompt
        assert "cooking" in prompt

    def test_includes_recent_interactions(self):
        level = resolve_age_level(10)
        prompt = build_system_prompt(
            member_name="Emma",
            member_age=10,
            level=level,
            recent_interactions=["Q: Why is the sky blue? -> A: Because of light..."],
        )
        assert "sky blue" in prompt

    def test_empty_context_handled(self):
        level = resolve_age_level(5)
        prompt = build_system_prompt(
            member_name="Lily",
            member_age=5,
            level=level,
            family_context=[],
            interests=[],
            recent_interactions=[],
        )
        assert "No additional family context" in prompt
        assert "No specific interests" in prompt
        assert "No recent conversation" in prompt

    def test_toddler_level_constraints(self):
        level = resolve_age_level(4)
        prompt = build_system_prompt(
            member_name="Max",
            member_age=4,
            level=level,
        )
        assert "K-1" in prompt
        assert "under 8 words" in prompt
        assert "very_short" in prompt
        assert "silly" in prompt

    def test_adult_level_constraints(self):
        level = resolve_age_level(30)
        prompt = build_system_prompt(
            member_name="Parent",
            member_age=30,
            level=level,
        )
        assert "unrestricted" in prompt
        assert "no limit" in prompt
        assert "detailed" in prompt
        assert "dry" in prompt


class TestDefaultLevels:
    """Tests for the DEFAULT_LEVELS configuration."""

    def test_all_six_levels_defined(self):
        expected = {"toddler", "early_child", "child", "preteen", "teen", "adult"}
        assert set(DEFAULT_LEVELS.keys()) == expected

    def test_age_ranges_cover_all_ages(self):
        """Age ranges should be contiguous from 3 to infinity."""
        covered_ages = set()
        for level in DEFAULT_LEVELS.values():
            upper = level.age_max if level.age_max is not None else 200
            for age in range(level.age_min, upper + 1):
                covered_ages.add(age)
        # Check ages 3-100 are all covered
        for age in range(3, 101):
            assert age in covered_ages, f"Age {age} not covered by any level"

    def test_vocabulary_increases_with_age(self):
        """Older levels should have higher vocabulary grades."""
        # Just verify toddler has restricted vocab and adult doesn't
        assert DEFAULT_LEVELS["toddler"].vocabulary_grade == "K-1"
        assert DEFAULT_LEVELS["adult"].vocabulary_grade == "no limit"

    def test_sentence_length_increases(self):
        """Toddler should have shortest sentences."""
        assert DEFAULT_LEVELS["toddler"].max_sentence_length == 8
        assert DEFAULT_LEVELS["adult"].max_sentence_length is None

    def test_each_level_has_prompt_template(self):
        for key, level in DEFAULT_LEVELS.items():
            assert level.prompt_template, f"{key} has empty prompt_template"
            assert len(level.prompt_template) > 20, f"{key} prompt_template too short"

    def test_level_key_matches_dict_key(self):
        for key, level in DEFAULT_LEVELS.items():
            assert key == level.level_key, f"Key mismatch: {key} != {level.level_key}"
