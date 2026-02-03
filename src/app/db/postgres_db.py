"""
# ==============================================================================
# MODULE: PostgreSQL Database Service 
# VERSION: 1.0.0 (2026 Production Release)
# DESCRIPTION: Core service for Interview details, CV analysis, and job descriptions storage
# ==============================================================================
"""

import os
import json
import psycopg2
from psycopg2 import pool
from psycopg2.extras import RealDictCursor, Json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, List, Dict, Any
from contextlib import contextmanager
import base64
from app.models.schemas import InterviewScore, FeedbackModel
from dotenv import load_dotenv
# Connection pool
_connection_pool = None

SCHEMA_PATH = Path(__file__).parent / "postgres_schema.sql"
load_dotenv()

def get_connection_pool():
    """Get or create the connection pool."""
    # Database configuration from environment variables
    conn = psycopg2.connect(
        host=str(os.getenv("POSTGRES_HOST")),
        port=5432,
        user=str(os.getenv("POSTGRES_USER")),        
        password=str(os.getenv("POSTGRES_PASSWORD")),
        dbname=str(os.getenv("POSTGRES_DB_NAME"))
    )

    return conn

@contextmanager
def get_connection():
    """Context manager for getting a database connection from the pool."""
    conn = get_connection_pool()
    try:
        yield conn
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        # pool.putconn(conn)
        pass


def init_db():
    """Initialize the database with the schema."""
    with get_connection() as conn:
        cursor = conn.cursor()
        print("SCHEMA_PATH", SCHEMA_PATH)
        with open(SCHEMA_PATH, "r") as f:
            cursor.execute(f.read())
        conn.commit()
        print("PostgreSQL database initialized successfully.")


def close_pool():
    """Close all connections in the pool."""
    global _connection_pool
    if _connection_pool:
        _connection_pool.closeall()
        _connection_pool = None


# ==================== JOB DESCRIPTIONS ====================

def create_job_description(job_description) -> str:
    """Create a new job description and return its UUID."""
    
    columns = [
        'organization_name', 'title', 'department', 'description', 'responsibilities',
        'required_skills', 'preferred_skills', 'minimum_qualifications',
        'experience_years', 'employment_type', 'location', 'salary_range',
        'salary_min', 'salary_max', 'education_level', 'status'
    ]
    
    values = [job_description.get(col) for col in columns[:-1]] + ["active"]
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            placeholders = ', '.join(['%s'] * len(columns))
            
            cursor.execute(f"""
                INSERT INTO job_descriptions ({', '.join(columns)})
                VALUES ({placeholders})
                RETURNING id
            """, values)
            job_id = cursor.fetchone()[0]
            return job_id
    except Exception as e:
        print(str(e))
        return str(e)


def get_job_description(job_id: str) -> Optional[Dict[str, Any]]:
    """Get a job description by ID."""
    with get_connection() as conn:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        cursor.execute("SELECT * FROM job_descriptions WHERE id = %s", (job_id,))
        row = cursor.fetchone()
        return dict(row) if row else None


def get_all_job_descriptions(
    status: Optional[str] = None,
    department: Optional[str] = None,
    limit: int = 100,
    offset: int = 0
) -> List[Dict[str, Any]]:
    """Get all job descriptions with optional filters."""
    with get_connection() as conn:
        cursor = conn.cursor(cursor_factory=RealDictCursor)

        query = "SELECT * FROM job_descriptions WHERE 1=1"
        params = []

        if status:
            query += " AND status = %s"
            params.append(status)
        if department:
            query += " AND department = %s"
            params.append(department)

        query += " ORDER BY created_at DESC LIMIT %s OFFSET %s"
        params.extend([limit, offset])

        cursor.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]


def get_job_titles() -> List[Dict[str, str]]:
    """Get all job titles with their IDs."""
    with get_connection() as conn:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        cursor.execute("SELECT id as job_id, title, status FROM job_descriptions ORDER BY created_at DESC")
        
        return [{"job_id": str(row["job_id"]), "title": row["title"], "status": row["status"]} for row in cursor.fetchall()]
    

