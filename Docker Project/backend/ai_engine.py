"""
Rule-Based AI Engine for Skill Gap Analysis, Learning Recommendations,
Mock Interview Question Generation, and Deployment Readiness Evaluation.

Architecture Note:
All AI functions are isolated in this module so that an optional LLM API
(e.g., OpenAI, Gemini, or local Ollama) can be plugged in later without
changing any FastAPI routes or frontend code.
"""

from typing import Dict, List, Optional, Tuple

LEVEL_SCORE: Dict[str, int] = {
    "Beginner": 1,
    "Intermediate": 2,
    "Advanced": 3,
}

# Predefined technical interview questions grouped by technology
INTERVIEW_QUESTION_BANK: Dict[str, List[str]] = {
    "Java": [
        "Explain the four pillars of Object-Oriented Programming in Java with a real-world example.",
        "What is the difference between HashMap and ConcurrentHashMap, and when would you use each?",
        "How does Java handle exceptions (checked vs. unchecked), and why use try-with-resources?",
    ],
    "Spring Boot": [
        "How does Spring Boot auto-configuration work behind the scenes?",
        "Why is constructor injection preferred over field injection in Spring Boot services?",
        "How would you handle global exceptions across all @RestController endpoints?",
    ],
    "REST API": [
        "What makes a REST API idempotent, and how do PUT, PATCH, and POST differ?",
        "How do you design pagination, filtering, and proper HTTP status codes for a REST API?",
    ],
    "SQL": [
        "Explain the difference between INNER JOIN, LEFT JOIN, and when to use HAVING vs WHERE.",
        "How do database indexes improve query performance, and what trade-offs do they introduce?",
    ],
    "Microservices": [
        "How do microservices communicate with each other, and how do you handle partial failures?",
        "Why is the Database-per-Service pattern important in microservices?",
    ],
    "Python": [
        "How do type hints and Pydantic models improve API reliability in FastAPI?",
        "Explain the difference between a list, tuple, and dictionary in Python with time complexities.",
    ],
}


def analyze_skill_gaps(
    requirements: List[dict],
    associate_skills: List[dict],
) -> dict:
    """
    Compare account technology requirements against an associate's current skills.
    Returns per-technology status ('Matched', 'Weak', 'Missing') and overall match percentage.
    """
    # Normalize technology names to lowercase for reliable matching
    skill_map: Dict[str, dict] = {
        s["technology"].strip().lower(): s for s in associate_skills
    }

    comparisons = []
    matched_count = 0
    weak_topics = []
    missing_mandatory = []

    for req in requirements:
        tech = req["technology"]
        req_level = req["required_level"]
        is_mandatory = bool(req["is_mandatory"])
        req_val = LEVEL_SCORE.get(req_level, 1)

        assoc_skill = skill_map.get(tech.strip().lower())
        if assoc_skill is None:
            assoc_level = "None"
            assoc_val = 0
            status = "Missing"
            gap_percentage = 0
            weak_topics.append(tech)
            if is_mandatory:
                missing_mandatory.append(f"{tech} (Missing)")
        else:
            assoc_level = assoc_skill["proficiency_level"]
            assoc_val = LEVEL_SCORE.get(assoc_level, 1)
            if assoc_val >= req_val:
                status = "Matched"
                matched_count += 1
                gap_percentage = 100
            else:
                status = "Weak"
                gap_percentage = round((assoc_val / req_val) * 100)
                weak_topics.append(tech)
                if is_mandatory:
                    missing_mandatory.append(f"{tech} ({assoc_level} < {req_level})")

        comparisons.append(
            {
                "technology": tech,
                "required_level": req_level,
                "required_score": req_val,
                "associate_level": assoc_level,
                "associate_score": assoc_val,
                "is_mandatory": is_mandatory,
                "status": status,
                "match_percentage": gap_percentage,
            }
        )

    total_reqs = len(requirements)
    overall_skill_match = round((matched_count / total_reqs) * 100, 1) if total_reqs > 0 else 100.0
    all_mandatory_satisfied = len(missing_mandatory) == 0

    return {
        "comparisons": comparisons,
        "total_required": total_reqs,
        "matched_count": matched_count,
        "weak_topics": weak_topics,
        "missing_mandatory": missing_mandatory,
        "all_mandatory_satisfied": all_mandatory_satisfied,
        "overall_skill_match": overall_skill_match,
    }


def generate_interview_questions(requirements: List[dict]) -> List[dict]:
    """
    Select predefined mock interview questions tailored to the account's required technologies.
    Falls back to a generic technical question if a custom technology is not in the bank.
    """
    questions = []
    seen_techs = set()

    for req in requirements:
        tech = req["technology"]
        tech_key = tech.strip().lower()
        if tech_key in seen_techs:
            continue
        seen_techs.add(tech_key)

        matched_bank_key: Optional[str] = None
        for bank_tech in INTERVIEW_QUESTION_BANK:
            if bank_tech.lower() == tech_key:
                matched_bank_key = bank_tech
                break

        if matched_bank_key:
            # Pick the first question for each required technology so the interview stays concise
            q_text = INTERVIEW_QUESTION_BANK[matched_bank_key][0]
        else:
            q_text = (
                f"Describe a real-world project or scenario where you applied {tech}, "
                f"and explain one key best practice you followed."
            )

        questions.append(
            {
                "technology": tech,
                "required_level": req["required_level"],
                "question_text": q_text,
            }
        )

    return questions


def evaluate_readiness(
    account_name: str,
    pass_mark: float,
    assessment_score: float,
    interview_score: float,
    has_assessment: bool,
    has_evaluated_interview: bool,
    skill_gap_result: dict,
) -> Tuple[float, str, str]:
    """
    Apply the project's readiness scoring rule:
      Overall Score = (Assessment Score * 0.6) + (Mock Interview Score * 0.4)
      READY if Overall Score >= pass_mark AND all mandatory skill requirements are satisfied
      (and both assessment & evaluated mock interview exist).
    Returns (overall_score, status, explanation).
    """
    overall_score = round((assessment_score * 0.6) + (interview_score * 0.4), 1)
    all_mandatory_ok = skill_gap_result["all_mandatory_satisfied"]
    missing_mandatory = skill_gap_result["missing_mandatory"]

    reasons = []

    if not has_assessment:
        reasons.append("technical assessment has not been attempted yet")
    if not has_evaluated_interview:
        reasons.append("mock interview has not been evaluated by a trainer yet")
    if overall_score < pass_mark:
        reasons.append(
            f"overall score ({overall_score}%) is below the {account_name} pass mark ({pass_mark}%)"
        )
    if not all_mandatory_ok:
        reasons.append(
            f"mandatory skill requirements are not satisfied for: {', '.join(missing_mandatory)}"
        )

    if len(reasons) == 0:
        status = "READY"
        explanation = (
            f"Overall score {overall_score}% meets or exceeds the {account_name} pass mark ({pass_mark}%), "
            f"all mandatory skill requirements are satisfied, and both assessment and mock interview are completed."
        )
    else:
        status = "NEEDS IMPROVEMENT"
        explanation = "Associate marked NEEDS IMPROVEMENT because: " + "; ".join(reasons) + "."

    return overall_score, status, explanation
