from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import date, time, datetime
from enum import Enum
from uuid import UUID
from decimal import Decimal

# ==================== ENUMS ====================

class InterviewType(str, Enum):
    PHONE = "phone"
    VIDEO = "video"
    IN_PERSON = "in_person"
    TECHNICAL = "technical"
    HR = "hr"

class InterviewStatus(str, Enum):
    SCHEDULED = "scheduled"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    RESCHEDULED = "rescheduled"
    NO_SHOW = "no_show"

class InterviewOutcome(str, Enum):
    PENDING = "pending"
    SELECTED = "selected"
    REJECTED = "rejected"
    UNDER_DISCUSSION = "under_discussion"
    NEXT_ROUND = "next_round"

class RoundType(str, Enum):
    SCREENING = "screening"
    TECHNICAL = "technical"
    HR = "hr"
    MANAGER = "manager"
    FINAL = "final"

class EventType(str, Enum):
    INTERVIEW = "interview"
    FOLLOW_UP = "follow_up"
    DEADLINE = "deadline"
# ==================== LOGIN MODELS ====================

class LoginModel(BaseModel):
    email: str
    password: str
    
# ==================== CHAT MODELS ====================

class QueryRequest(BaseModel):
    query: str
    session_id: Optional[str] = None
    username: Optional[str] = None

class ChatSessionCreate(BaseModel):
    user_id: int
    title: str

class ChatSessionResponse(BaseModel):
    id: int
    user_id: int
    title: str
    created_at: datetime
    updated_at: datetime

class MessageCreate(BaseModel):
    session_id: int
    role: str = Field(..., pattern="^(user|assistant|system)$")
    content: str

class MessageResponse(BaseModel):
    role: str
    content: str
    created_at: datetime

# ==================== JOB DETAILS MODEL =========================

class EmploymentType(str, Enum):
    FULL_TIME = "full_time"
    PART_TIME = "part_time"
    CONTRACT = "contract"
    INTERNSHIP = "internship"

class JobStatus(str, Enum):
    ACTIVE = "active"
    CLOSED = "closed"
    DRAFT = "draft"
    ON_HOLD = "on_hold"

class JobDescription(BaseModel):    
    organization_name: Optional[str] = None
    title: str = Field(..., description="The official job title")
    department: Optional[str] = None
    description: Optional[str] = None

    # Text fields
    responsibilities: Optional[str] = Field(None, description="Key duties and responsibilities")
    required_skills: Optional[str] = None
    preferred_skills: Optional[str] = None
    minimum_qualifications: Optional[str] = None
    
    # Metadata and Classification
    experience_years: Optional[str] = None
    employment_type: Optional[str] = None
    location: Optional[str] = None
    
    # Salary Info
    salary_range: Optional[str] = None
    salary_min: Optional[Decimal] = None
    salary_max: Optional[Decimal] = None
    
    education_level: Optional[str] = None
    status: JobStatus = JobStatus.ACTIVE
    


# ==================== CANDIDATE MODELS ====================

class CandidateProfile(BaseModel): 
    # Contact Info
    candidate_name: str = Field(..., description="Full name of the candidate")
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    cv_filepath: Optional[str] = None
    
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
    weaknesses: List[str] = Field(default_factory=list, description="List of areas for improvement")

    # Status tracking
    status: Optional[str] = 'active'
    reviewer_notes: Optional[str] = None
    
    status: Optional[str] = 'active'

class CandidateUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    cv_filepath: Optional[str] = None
    cv_original_filename: Optional[str] = None
    extracted_skills: Optional[List[str]] = None
    experience_years: Optional[str] = None
    education: Optional[str] = None
    current_company: Optional[str] = None
    current_position: Optional[str] = None
    summary: Optional[str] = None
    
class CandidateResponse(BaseModel):
    id: int
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    cv_filepath: Optional[str] = None
    cv_original_filename: Optional[str] = None
    extracted_skills: Optional[List[str]] = None
    experience_years: Optional[str] = None
    education: Optional[str] = None
    current_company: Optional[str] = None
    current_position: Optional[str] = None
    summary: Optional[str] = None
    weaviate_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    

# ==================== INTERVIEW MODELS ====================

class InterviewSchedule(BaseModel):
    
    interview_date: str
    interview_time: str
    duration_minutes: int = 60
    interview_type: str
    interview_stage: str
    interview_format: str
    # location: Optional[str] = None
    interviewer_name: Optional[str] = None
    interviewer_email: Optional[str] = None
    round_number: int = 1
    panel_members: Optional[List[dict]] = None
    parent_interview_id: Optional[str] = None
    id: Optional[str] = None
    