def get_interview_status():
    """Get all interview status"""
    with get_connection() as conn:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        cursor.execute("SELECT * from interview_status_view")

        return [dict(row) for row in cursor.fetchall()]


def update_job_description(job_id: str, **kwargs) -> bool:
    """Update a job description."""
    if not kwargs:
        return False

    # Convert dict/list values to JSON strings for PostgreSQL
    for key, value in kwargs.items():
        if isinstance(value, (dict, list)):
            kwargs[key] = json.dumps(value)

    with get_connection() as conn:
        cursor = conn.cursor()

        fields = ', '.join([f"{k} = %s" for k in kwargs.keys()])
        values = list(kwargs.values())
        values.append(job_id)

        cursor.execute(f"UPDATE job_descriptions SET {fields} WHERE id = %s", values)
        return cursor.rowcount > 0


def delete_job_description(job_id: str) -> bool:
    """Delete a job description."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM job_descriptions WHERE id = %s", (job_id,))
        return cursor.rowcount > 0

# ==================== CV/RESUME ANALYSIS ====================

def create_cv_analysis(candidate_data, scoring_data, job_id, job_title) -> str:
   
    """Create a new CV analysis record and return its UUID."""
    try:

        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO cv_analysis (
                    candidate_name, email, phone, job_id, job_title,
                    cv_filepath, skills, experience_years,
                    education, current_company, current_position, match_score,
                    analysis_summary, strengths, weaknesses, status
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id
            """, (
                candidate_data.get('candidate_name'), candidate_data.get('email'), candidate_data.get('phone'), job_id, job_title,
                candidate_data.get('cv_filepath'),
                Json(candidate_data.get("skills") or []),
                candidate_data.get('experience_years'), candidate_data.get('education'), candidate_data.get('current_company'), 
                candidate_data.get('current_position'),
                scoring_data, candidate_data.get('analysis_summary'),
                Json(candidate_data.get('strengths') or []),
                Json(candidate_data.get('weaknesses') or []),
                "active"
            ))
            cv_id = cursor.fetchone()[0]
            print("cv_id", cv_id)
            return cv_id
    except Exception as e:
        print("cv_id error:", str(e))
        return str(e)


def get_cv_analysis(cv_id: str) -> Optional[Dict[str, Any]]:
    """Get a CV analysis by ID."""
    with get_connection() as conn:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        cursor.execute("SELECT * FROM cv_analysis WHERE id = %s", (cv_id,))
        row = cursor.fetchone()
        return dict(row) if row else None


def get_cv_analysis_by_email(email: str) -> Optional[Dict[str, Any]]:
    """Get a CV analysis by candidate email."""
    with get_connection() as conn:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        cursor.execute("SELECT * FROM cv_analysis WHERE email = %s ORDER BY created_at DESC LIMIT 1", (email,))
        row = cursor.fetchone()
        return dict(row) if row else None


def get_cv_analyses_by_job(job_id: str, limit: int = 100) -> List[Dict[str, Any]]:
    """Get all CV analyses for a specific job, ordered by match score."""
    with get_connection() as conn:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        cursor.execute("""
            SELECT * FROM cv_analysis
            WHERE job_id = %s
            ORDER BY match_score DESC NULLS LAST, created_at DESC
            LIMIT %s
        """, (job_id, limit))
        return [dict(row) for row in cursor.fetchall()]


def get_all_cv_analyses(
    status: Optional[str] = None,
    job_id: Optional[str] = None,
    min_score: Optional[float] = None,
    limit: int = 100,
    offset: int = 0
) -> List[Dict[str, Any]]:
    """Get all CV analyses with optional filters."""
    with get_connection() as conn:
        cursor = conn.cursor(cursor_factory=RealDictCursor)

        query = "SELECT * FROM cv_analysis WHERE 1=1"
        params = []

        if status:
            query += " AND status = %s"
            params.append(status)
        if job_id:
            query += " AND job_id = %s"
            params.append(job_id)
        if min_score is not None:
            query += " AND match_score >= %s"
            params.append(min_score)

        query += " ORDER BY match_score DESC NULLS LAST, created_at DESC LIMIT %s OFFSET %s"
        params.extend([limit, offset])

        cursor.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]


