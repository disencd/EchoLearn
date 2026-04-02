"""Tests for Pydantic schemas."""

import pytest
from datetime import date
from uuid import uuid4

from app.schemas.family import FamilyMemberResponse, FamilyCreate
from app.schemas.auth import RegisterRequest
from app.schemas.ask import AskRequest, AskResponse
from app.schemas.quiz import QuizStartRequest


class TestFamilySchemas:
    def test_family_create(self):
        f = FamilyCreate(name="The Smith Family")
        assert f.name == "The Smith Family"

    def test_family_member_response_age_computation(self):
        today = date.today()
        dob = date(today.year - 10, today.month, today.day)
        member = FamilyMemberResponse(
            id=uuid4(),
            family_id=uuid4(),
            name="Emma",
            role="child",
            date_of_birth=dob,
            created_at="2024-01-01T00:00:00Z",
        )
        assert member.age == 10

    def test_family_member_response_age_before_birthday(self):
        today = date.today()
        # Set birthday to be next month (hasn't happened yet this year)
        if today.month < 12:
            dob = date(today.year - 10, today.month + 1, 1)
        else:
            dob = date(today.year - 9, 1, 1)
        member = FamilyMemberResponse(
            id=uuid4(),
            family_id=uuid4(),
            name="Jake",
            role="child",
            date_of_birth=dob,
            created_at="2024-01-01T00:00:00Z",
        )
        # Should be 9 because birthday hasn't passed yet
        assert member.age == 9


class TestAuthSchemas:
    def test_register_request_valid(self):
        r = RegisterRequest(
            family_name="Smiths",
            parent_name="John",
            email="john@example.com",
            password="securepass123",
            date_of_birth=date(1985, 3, 15),
        )
        assert r.email == "john@example.com"

    def test_register_request_short_password_rejected(self):
        with pytest.raises(Exception):
            RegisterRequest(
                family_name="Smiths",
                parent_name="John",
                email="john@example.com",
                password="short",
                date_of_birth=date(1985, 3, 15),
            )


class TestAskSchemas:
    def test_ask_request(self):
        member_id = uuid4()
        r = AskRequest(question="Why is the sky blue?", member_id=member_id)
        assert r.question == "Why is the sky blue?"
        assert r.member_id == member_id

    def test_ask_response(self):
        r = AskResponse(
            answer="Because of light scattering!",
            age_level="child",
            topic_tags=["physics", "light"],
            follow_up_suggestions=["Want a quiz?"],
            interaction_id=uuid4(),
        )
        assert r.age_level == "child"
        assert len(r.topic_tags) == 2


class TestQuizSchemas:
    def test_quiz_start_defaults(self):
        r = QuizStartRequest(member_id=uuid4())
        assert r.num_questions == 5
        assert r.topic is None
