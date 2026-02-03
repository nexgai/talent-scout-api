"""
# ==============================================================================
# MODULE: Interview Management Router
# DESCRIPTION: Orchestrates AI interview generation, scheduling, and scoring.
# ==============================================================================
"""

import logging
from datetime import datetime, timedelta
from typing import Optional, List, Any
import base64

from fastapi import APIRouter, HTTPException, Response, status

# Centralized Schema Imports
from app.models.schemas import (
    InterviewAnswersSubmission,
    InterviewSchedule,
    InterviewScore,
    FeedbackModel
    # Standardizing Response Schemas is a 2026 best practice
)

# Email services
from app.services.email_service import send_email
# DB Layer Imports
from app.db.postgres_db import (
    ai_interview,
    update_interview_marks,
    get_interviews_list,
    update_interview_status,
    schedule_interview,
    get_interview,
    add_interview_feedback,
    add_interview_score,
    update_interview,
    get_exam_question,
    evaluate_candidate_exam,
    get_candidate_detail_email
)

# Initialize Logger
logger = logging.getLogger("TalentScoutAPI.Interviews")

router = APIRouter(tags=["Interviews"])


# ==================== SCHEDULE AI INTERVIEW ====================

@router.get("/{role_id}/schedule/{candidate_id}", status_code=status.HTTP_201_CREATED)
async def schedule_ai_interview(role_id: str, candidate_id: str):
    """
    Registers an AI interview instance in the database.
    """
    try:

        interview_details = ai_interview(candidate_id=candidate_id, job_id=role_id)
        candidate_details = get_candidate_detail_email(candidate_id)
        if candidate_details:
            email_sent = send_email(interview_details, candidate_details)
        
        return {
            "message": "AI Interview scheduled successfully",
            "interview_id": interview_details['interview_id'],
            "role_id": role_id,
            "candidate_id": candidate_id,
            "link_sent": email_sent
        }
    except Exception as e:
        logger.error(f"Scheduling failed: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Database scheduling error.")

# ==================== CONDUCT AI INTERVIEW ====================

@router.get("/question/{job_id}", status_code=status.HTTP_200_OK)
async def create_ai_interview_questions(job_id: str):
    """
    Generates AI interview questions based on the Job Description.
    """
    try:
        interview_questions = get_exam_question(job_id)

        return {
            "message": "AI Interview questions generated",
            "interview_questions": interview_questions
        }
    except Exception as e:
        logger.error(f"Error generating questions for job {job_id}: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to generate AI questions.")


# ==================== SCORING AI INTERVIEW ====================

@router.post("/exam", status_code=status.HTTP_200_OK)
async def evaluate_result(data: InterviewAnswersSubmission):
    """
    Evaluates and Update AI exam result
    """
    try:

        result = evaluate_candidate_exam(data.interview_id, data.answers, data.job_id)
        result_msg = update_interview_marks(data.interview_id, result)
        
        logger.info(f"Exam evaluated for interview {data.interview_id}. Score: {result}")
        
        return {
            "message": "Candidate result processed successfully",
            "obtained_marks": result,
            "db_status": result_msg
        }
    except Exception as e:
        logger.error(f"Evaluation failed for candidate {data.interview_id}: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Evaluation service unavailable.")

# ==================== FETCH ALL INTERVIEW EVENTS ====================

@router.get("/events", status_code=status.HTTP_200_OK)
async def get_all_events():
    """
    Return all interview event as a List
    """
    try:
        return {
            "message": "Event list generated",
            "calendar_events": get_interviews_list()
        }
    except Exception as e:
        logger.error(f"Error generating interview list: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to generate Interview List.")


@router.patch("/{interview_id}/status/{status}")
async def update_status(interview_id: str, status: str):
    """Update the current interview status"""
    try:
        success =  update_interview_status(interview_id, status)
        print("cursor.rowcount > 0", success)

        if success:
            print("cursor.rowcount > 0", success)
            return {"status_code": 200, "detail": 'Staus updated successfully'}
        else:
            raise HTTPException(status_code=404, detail="Interview not found")
    except Exception as e:
        logger.error(f"Interview status update error for ID {interview_id}: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to update interview status.")
    
@router.post("/schedule", status_code=status.HTTP_200_OK)
async def schedule_interview_round(data: InterviewSchedule):
    """Schedule given round of interview."""
    try:
        parent_interview_detail = get_interview(data.parent_interview_id)
        
        interview_id = schedule_interview(data, parent_interview_detail)
        return {"status": 200, "message": f"Interview scheduled for {interview_id}"}
    except Exception as e:
        logger.error(f"Fetch error: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Interview round create failed.")

@router.post("/update", status_code=status.HTTP_200_OK)
async def update_interview_round(data: InterviewSchedule):
    """Updates given round of interview."""
    try:
        interview_id = update_interview(data)

        return {"status": 200, "message": f"Interview updated for {interview_id}"}
    except Exception as e:
        logger.error(f"Fetch error: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Interview round create failed.")

@router.post("/feedback", status_code=status.HTTP_204_NO_CONTENT)
async def save_interview_feedback(feedback: FeedbackModel):
    """Saves candidate interview feedback"""
    try:
        success = add_interview_feedback(feedback)
        if success:
            return Response(status_code=status.HTTP_204_NO_CONTENT)
        else:
            raise HTTPException(status_code=404, detail="Interview not found")
    except Exception as e:
        logger.error(f"Fetch error: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Interview round create failed.")
    
@router.post("/score", status_code=status.HTTP_204_NO_CONTENT)
async def save_interview_feedback(data: InterviewScore):
    """Saves candidate interview score"""
    try:
        success = add_interview_score(data)
        if success:
            return Response(status_code=status.HTTP_204_NO_CONTENT)
        else:
            raise HTTPException(status_code=404, detail="Interview not found")
    except Exception as e:
        logger.error(f"Fetch error: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Interview score update failed")
    