class InterviewCreate(BaseModel):
    candidate_id: int
    candidate_name: str
    position: str
    # job_id: Optional[str] = None
    interview_date: date
    interview_time: time
    duration_minutes: int = 60
    interview_type: InterviewType = InterviewType.VIDEO
    # location: Optional[str] = None
    interviewer_name: Optional[str] = None
    interviewer_email: Optional[str] = None
    notes: Optional[str] = None
    round_number: int = 1
    parent_interview_id: Optional[int] = None

class InterviewUpdate(BaseModel):
    candidate_name: Optional[str] = None
    position: Optional[str] = None
    job_id: Optional[str] = None
    interview_date: Optional[date] = None
    interview_time: Optional[time] = None
    duration_minutes: Optional[int] = None
    interview_type: Optional[InterviewType] = None
    location: Optional[str] = None
    interviewer_name: Optional[str] = None
    interviewer_email: Optional[str] = None
    status: Optional[InterviewStatus] = None
    outcome: Optional[InterviewOutcome] = None
    feedback: Optional[str] = None
    notes: Optional[str] = None

class InterviewResponse(BaseModel):
    id: int
    candidate_id: int
    candidate_name: str
    position: str
    job_id: Optional[str] = None
    interview_date: date
    interview_time: time
    duration_minutes: int
    interview_type: str
    location: Optional[str] = None
    interviewer_name: Optional[str] = None
    interviewer_email: Optional[str] = None
    status: str
    outcome: str
    feedback: Optional[str] = None
    notes: Optional[str] = None
    round_number: int
    parent_interview_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime

class NextRoundCreate(BaseModel):
    interview_date: date
    interview_time: time
    interview_type: InterviewType = InterviewType.TECHNICAL
    location: Optional[str] = None
    interviewer_name: Optional[str] = None
    interviewer_email: Optional[str] = None
    notes: Optional[str] = None

class InterviewOutcomeUpdate(BaseModel):
    outcome: InterviewOutcome
    feedback: Optional[str] = None

class InterviewStatusUpdate(BaseModel):
    status: InterviewStatus

class FeedbackModel(BaseModel):
    id: str
    text: str
    email: str
    name: str
    time: str
# ==================== CALENDAR MODELS ====================

class CalendarEventCreate(BaseModel):
    event_type: EventType
    title: str
    description: Optional[str] = None
    event_date: date
    event_time: Optional[time] = None
    end_time: Optional[time] = None
    candidate_id: Optional[int] = None
    interview_id: Optional[int] = None
    color: str = "#3788d8"

class CalendarEventResponse(BaseModel):
    id: int
    event_type: str
    title: str
    description: Optional[str] = None
    event_date: date
    event_time: Optional[time] = None
    end_time: Optional[time] = None
    candidate_id: Optional[int] = None
    interview_id: Optional[int] = None
    candidate_name: Optional[str] = None
    position: Optional[str] = None
    interview_status: Optional[str] = None
    interview_outcome: Optional[str] = None
    round_number: Optional[int] = None
    color: str
    created_at: datetime

class InterviewFeedback(BaseModel):
    id: str
    interviewer_name: str
    interviewer_email: Optional[str] = None
    technical_skills: Optional[float] = None
    problem_solving: Optional[float] = None
    communication: Optional[float] = None
    teamwork: Optional[float] = None
    cultural_fit: Optional[float] = None
    overall_rating: Optional[float] = None
    strengths_observed: Optional[str] = None
    areas_for_improvement: Optional[str] = None
    specific_examples: Optional[str] = None
    recommendation: Optional[str] = None
    additional_comments: Optional[str] = None
   
class InterviewScore(BaseModel):
    interview_id: str
    communication_score: Optional[float] = None
    cultural_fit_score: Optional[float] = None
    technical_score: Optional[float] = None
    overall_score: Optional[float] = None

    
# ==================== STATISTICS MODELS ====================

class InterviewStats(BaseModel):
    total_interviews: int
    by_status: dict
    by_outcome: dict
    upcoming_7_days: int
    total_candidates: int
    
# ==================== SCORE MODELS ====================

class ScoreModel(BaseModel):
    match_score: float
    profile_score: float
    
# ==================== INTERVIEW QUESTION MODELS ====================

class AnswerTypeEnum(str, Enum):
    radio = "radio"
    checkbox = "checkbox"
    text = "text"

class InterviewQuestionModel(BaseModel):
    question: str
    options: Optional[List[str]] = []
    text_answer: Optional[str] = None
    answer_type: AnswerTypeEnum = AnswerTypeEnum.text
    
class InterviewAnswerModel(BaseModel):
    question: int
    answer: str

class InterviewAnswersSubmission(BaseModel):
    interview_id: str
    job_id: str
    answers: List[InterviewAnswerModel]
    
class InterviewScoreModel(BaseModel):
    correct_answer: int
    num_of_question: int
    obtained_marks: int
    