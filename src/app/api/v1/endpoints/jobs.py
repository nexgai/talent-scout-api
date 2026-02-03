"""
# ==============================================================================
# MODULE: Jobs & JD Processing Router
# DESCRIPTION: Handles Job Description creation via manual forms or AI file parsing.
# ==============================================================================
"""
import os
import shutil
from pathlib import Path

import logging
from typing import Optional, List, Dict, Any

from fastapi import APIRouter, UploadFile, File, Form, HTTPException, status, Depends
from pydantic import ValidationError

# Service & Utils Imports
from app.services.gemini_service import call_gemini_with_config
from app.utils.file_parser import extract_text
from app.models.schemas import JobDescription

# Database Operations
from app.db.postgres_db import (
    create_job_description,
    get_job_titles,
)

# Configuration
logger = logging.getLogger("TalentScoutAPI.Jobs")
router = APIRouter(tags=["Jobs"]) # Prefix handled in main.py

# ==============================================================================
# ENDPOINTS
# ==============================================================================

@router.post("/description", status_code=status.HTTP_201_CREATED)
async def job_description(
    organization_name: Optional[str] = Form(None),
    title: Optional[str] = Form(None),
    department: Optional[str] = Form(None),
    responsibilities: Optional[str] = Form(None),
    required_skills: Optional[str] = Form(alias="requiredSkills", default=None),
    preferred_skills: Optional[str] = Form(alias="preferredSkills", default=None),
    min_qualifications: Optional[str] = Form(alias="minimumQualifications", default=None),
    experience_years: Optional[str] = Form(alias="experienceYears", default=None),
    employment_type: Optional[str] = Form(alias="employmentType", default=None),
    location: Optional[str] = Form(None),
    salary_range: Optional[str] = Form(alias="salaryRange", default=None),
    salary_min: Optional[float] = Form(alias="salaryMin", default=None),
    salary_max: Optional[float] = Form(alias="salaryMax", default=None),
    education_level: Optional[str] = Form(alias="educationLevel", default=None),
    job_description_text: Optional[str] = Form(alias="jobDescription", default=None),
    file: Optional[UploadFile] = File(None),
    username: Optional[str] = Form(None),
    session_id: Optional[str] = Form(None)
):
    """
    Step 1: Upload a JD (Manual or File).
    If a file is provided, AI parses it into a structured format.
    """
    try:
        UPLOAD_DIR = Path(str(os.getenv('JOB_DESCRIPTION_STORAGE_PATH')))
        file_path = f"{UPLOAD_DIR}/{file.filename}"
        
        # Create the folder if it doesn't exist
        # parents=True creates missing parent folders (like mkdir -p)
        # exist_ok=True prevents an error if the folder is already there
        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        jd_final_dict: Dict[str, Any] = {}
        filename = ''
        # 1. Handle File Upload Path
        if file:
            logger.info(f"Processing JD upload: {file.filename}")
            filename = file.filename
            
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
                
            # Validate file extension (2026 Security Best Practice)
            allowed_extensions = {".pdf", ".docx", ".txt", ".docs"}
            file_ext = file.filename[file.filename.rfind("."):].lower() if "." in file.filename else ""
            if file_ext not in allowed_extensions:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Unsupported file type. Allowed: {allowed_extensions}"
                )

            jd_text = extract_text(file)
            print(jd_text)
            if not jd_text.strip():
                raise HTTPException(status_code=400, detail="Uploaded file is empty or unreadable.")

            # Use GenAI to turn raw text into structured JobDescription Pydantic model
            ai_structured_jd = await call_gemini_with_config("Job Description", JobDescription, f'{filename}, content: {jd_text}')
            jd_final_dict = ai_structured_jd.model_dump()
            
            # Carry over metadata not typically found inside the JD text
            jd_final_dict.update({"username": username, "session_id": session_id})

        # 2. Handle Manual Form Path
        else:
            if not title or not organization_name:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Title and Organization Name are required for manual entry."
                )
           
                
            jd_row_dict = {
                "organization_name": organization_name,
                "title": title,
                "department": department,
                "responsibilities": responsibilities,
                "required_skills": required_skills,
                "preferred_skills": preferred_skills,
                "minimum_qualifications": min_qualifications,
                "experience_years": experience_years,
                "employment_type": employment_type,
                "location": location,
                "salary_range": salary_range,
                "salary_min": salary_min,
                "salary_max": salary_max,
                "education_level": education_level,
                "description": job_description_text,
                "username": username,
                "session_id": session_id
            }

            
                
            import json
            ai_structured_jd = await call_gemini_with_config("Job Description", JobDescription,json.dumps(jd_row_dict))
            jd_final_dict = ai_structured_jd.model_dump()
            
        # 3. Persistence
        job_id = create_job_description(jd_final_dict)

        return {
            "status": "success",
            "job_id": job_id,
            "title": jd_final_dict.get("title"),
            "message": f"Job description for {jd_final_dict.get("title")} created successfully."
        }

    except ValidationError as ve:
        logger.error(f"AI Schema Validation Error: {ve.json()}")
        raise HTTPException(status_code=422, detail="AI failed to structure JD according to schema.")
    except Exception as e:
        logger.error(f"Failed to process job_description: {str(e)}", exc_info=True)
        # Production: Return generic error. Local: Global handler provides detail.
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, 
            detail="An error occurred while processing the Job Description."
        )

@router.get("/titles", status_code=status.HTTP_200_OK)
async def fetch_job_titles():
    """Returns a list of all unique job titles for dropdown menus."""
    try:
        return {"job_titles": get_job_titles() or []}
    except Exception as e:
        logger.error(f"Error fetching job titles: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not retrieve job titles."
        )
