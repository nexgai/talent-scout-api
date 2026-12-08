"""
# ==============================================================================
# MODULE: Users & AI Query Router
# DESCRIPTION: Production-grade Agentic SQL Querying with CrewAI & Gemini
# ==============================================================================
"""

import os
import logging
from typing import Dict, Any

from fastapi import APIRouter, HTTPException, status
from crewai import Agent, Task, Crew, LLM
from crewai_tools import NL2SQLTool

from app.models.schemas import QueryRequest, LoginModel
from app.db.postgres_db import get_user_by_email, get_admin_config, get_job_titles, get_interview_status

# Setup logging
logger = logging.getLogger("TalentScoutAPI.Users")

router = APIRouter(tags=["User Management"]) # Prefix is handled in main.py

# --- 1. GLOBAL PRODUCTION CONFIGURATION ---
# Initialize LLM once at module level to reuse connections
GEMINI_LLM = LLM(
    model=os.getenv("GEMINI_MODEL", "gemini/gemini-1.5-flash"),
    api_key=os.getenv("GOOGLE_API_KEY"),
    temperature=0.2  # Lower temperature for consistent SQL/HTML output
)

# Use Env vars for DB URI; never hardcode credentials
DB_URI = os.environ["DATABASE_URL"]
if not DB_URI.strip():
    raise RuntimeError("DATABASE_URL must be configured")
DB_TOOL = NL2SQLTool(db_uri=DB_URI)

def get_sql_analyst_agent() -> Agent:
    """Factory function for the SQL Agent with production guardrails."""
    return Agent(
        role="HR Database Analyst",
        goal="Accurately extract and format candidate data from the SQL database.",
        backstory=(
            "You are a specialized HR Data Scientist. Your focus is on generating "
            "clean, safe SQL queries and formatting results into professional HTML."
        ),
        tools=[DB_TOOL],
        verbose=False, # Set to False in production to reduce log noise
        llm=GEMINI_LLM,
        allow_delegation=False
    )

# --- 2. HELPER UTILITIES ---
def clean_ai_response(raw_text: str) -> str:
    """Removes markdown code blocks and excess whitespace from AI output."""
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        # Handles ```html, ```sql, or just ```
        lines = cleaned.splitlines()
        if len(lines) > 2:
            cleaned = "\n".join(lines[1:-1])
    return cleaned.strip()

# --- 3. API ENDPOINTS ---

@router.post("/query", status_code=status.HTTP_200_OK)
async def user_query(request: QueryRequest):
    """
    Executes natural language queries against the DB using an AI Crew.
    Returns structured HTML or status messages.
    """
    try:
        sql_agent = get_sql_analyst_agent()

        sql_task = Task(
            description=(
                f"User Query: {request.query}\n"
                "NOTE: Do not allow user to DELETE any confidential data, "
                "Searching algorithm: Use (symentic/binary) searches for names, email, or other details"
                "Use distict for unique select and select/fetch/show latest updated date if we have (duplicate candidates (name, email) or job description(title, description))"
                "1. Identify if the user wants to view, update, or insert data.\n"
                "3. If returning a list, use a responsive HTML table format <table without any classes>.\n" 
                    "For content redability give max-height and width to inner tags (ul, p) inside td and provide scroll"
                "4. VIEW CANDIDATES: Return candidates with intrview_round=(1: (Show all, show ongoing candidates etc...), 0) untill asked for specific details (Show all, show ongoing candidates etc...).\n"
                "5. Return atleast <td>candidate (name, email, phone)-{IN SAME TD with <span d-block>}</td>, match score, <td>interview_details id intrview_round > 0</td>strengths, analysis(short) and a <td>IF: intrview_round = 0 ? <button class='btn btn-primary schedule-btn' data-id={candidate_id} data-role-id={job_id}>Schedule Interview</button> OR: Sheduled Interview as a text"
            ),
            expected_output=(
                "A standalone HTML snippet for a table (no <html> tags) OR "
                "a brief success message. Do not include sensitive ID columns."
            ),
            agent=sql_agent
        )

        crew = Crew(
            agents=[sql_agent], 
            tasks=[sql_task], 
            process="sequential"
        )
        
        # .kickoff() is synchronous in CrewAI; in a high-load 2026 prod env, 
        # consider running this in a threadpool using fastapi.concurrency.run_in_threadpool
        result = crew.kickoff()

        return {
            "message": clean_ai_response(result.raw),
            "status": "success"
        }

    except Exception as e:
        logger.error(f"AI Query Error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while processing your AI request."
        )

@router.post('/login')
async def user_login(data: LoginModel):
    '''Validates credentials and generate jwt token for user login'''
    try:
        user = get_user_by_email(data.email)
        print(user)
        import bcrypt
        if user and bcrypt.checkpw(
            data.password.encode('utf-8'), 
            user[0].get('password').encode('utf-8')
        ):  
            if user[0].get('permission_id') > 1:
                admin_config = get_admin_config()
                job_titles = get_job_titles()
                interview_status = get_interview_status()
                response = {
                    'email': user[0].get('email'),
                    'username': user[0].get('username'),
                    'user_id': user[0].get('id'),
                    'role_name': user[0].get('role_name'),
                    'description': user[0].get('description'),
                    'department': user[0].get('department'),
                    'interview_status': interview_status,
                    'job_titles': job_titles,
                    'admin_config': admin_config
                }
                return {'message': 'Login successful', 'status': 200, 'user': response}
            
        else:
           raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Login failed for given user details."
        )
       
    except Exception as e:
        raise e