def update_cv_analysis(cv_id: str, **kwargs) -> bool:
    """Update a CV analysis record."""
    if not kwargs:
        return False

    # Convert dict/list values to JSON strings for PostgreSQL
    for key, value in kwargs.items():
        if isinstance(value, (dict, list)):
            kwargs[key] = json.dumps(value)

    with get_connection() as conn:
        cursor = conn.cursor()

        fields = ', '.join([f"{k} = %s" for k in kwargs.keys()])
        values = list(kwargs.values())
        values.append(cv_id)

        cursor.execute(f"UPDATE cv_analysis SET {fields} WHERE id = %s", values)
        return cursor.rowcount > 0


def delete_cv_analysis(cv_id: str) -> bool:
    """Delete a CV analysis record."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM cv_analysis WHERE id = %s", (cv_id,))
        return cursor.rowcount > 0

  
def get_candidate_list():
    """Get all candidates with AI interview DONE(primary status)"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM cv_analysis where ai_interview_score > 0;
        """)
        rows = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]
        return [dict(zip(columns, row)) for row in rows]

def get_candidate(candidate_id):
    """Get candidate detail by ID"""
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''SELECT ca.id,
                            ca.candidate_name,
                            ca.email, 
                            ca.phone, 
                            ca.job_title, 
                            ca.cv_filepath, 
                            ca.skills, 
                            ca.experience_years, 
                            ca.education, 
                            ca.match_score, 
                            ca.match_explanation, 
                            ca.ai_interview_score, 
                            ca.analysis_summary, 
                            ca.strengths, 
                            ca.weaknesses, 
                            ca.status, 
                    jsonb_agg(
                        jsonb_build_object(
                            'interview_id', i.id,
                            'id', i.candidate_id,
                            'status', i.status,
                            'scheduled_at', i.interview_date,
                            'feedback', i.feedback,
                            'type', i.interview_type, 
                            'formate', i.interview_format, 
                            'interviewer_name', i.interviewer_name, 
                            'email', i.interviewer_email, 
                            'members', i.panel_members, 
                            'stage', i.interview_stage,
                            'technical_score', i.technical_score, 
                            'communication_score', i.communication_score, 
                            'cultur_fit_score', i.cultural_fit_score, 
                            'overall_score', i.overall_score, 
                            'round_number', i.round_number, 
                            'stage_type', i.round_type
                        ) 
                        ORDER BY i.interview_date DESC
                    ) AS interviews
                FROM cv_analysis ca
                JOIN interview_details i
                    ON i.candidate_id = ca.id
                WHERE ca.id = %s
                GROUP BY ca.id;
            ''', (candidate_id, ))
                    
            rows = cursor.fetchall()
            if len(rows) > 0:
                columns = [desc[0] for desc in cursor.description]
                return [dict(zip(columns, row)) for row in rows][0]
    except Exception as e:
        raise e

def get_candidate_detail_email(candidate_id):
    """Get candidate basic detail by ID for email"""
    try: 
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''SELECT candidate_name, email, job_title from cv_analysis WHERE id = %s''', (candidate_id,))
                        
            rows = cursor.fetchall()
            columns = [desc[0] for desc in cursor.description]
            return [dict(zip(columns, row)) for row in rows][0]
    except Exception as e:
        return {'err': str(e)}
    
    
# ==================== INTERVIEW DETAILS ====================
def ai_interview(candidate_id, job_id):
    """Create a AI interview and return its UUID."""
    try:
        next_week_date = datetime.now() + timedelta(days=7)
        
        with get_connection() as conn:
            cursor = conn.cursor(cursor_factory=RealDictCursor)

            # Use current date and time
            now = datetime.now()
            interview_date = now.date()
            interview_time = now.time()

            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT candidate_name, job_title from cv_analysis 
                WHERE id = %s
            """, (candidate_id, ))
            row = cursor.fetchone()
           
            cursor.execute("""
                INSERT INTO interview_details (
                    candidate_id, job_id,
                    interview_date, interview_time, duration_minutes, timezone,
                    interview_type, interview_format, location, interviewer_name,
                    interviewer_email, interviewer_department, panel_members,
                    interviewer_notes,
                    meeting_link
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id
            """, (
                candidate_id, job_id,
                interview_date, interview_time, 20, "UTC",
                "online", "assessment", "remote", "Manikanta",
                "manikanth@nexgai.com", "IT",
                Json([]), "", ""
            ))
            
            interview_id = cursor.fetchone()[0]
            if interview_id:
                raw = f"exam={job_id}|candidate_name={row[0]}|interview_id={interview_id}|title={row[1]}|exp={next_week_date}"
                encoded = base64.b64encode(raw.encode("utf-8")).decode("utf-8")
                # '''Update the interview link'''
                cursor.execute("""
                    UPDATE interview_details SET meeting_link = %s WHERE id = %s
                    """, (encoded, interview_id))
                
                if cursor.rowcount > 0:
                    return {'interview_id': interview_id, 'token': encoded}
                else:
                    return None
            return None

    except Exception as e:
        return str(e)


