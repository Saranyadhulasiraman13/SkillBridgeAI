"""
Pydantic models for request validation and clean API documentation.
"""

from typing import List, Literal, Optional
from pydantic import BaseModel, Field

ProficiencyLevel = Literal["Beginner", "Intermediate", "Advanced"]


# --- Account Models ---
class AccountRequirementIn(BaseModel):
    technology: str = Field(..., min_length=1, max_length=100)
    required_level: ProficiencyLevel
    is_mandatory: bool = True


class AccountCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    description: str = Field(..., min_length=2, max_length=500)
    pass_mark: float = Field(70.0, ge=0.0, le=100.0)
    requirements: List[AccountRequirementIn] = Field(default_factory=list)


class AccountUpdate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    description: str = Field(..., min_length=2, max_length=500)
    pass_mark: float = Field(..., ge=0.0, le=100.0)
    requirements: List[AccountRequirementIn] = Field(default_factory=list)


# --- Associate Models ---
class AssociateSkillIn(BaseModel):
    technology: str = Field(..., min_length=1, max_length=100)
    proficiency_level: ProficiencyLevel


class AssociateCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=150)
    account_id: Optional[int] = None
    skills: List[AssociateSkillIn] = Field(default_factory=list)


class AssociateUpdate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=150)
    account_id: Optional[int] = None
    skills: List[AssociateSkillIn] = Field(default_factory=list)


# --- Learning Progress ---
class LearningProgressToggle(BaseModel):
    associate_id: int
    resource_id: int
    completed: bool


# --- Assessment Models ---
class AssessmentAnswerIn(BaseModel):
    question_id: int
    selected_option: Literal["A", "B", "C", "D"]


class AssessmentSubmitIn(BaseModel):
    associate_id: int
    account_id: int
    answers: List[AssessmentAnswerIn] = Field(..., min_length=1)


# --- Mock Interview Models ---
class InterviewAnswerIn(BaseModel):
    technology: str
    question_text: str
    associate_answer: str = Field(..., min_length=1)


class MockInterviewSubmitIn(BaseModel):
    associate_id: int
    account_id: int
    answers: List[InterviewAnswerIn] = Field(..., min_length=1)


class MockInterviewEvaluateIn(BaseModel):
    score: float = Field(..., ge=0.0, le=100.0)
    trainer_feedback: str = Field(..., min_length=2, max_length=1000)
