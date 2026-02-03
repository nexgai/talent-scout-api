"""
# ==============================================================================
# MODULE: CV Analysis Router
# DESCRIPTION: Bulk Resume processing, AI parsing, and Match Scoring.
# ==============================================================================
"""
import os
import logging
import asyncio
from typing import List, Dict, Any
import shutil
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, status
from pathlib import Path

# Service & Schema Imports
from app.services.gemini_service import call_gemini_with_config, generate_score, extract_text_from_file_upload
from app.utils.file_parser import extract_text
from app.models.schemas import CandidateProfile

# Database Operations
from app.db.postgres_db import (
    get_job_description,
    create_cv_analysis,
    get_candidate_list,
    get_candidate,
)

from app.api.v1.endpoints.interview import schedule_ai_interview
# Initialize Logger
logger = logging.getLogger("TalentScoutAPI.CVAnalysis")

router = APIRouter(tags=["CV Analysis"])  # Prefix handled in main.py

# ==============================================================================
# HELPER: INDIVIDUAL CV WORKER
# ==============================================================================

async def process_single_cv(
    file: UploadFile, job_details: Dict[str, Any], job_id: str
) -> Dict[str, Any]:
    """
    Worker logic to process one CV: Extract -> Parse -> Score -> Save.
    """
    try:
        UPLOAD_DIR = Path(str(os.getenv('RESUME_STORAGE_PATH')))
        file_path = f"{UPLOAD_DIR}/{file.filename}"
        
        # Create the folder if it doesn't exist
        # parents=True creates missing parent folders (like mkdir -p)
        # exist_ok=True prevents an error if the folder is already there
        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        # 1. File Extension Validation
        allowed = {".pdf", ".docx", ".txt", ".docs"}
        ext = (
            file.filename[file.filename.rfind(".") :].lower()
            if "." in file.filename
            else ""
        )
        if ext not in allowed:
            return {"filename": file.filename, "error": "Unsupported file format.", "success": False,}
        # 2. Extract Text
        cv_raw_text = extract_text(file)

        if not cv_raw_text or len(cv_raw_text.strip()) < 50:
            cv_raw_text_from_gemini = await extract_text_from_file_upload(file.file)
            cv_raw_text = f'{cv_raw_text}, {cv_raw_text_from_gemini}'
            if not cv_raw_text_from_gemini or len(cv_raw_text_from_gemini.strip()) < 50:
                return {
                    "filename": file.filename,
                    "error": f"Insufficient text content for analysis., {cv_raw_text_from_gemini}",
                    "success": False,
                }
        
        import re

        EMAIL_REGEX = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
        emails = re.findall(EMAIL_REGEX, cv_raw_text)
        PHONE_REGEX = r'(\+?\d[\d\s\-()]{7,}\d)'
        phones = re.findall(PHONE_REGEX, cv_raw_text)

        # Replace tabs with spaces
        cv_raw_text = cv_raw_text.replace("\t", " ")

        # Collapse multiple spaces/newlines into one
        cv_raw_text = re.sub(r'\s+', ' ', cv_raw_text)
        # 3. AI Parsing (Resume -> Structured Profile)
        parsed_cv = await call_gemini_with_config(
            "Resume", CandidateProfile, f'{file.filename}, {emails, phones}, content: {cv_raw_text}: match_score: 0-100, cv_filepath: {file_path}'
        )

        if parsed_cv:
            cv_data = parsed_cv.model_dump()
        else:
            return {
                "success": False,
                "filename": file.filename,
                "cv_id": '',
                "candidate_name": "Unknown",
                "match_score": 0,
            }
        # 4. AI Scoring (CV vs Job Description)
        scoring_result = await generate_score(cv_data, job_details)
        if scoring_result:
            score_data = (
                scoring_result.model_dump()
                if hasattr(scoring_result, "model_dump")
                else scoring_result
            )
            
            # 5. Database Persistence
            cv_record_id = create_cv_analysis(
                candidate_data=cv_data,
                scoring_data=score_data.get('match_score'),
                job_id=job_id,
                job_title=job_details.get("title", "Unknown Role"),
            )

            if score_data.get("match_score", 0) > 85 or cv_data.match_score > 85:
                interview_detail = await schedule_ai_interview(job_id, cv_record_id)

            return {
                "success": True,
                "filename": file.filename,
                "interview_id": interview_detail.get('interview_id', None),
                "cv_id": cv_record_id,
                "candidate_name": cv_data.get("candidate_name", "Unknown"),
                "match_score": score_data.get("match_score", 0),
            }

    except Exception as e:
        logger.error(f"Failed to process {file.filename}: {str(e)}", exc_info=True)
        return {"filename": file.filename, "error": "AI processing error."}


# ==============================================================================
# ROUTE: BULK ANALYSIS
# ==============================================================================


@router.post("/analysis", status_code=status.HTTP_207_MULTI_STATUS)
async def upload_and_analyze_resumes(
    files: List[UploadFile] = File(...), job_id: str = Form(...)
):
    """
    Handles bulk CV uploads using concurrent processing (2026 Optimization).
    Returns 207 Multi-Status to indicate individual file successes/failures.
    """
    # 1. Pre-validation: Fetch Job once
    job_details = get_job_description(job_id)
    if not job_details:
        logger.warning(f"Analysis attempted on non-existent Job ID: {job_id}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="The specified Job ID does not exist.",
        )
    
    # 2. Concurrent Processing
    # We use asyncio.gather to process files in parallel rather than one-by-one.
    tasks = [process_single_cv(file, job_details, job_id) for file in files]
    all_responses = await asyncio.gather(*tasks)

    # 3. Filter Results & Errors
    results = [r for r in all_responses if r.get("success")]
    errors = [r for r in all_responses if not r.get("success")]

    # 4. Logging Summary
    logger.info(
        f"Bulk Analysis Complete: {len(results)} success, {len(errors)} failed."
    )
    return {
        "job_id": job_id,
        "summary": {
            "total": len(files),
            "processed": len(results),
            "failed": len(errors),
        },
        "results": results,
        "errors": errors,
        "message": f"Analysis complete. {len(results)} resumes parsed successfully.",
    }


@router.get('/candidates', status_code=status.HTTP_200_OK)
async def candidate_list():
    """Fetch all candidates (note: with ai interview done-primary status)"""
    try:
        # Assuming get_candidate_list is a blocking DB call
        data = get_candidate_list()
        return {"data": data, "count": len(data)}
    except Exception as e:
        logger.error(f"Database Fetch Error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, 
            detail="Failed to retrieve candidates."
        )

@router.get('/candidate/{candidate_id}', status_code=status.HTTP_200_OK)
async def candidate_detail(candidate_id):
    """Fetch candidate detail by ID"""
    try:
        return get_candidate(candidate_id)
    except Exception as e:
        logger.error(f"Database Fetch Error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, 
            detail="Failed to retrieve candidates."
        )