def evaluate_candidate_exam(interview_id, answers, job_id):
    """Evaluates cadidates result"""
    with get_connection() as conn:
        cursor = conn.cursor()
        
        payload = [a.model_dump() for a in answers]
        cursor.execute("""
            UPDATE interview_details SET ai_interview_answers = %s
            WHERE id = %s
        """, (Json(payload), interview_id))
        
        # 2. Extract answers safely
        answer_list = [item["answer"] for item in payload]
        cursor.execute("""
            SELECT COUNT(*) AS correct_answers
            FROM interview_questions where correct_answer = ANY(%s) AND job_id = %s
        """, (answer_list, job_id))
        
        rows = cursor.fetchone()[0]
        print(rows, "correct_answers")
        return rows


def update_interview_marks(interview_id: str, correct_answer: int) -> bool:
    """Update interview marks in cv_analysis table for a candidate."""

    with get_connection() as conn:
        cursor = conn.cursor()
        
        cursor.execute("""
            UPDATE interview_details
            SET ai_interview_score = %s, completed_stage = 'ai_interview', status = 'completed'
            WHERE id = %s
        """, (correct_answer, interview_id))
        
        return cursor.rowcount


def update_interview_status(interview_id: str, status:str) -> bool:
    """Update interview status."""
    try:
        with get_connection() as conn:
            cursor = conn.cursor()

            cursor.execute("""
                UPDATE interview_details
                SET status = %s, completed_stage = interview_stage
                WHERE id = %s
            """, (status, interview_id))
            print(status)
            return cursor.rowcount > 0
    except Exception as e:
        return str(e)
    

