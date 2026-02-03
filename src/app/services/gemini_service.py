"""
# ==============================================================================
# MODULE: Gemini GenAI Service
# VERSION: 1.0.0 (2026 Production Release)
# DESCRIPTION: Core service for structured AI extraction, scoring, and analysis.
# ==============================================================================
"""

import os
import logging
from typing import Any, List, Optional, Type, TypeVar

from google import genai
from google.genai import types
from pydantic import BaseModel

from ..models.schemas import ScoreModel, InterviewQuestionModel, InterviewScoreModel

# 1. SETUP & SECURITY
# Initialize logger for production observability
logger = logging.getLogger("TalentScoutAPI.GeminiService")

# Use environment variables for all secrets
GEMINI_API_KEY = os.getenv("GOOGLE_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")

if not GEMINI_API_KEY:
    logger.critical("GOOGLE_API_KEY is missing from environment variables.")
    raise RuntimeError("Application cannot start without Gemini API Key.")

# Initialize the modern 2026 SDK Client
# Using the new unified 'google-genai' SDK
client = genai.Client(api_key=GEMINI_API_KEY)

T = TypeVar("T", bound=BaseModel)

# 2. CORE SERVICE FUNCTIONS

async def call_gemini(prompt: str) -> str:
    """Standard text generation with async-ready client calls."""
    try:
        # Note: 2026 SDK supports native async calls to prevent thread blocking
        response = await client.aio.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt
        )
        return response.text
    except Exception as e:
        logger.error(f"Gemini simple call failed: {str(e)}")
        return "AI analysis unavailable at this time."

async def extract_text_from_file_upload(file):
    '''Uploads the given file and extract the text'''
    try:
        # 1. Ensure the file pointer is at the beginning
        file.seek(0)
        uploaded_file = await client.aio.files.upload(
            file=file,
            config={'mime_type': 'application/pdf'} # Match your actual file type
        )
        print(f"File uploaded: {uploaded_file.name}")

        # 2. Generate content referencing the uploaded file's URI
        # For large files, use the URI rather than raw bytes
        response = await client.aio.models.generate_content(
            model=GEMINI_MODEL,
            contents=[
                "Please extract text from this document (resume/job descrition), file could contain img, screen shot, any possible layout/format",
                uploaded_file  # Pass the file object directly
            ]
        )
        print('response', response)
        raw_text = response.text
        print(raw_text)
        return raw_text
    except Exception as e:
        return str(e)
    
async def call_gemini_with_config(
    upload_type: str, 
    pydantic_model: Type[T], 
    content: str
) -> T:
    """Structured data extraction using Pydantic models."""
    try:
        response = await client.aio.models.generate_content(
            model=GEMINI_MODEL,
            contents=[
                f"Extract structured data for this {upload_type} content.",
                "check for the required details from content (phone: +91/ [0-9]+{10}, email: {@domain.co(m)})",
                """candidate_name: str = Field(..., description="Full name of the candidate")
                        email: Optional[EmailStr] = None
                        phone: Optional[str] = None
                        
                        # Extracted Experience (Mapping to JSONB and Text)
                        skills: List[str] = Field(default_factory=list, description="Array of technical and soft skills")
                        experience_years: Optional[str] = Field(None, description="Total years of experience as a string")
                        education: Optional[str] = Field(None, description="Summary of educational background")
                        current_company: Optional[str] = None
                        current_position: Optional[str] = None

                        # Analysis results (LLM-generated evaluation)
                        match_score: Optional[Decimal] = Field(None, ge=0, le=100, description="0-100 fit score")
                        match_explanation: Optional[str] = Field(None, description='Match score explaination')
                        analysis_summary: Optional[str] = Field(None, description="Overall executive summary of the candidate")
                        strengths: List[str] = Field(default_factory=list, description="List of key candidate strengths")
                        weaknesses: List[str] = Field(default_factory=list, description="List of areas for improvement")"""
                "Add neccessory details if missing i.e (skills, required technologies)",
                content.strip()
            ],
            config=types.GenerateContentConfig(
                response_mime_type='application/json',
                response_schema=pydantic_model,
                temperature=0.1  # Low temperature for strict schema adherence
            )
        )
        print("res", response)
        return response.parsed
    except Exception as e:
        logger.error(f"Structured extraction error for {upload_type}: {str(e)}")
        raise RuntimeError(f"AI failed to parse {upload_type} correctly.")

async def generate_score(cv_data: dict, job_details: dict) -> ScoreModel:
    """Matches CV profile against JD to generate 0-100 scores."""
    prompt = (
        "Analyze candidate fit for the role. Consider MNC experience, "
        "project complexity, and total years of professional experience."
    )
    
    try:
        response = await client.aio.models.generate_content(
            model=GEMINI_MODEL,
            contents=[
                prompt,
                f"Candidate: {cv_data}",
                f"Job Details: {job_details}"
            ],
            config=types.GenerateContentConfig(
                response_mime_type='application/json',
                response_schema=ScoreModel
            )
        )
        return response.parsed
    except Exception as e:
        logger.error(f"Scoring error: {str(e)}")
        # Return fallback score in production to avoid crashing the pipeline
        return ScoreModel(match_score=0, profile_score=0, summary="Error in AI Scoring.")

async def generate_interview_questions(job_details: dict) -> List[InterviewQuestionModel]:
    """Generates 7-9 technical interview questions based on job context."""
    try:
        response = await client.aio.models.generate_content(
            model=GEMINI_MODEL,
            contents=[
                "Generate 7-9 technical questions (radio/checkbox/text) for this role.",
                f"JD: {job_details}"
            ],
            config=types.GenerateContentConfig(
                response_mime_type='application/json',
                response_schema=list[InterviewQuestionModel]
            )
        )
        return response.parsed
    except Exception as e:
        logger.error(f"Interview generation failed: {str(e)}")
        return []