def update_interview(schedule_data) -> bool:
    """Updated current interview details."""
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE interview_details SET 
                    interview_date = %s, interview_time = %s,
                    interview_type = %s, interview_format = %s, interviewer_name = %s,
                    interviewer_email = %s, panel_members = %s, 
                    round_number = %s, interview_stage = %s, round_type = %s
                     WHERE id = %s
                RETURNING id
            """, (schedule_data.interview_date,  schedule_data.interview_time,
                  schedule_data.interview_type, schedule_data.interview_format, schedule_data.interviewer_name, 
                  schedule_data.interviewer_name, Json(schedule_data.panel_members) if schedule_data.panel_members else None,
                  schedule_data.round_number, f'{schedule_data.interview_stage}_{schedule_data.round_number}',
                  schedule_data.interview_stage, schedule_data.id
                  ))
    
            interview_id = cursor.fetchone()[0]
    
            return str(interview_id)
        
    except Exception as e:
        return str(e)


def schedule_interview(schedule_data, parent_interview) -> bool:
    """Schedule another/next interview."""
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO interview_details (
                    parent_interview_id, candidate_id, job_id,
                    ai_interview_score,
                    interview_date, interview_time, duration_minutes,
                    interview_type, interview_format, location, interviewer_name,
                    interviewer_email, interviewer_department, panel_members, 
                    interviewer_notes, completed_stage, status, round_number, interview_stage, round_type,
                    meeting_link
                ) VALUES (%s, %s, %s, %s, %s::date, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id
            """, (parent_interview.get('id'), parent_interview.get('candidate_id'), parent_interview.get('job_id'), parent_interview.get('ai_interview_score'), schedule_data.interview_date, 
                  schedule_data.interview_time, '30', schedule_data.interview_type, schedule_data.interview_format, 'Remote', schedule_data.interviewer_name, 
                  schedule_data.interviewer_name, 'IT', Json(schedule_data.panel_members) if schedule_data.panel_members else None,
                  "", parent_interview.get('interview_stage'), "scheduled", schedule_data.round_number, f'{schedule_data.interview_stage}_{schedule_data.round_number}',
                  schedule_data.interview_stage, "", 
                  ))
            
            interview_id = cursor.fetchone()[0]
            
            cursor.execute("""
                UPDATE interview_details SET status = 'completed' WHERE id = %s;
            """, (parent_interview.get('id'),))
            
            return str(interview_id)
        
    except Exception as e:
        return str(e)


def add_interview_feedback(feedback: FeedbackModel) -> str:
    """Add feedback for an interview."""
    print(feedback.model_dump_json(), feedback.id)
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""UPDATE interview_details SET feedback = feedback || %s
                       WHERE id = %s
        RETURNING id;""", (Json([feedback.model_dump(mode='json')]), feedback.id))
        
        return cursor.rowcount > 0


def add_interview_score(data: InterviewScore):
    """Add score for an interview."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE interview_details SET communication_score = %s, cultural_fit_score = %s,
                technical_score = %s, overall_score = %s WHERE id = %s
            RETURNING id
        """, (
            data.communication_score, data.cultural_fit_score, data.technical_score, data.overall_score, data.interview_id
        ))
        
        return cursor.rowcount > 0


def get_interviews_list():
    """Get all scheduled interview"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""SELECT
                i.id,
                i.candidate_id,
                c.candidate_name,
                c.email AS candidate_email,
                i.job_id,
                j.title AS job_title,
                i.interview_date,
                i.interview_time,
                i.duration_minutes,
                i.interview_type,
                i.interview_format,
                i.location,
                i.panel_members,
                i.interviewer_name,
                i.interviewer_email,
                i.status,
                i.round_number,
                i.round_type,
                i.overall_score,
                i.feedback,
                i.ai_interview_score,
                i.technical_score,
                i.interview_stage,
                i.completed_stage,
                i.communication_score,
                i.cultural_fit_score,
                i.meeting_link,
                i.created_at,
                i.updated_at
            FROM interview_details i
            LEFT JOIN cv_analysis c ON i.candidate_id = c.id
            LEFT JOIN job_descriptions j ON i.job_id = j.id
            WHERE i.status != 'rejected'
            ORDER BY i.interview_date DESC, i.interview_time DESC;""")

        rows = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]
        
        return [dict(zip(columns, row)) for row in rows]
    

def get_interview(interview_id: str) -> Optional[Dict[str, Any]]:
    """Get an interview by ID."""
    with get_connection() as conn:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        cursor.execute("SELECT * FROM interview_details WHERE id = %s", (interview_id,))
        row = cursor.fetchone()
        return dict(row) if row else None


# ==================== INTERVIEW QUESTIONS ====================

def add_interview_question(
    interview_id: str,
    question_text: str,
    question_category: Optional[str] = None,
    expected_answer: Optional[str] = None,
    candidate_answer: Optional[str] = None,
    score: Optional[float] = None,
    notes: Optional[str] = None,
    asked_by: Optional[str] = None
) -> str:
    """Add a question record for an interview."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO interview_questions (
                interview_id, question_text, question_category,
                expected_answer, candidate_answer, score, notes, asked_by
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
        """, (
            interview_id, question_text, question_category,
            expected_answer, candidate_answer, score, notes, asked_by
        ))
        return str(cursor.fetchone()[0])


def get_interview_questions(interview_id: str) -> List[Dict[str, Any]]:
    """Get all questions for an interview."""
    with get_connection() as conn:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        cursor.execute("""
            SELECT * FROM interview_questions
            WHERE interview_id = %s
            ORDER BY created_at ASC
        """, (interview_id,))
        return [dict(row) for row in cursor.fetchall()]

# ==================== STATISTICS ====================

def get_interview_statistics() -> Dict[str, Any]:
    """Get interview statistics for dashboard."""
    with get_connection() as conn:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        cursor.execute("SELECT * FROM interview_statistics")
        row = cursor.fetchone()
        return dict(row) if row else {}


def get_candidate_pipeline() -> List[Dict[str, Any]]:
    """Get candidate pipeline view."""
    with get_connection() as conn:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        cursor.execute("SELECT * FROM candidate_pipeline LIMIT 100")
        return [dict(row) for row in cursor.fetchall()]


def get_dashboard_stats() -> Dict[str, Any]:
    """Get comprehensive dashboard statistics."""
    with get_connection() as conn:
        cursor = conn.cursor(cursor_factory=RealDictCursor)

        stats = {}

        # Total jobs
        cursor.execute("SELECT COUNT(*) as count FROM job_descriptions WHERE status = 'active'")
        stats['active_jobs'] = cursor.fetchone()['count']

        # Total candidates
        cursor.execute("SELECT COUNT(*) as count FROM cv_analysis")
        stats['total_candidates'] = cursor.fetchone()['count']

        # Candidates by status
        cursor.execute("""
            SELECT status, COUNT(*) as count
            FROM cv_analysis
            GROUP BY status
        """)
        stats['candidates_by_status'] = {row['status']: row['count'] for row in cursor.fetchall()}

        # Interview stats
        cursor.execute("SELECT * FROM interview_statistics")
        interview_stats = cursor.fetchone()
        if interview_stats:
            stats.update(dict(interview_stats))

        # Recent activity
        cursor.execute("""
            SELECT COUNT(*) as count FROM cv_analysis
            WHERE created_at >= CURRENT_DATE - 7
        """)
        stats['new_candidates_7_days'] = cursor.fetchone()['count']

        return stats


# ==================== AUDIT LOG ====================

def log_audit(
    table_name: str,
    record_id: str,
    action: str,
    old_values: Optional[Dict] = None,
    new_values: Optional[Dict] = None,
    changed_by: Optional[str] = None
):
    """Log an audit entry."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO audit_log (table_name, record_id, action, old_values, new_values, changed_by)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            table_name, record_id, action,
            Json(old_values) if old_values else None,
            Json(new_values) if new_values else None,
            changed_by
        ))

  
# ==================== USER/ADMIN ====================

def get_user_by_email(useremail):
    """Find user by email"""
 
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM admin_roles 
                WHERE email = %s;
        """, (useremail,))
        rows = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]
        return [dict(zip(columns, row)) for row in rows]

def get_admin_config():
    """Get all users"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT username, email, position, department, role_name FROM admin_roles;
        """)
        rows = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]
        return [dict(zip(columns, row)) for row in rows]

# ==================== AI INTERVIEW QUESTION ====================

def get_exam_question(job_id):
    """Get interview question and option for given job_id"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM interview_questions where job_id = %s;
        """, (job_id,))
        rows = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]
        return [dict(zip(columns, row)) for row in rows]

if __name__ == "__main__":
    # Initialize the database when run directly
    init_db()
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM admin_roles;
        """)
        rows = cursor.fetchall()
        print(rows)
    print("Database initialized successfully!")
