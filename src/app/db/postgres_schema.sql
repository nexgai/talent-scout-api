-- PostgreSQL Schema for Talent Scout

-- ==================== INTERVIEW STATUS ====================

CREATE TABLE IF NOT EXISTS interview_status (
    id SMALLSERIAL PRIMARY KEY,
    code VARCHAR(50) UNIQUE NOT NULL,
    label VARCHAR(100) NOT NULL,
    sort_order SMALLINT NOT NULL,
    is_active BOOLEAN DEFAULT TRUE
);

-- Ensure the uuid-ossp extension is enabled for uuid_generate_v4()
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ==================== ADMIN ====================
CREATE TABLE IF NOT EXISTS admin_roles (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    username TEXT NOT NULL,
    email VARCHAR(50) NOT NULL,
    password VARCHAR(255),
    position TEXT NOT NULL,
    department TEXT NOT NULL,
    permission_id INT NOT NULL DEFAULT 2, --1: super admin, 2: admin, 3: dashboard view access, 4: panel members
    role_name TEXT NOT NULL DEFAULT 'Admin',
    description TEXT NOT NULL DEFAULT 'Can access wole dashboard and add users, Can not delete user',

    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);


-- CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- ==================== JOB DESCRIPTIONS ====================
CREATE TABLE IF NOT EXISTS job_descriptions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_name VARCHAR(255),
    title VARCHAR(255) NOT NULL,
    department VARCHAR(255),
    description TEXT,
    responsibilities TEXT,
    required_skills TEXT,
    preferred_skills TEXT,
    minimum_qualifications TEXT,
    experience_years VARCHAR(50),
    employment_type VARCHAR(50),  -- full_time, part_time, contract, internship
    location VARCHAR(255),
    salary_range VARCHAR(100),
    salary_min DECIMAL(12, 2),
    salary_max DECIMAL(12, 2),
    education_level VARCHAR(100),
    status VARCHAR(50) DEFAULT 'active',  -- active, closed, draft, on_hold

    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Index for common queries
CREATE INDEX IF NOT EXISTS idx_job_descriptions_title ON job_descriptions(title);
CREATE INDEX IF NOT EXISTS idx_job_descriptions_status ON job_descriptions(status);
CREATE INDEX IF NOT EXISTS idx_job_descriptions_department ON job_descriptions(department);
CREATE INDEX IF NOT EXISTS idx_job_descriptions_created_at ON job_descriptions(created_at);

-- ==================== CV/RESUME ANALYSIS ====================
CREATE TABLE IF NOT EXISTS cv_analysis (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    candidate_name VARCHAR(255) NOT NULL,
    email VARCHAR(255),
    phone VARCHAR(50),
    job_id UUID,  -- Reference to job_descriptions (no strict FK to allow flexible insertion order)
    job_title VARCHAR(255),
    cv_filepath VARCHAR(500),

    -- Extracted information
    skills JSONB DEFAULT '[]'::jsonb,  -- Array of skills
    experience_years VARCHAR(50),
    education TEXT,
    current_company VARCHAR(255),
    current_position VARCHAR(255),

    -- Analysis results
    match_score DECIMAL(5, 2),  -- 0-100 score
    match_explanation TEXT, 
    ai_interview_score INTEGER DEFAULT 0,  -- 0-100 interview score
    analysis_summary TEXT,
    strengths JSONB DEFAULT '[]'::jsonb,  -- Array of strengths
    weaknesses JSONB DEFAULT '[]'::jsonb,  -- Array of areas for improvement
    status VARCHAR(50) DEFAULT 'active',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for CV analysis
CREATE INDEX IF NOT EXISTS idx_cv_analysis_candidate_name ON cv_analysis(candidate_name);
CREATE INDEX IF NOT EXISTS idx_cv_analysis_email ON cv_analysis(email);
CREATE INDEX IF NOT EXISTS idx_cv_analysis_job_id ON cv_analysis(job_id);
CREATE INDEX IF NOT EXISTS idx_cv_analysis_match_score ON cv_analysis(match_score DESC);
CREATE INDEX IF NOT EXISTS idx_cv_analysis_created_at ON cv_analysis(created_at);

-- ==================== INTERVIEW DETAILS ====================
CREATE TABLE IF NOT EXISTS interview_details (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    candidate_id UUID REFERENCES cv_analysis(id) ON DELETE CASCADE,
    job_id UUID REFERENCES job_descriptions(id) ON DELETE SET NULL,
 
    -- Schedule information
    interview_date DATE NOT NULL,
    interview_time TIME NOT NULL,
    duration_minutes INTEGER DEFAULT 60,
    timezone VARCHAR(50) DEFAULT 'UTC',
    ai_interview_answers JSONB DEFAULT '[]'::jsonb,
    -- Interview type and format
    interview_type VARCHAR(50) DEFAULT 'video',  -- phone, video, in_person, technical, hr, panel
    interview_format VARCHAR(50),  -- one_on_one, panel, group, assessment
    location TEXT,  -- Meeting link or physical address

    -- Interviewer details
    interviewer_name VARCHAR(255),
    interviewer_email VARCHAR(255),
    interviewer_department VARCHAR(255) DEFAULT 'IT',
    panel_members JSONB DEFAULT '[]'::jsonb,  -- For panel interviews: [{name, email, role}]

    -- Status/stage tracking
    completed_stage VARCHAR(50) DEFAULT NULL,
    interview_stage VARCHAR(50) DEFAULT 'ai_interview', --'screening_round_1' ,--'screening_round_2', --'technical_round_1'
    status VARCHAR(50) DEFAULT 'pending',  -- pending, completed, rejected, selected. schedules

    -- Feedback and notes
    feedback JSONB DEFAULT '[]'::jsonb,
    ai_interview_score INTEGER DEFAULT 0,
    technical_score DECIMAL(5, 2) DEFAULT 0,  -- 0-100
    communication_score DECIMAL(5, 2) DEFAULT 0,  -- 0-100
    cultural_fit_score DECIMAL(5, 2) DEFAULT 0,  -- 0-100
    overall_score DECIMAL(5, 2) DEFAULT 0,  -- 0-100
    interviewer_notes TEXT DEFAULT '',
    candidate_notes TEXT DEFAULT '',  -- Notes about candidate behavior/responses

    -- Round management
    round_number INTEGER DEFAULT 1,
    round_type VARCHAR(50) DEFAULT 'ai_interview', -- screening, technical, hr, manager, final, offer
    parent_interview_id UUID REFERENCES interview_details(id) ON DELETE SET NULL,

    -- Calendar integration
    meeting_link VARCHAR(500) DEFAULT NULL,

    -- Reminders and notifications
    reminder_sent BOOLEAN DEFAULT FALSE,
    confirmation_sent BOOLEAN DEFAULT FALSE,

    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for interview details
CREATE INDEX IF NOT EXISTS idx_interview_details_candidate_id ON interview_details(candidate_id);
CREATE INDEX IF NOT EXISTS idx_interview_details_job_id ON interview_details(job_id);
CREATE INDEX IF NOT EXISTS idx_interview_details_date ON interview_details(interview_date);
CREATE INDEX IF NOT EXISTS idx_interview_details_status ON interview_details(status);
CREATE INDEX IF NOT EXISTS idx_interview_details_interviewer ON interview_details(interviewer_email);
CREATE INDEX IF NOT EXISTS idx_interview_details_round ON interview_details(round_number);

-- ==================== INTERVIEW FEEDBACK ====================
-- Separate table for detailed feedback from multiple interviewers
CREATE TABLE IF NOT EXISTS interview_feedback (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    interview_id UUID REFERENCES interview_details(id) ON DELETE CASCADE,
    interviewer_name VARCHAR(255) NOT NULL,
    interviewer_email VARCHAR(255),

    -- Scoring
    technical_skills DECIMAL(5, 2),
    problem_solving DECIMAL(5, 2),
    communication DECIMAL(5, 2),
    teamwork DECIMAL(5, 2),
    cultural_fit DECIMAL(5, 2),
    overall_rating DECIMAL(5, 2),

    -- Detailed feedback
    strengths_observed TEXT,
    areas_for_improvement TEXT,
    specific_examples TEXT,
    -- recommendation VARCHAR(50),  -- strong_hire, hire, no_hire, strong_no_hire
    additional_comments TEXT,

    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_interview_feedback_interview_id ON interview_feedback(interview_id);

-- ==================== INTERVIEW QUESTIONS ====================

CREATE TABLE IF NOT EXISTS interview_questions (
    id SERIAL PRIMARY KEY,
    job_id VARCHAR(50) NOT NULL,
    role VARCHAR(50) NOT NULL,              -- ai_engineer, data_engineer
    question_type VARCHAR(30) NOT NULL,     -- technical, logical, problem_solving
    question TEXT NOT NULL,
    options JSONB NOT NULL,
    correct_answer TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_interview_questions_job_id ON interview_questions(job_id);

-- ==================== AUDIT LOG ====================
-- Track changes for compliance
CREATE TABLE IF NOT EXISTS audit_log (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    table_name VARCHAR(100) NOT NULL,
    record_id UUID NOT NULL,
    action VARCHAR(50) NOT NULL,  -- INSERT, UPDATE, DELETE
    old_values JSONB,
    new_values JSONB,
    changed_by VARCHAR(255),
    changed_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_audit_log_table ON audit_log(table_name);
CREATE INDEX IF NOT EXISTS idx_audit_log_record ON audit_log(record_id);
CREATE INDEX IF NOT EXISTS idx_audit_log_action ON audit_log(action);
CREATE INDEX IF NOT EXISTS idx_audit_log_changed_at ON audit_log(changed_at);

-- ==================== FUNCTIONS ====================


CREATE OR REPLACE FUNCTION update_candidate_status()
RETURNS TRIGGER AS $$
BEGIN
    -- Only update if the candidate profile is rejected
    -- IS DISTINCT FROM handles NULL values correctly in 2026
    IF (NEW.status = 'rejected') THEN
        UPDATE cv_analysis 
        SET status = 'rejected' 
        WHERE id = NEW.candidate_id; 
    END IF;

    -- In an AFTER trigger, the return value is ignored, but NEW is standard
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS update_interview_status ON interview_details;

CREATE TRIGGER update_interview_status
    AFTER UPDATE OF status ON interview_details
    FOR EACH ROW
    EXECUTE FUNCTION update_candidate_status();


CREATE OR REPLACE FUNCTION update_candidate_score()
RETURNS TRIGGER AS $$
BEGIN
    -- Only update if the ai_interview_score has actually changed
    -- IS DISTINCT FROM handles NULL values correctly in 2026
    IF (OLD.ai_interview_score IS DISTINCT FROM NEW.ai_interview_score) THEN
        UPDATE cv_analysis 
        SET ai_interview_score = NEW.ai_interview_score 
        WHERE id = NEW.candidate_id; 
    END IF;
    
    -- In an AFTER trigger, the return value is ignored, but NEW is standard
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS update_interview_score ON interview_details;

CREATE TRIGGER update_interview_score
    AFTER UPDATE OF ai_interview_score ON interview_details
    FOR EACH ROW
    EXECUTE FUNCTION update_candidate_score();

-- Function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Apply triggers to tables with updated_at column
DROP TRIGGER IF EXISTS update_job_descriptions_updated_at ON job_descriptions;
CREATE TRIGGER update_job_descriptions_updated_at
    BEFORE UPDATE ON job_descriptions
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

DROP TRIGGER IF EXISTS update_cv_analysis_updated_at ON cv_analysis;
CREATE TRIGGER update_cv_analysis_updated_at
    BEFORE UPDATE ON cv_analysis
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- ==================== VIEWS ====================

-- View for job titles 
CREATE OR REPLACE VIEW job_title_view AS
SELECT
    id AS job_id,
    title,
    status
FROM job_descriptions;

-- View for interview status
CREATE OR REPLACE VIEW interview_status_view AS
SELECT *
FROM interview_status;


-- View for interview list
CREATE OR REPLACE VIEW interview_list AS
SELECT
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
WHERE i.status != 'closed'
ORDER BY i.interview_date DESC, i.interview_time DESC;

-- View for candidate list
CREATE OR REPLACE VIEW candidate_list AS
SELECT
    c.id,
    c.candidate_name,
    c.email,
    c.phone,
    c.job_id,
    j.title AS job_title,
    c.cv_filepath,
    c.skills,
    c.experience_years,
    c.education,
    c.current_company,
    c.current_position,
    c.match_score,
    c.ai_interview_score,
    c.analysis_summary,
    c.strengths,
    c.weaknesses,
    c.status,
    c.created_at,
    c.updated_at
FROM cv_analysis c
LEFT JOIN job_descriptions j ON c.job_id = j.id
ORDER BY c.created_at DESC;

-- View for upcoming interviews
CREATE OR REPLACE VIEW upcoming_interviews AS
SELECT
    i.id,
    c.candidate_name,
    c.email,
    j.title as job_title,
    j.department,
    i.interview_date,
    i.interview_time,
    i.duration_minutes,
    i.interview_type,
    i.location,
    i.interviewer_name,
    i.interviewer_email,
    i.interview_stage,
    i.round_number,
    i.round_type,
    c.match_score as candidate_match_score
FROM interview_details i
LEFT JOIN job_descriptions j ON i.job_id = j.id
LEFT JOIN cv_analysis c ON i.candidate_id = c.id
WHERE i.interview_date >= CURRENT_DATE
AND i.status IN ('scheduled', 'confirmed')
ORDER BY i.interview_date, i.interview_time;

-- View for candidate pipeline
CREATE OR REPLACE VIEW candidate_pipeline AS
SELECT
    c.id,
    c.candidate_name,
    c.email,
    c.job_title,
    c.match_score,
    i.interview_stage,
    c.created_at,
    j.title as applied_position,
    j.department,
    COUNT(i.id) as interview_count,
    MAX(i.interview_date) as last_interview_date,
    MAX(i.interview_stage) as latest_outcome
FROM cv_analysis c
LEFT JOIN job_descriptions j ON c.job_id = j.id
LEFT JOIN interview_details i ON c.id = i.candidate_id
GROUP BY c.id, c.candidate_name, c.email, c.job_title, c.match_score,
         c.status, c.created_at, j.title, j.department, i.interview_stage
ORDER BY c.match_score DESC NULLS LAST, c.created_at DESC;



-- INSERT INTO interview_status (code, label, sort_order) VALUES
-- ('ai_interview', 'AI Interview', 1),
-- ('screening', 'Screening', 2),
-- ('technical', 'Technical Interview', 3),
-- ('hr', 'HR Interview', 4),
-- ('hired', 'Hired', 5),
-- ('rejected', 'Rejected', 6);

-- CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- INSERT INTO admin_roles (username, email, password, position, department) 
-- VALUES 
--     ('Prity Padhy', 'priti.padhy@nexgai.com', crypt('1234', gen_salt('bf', 10)), 'CEO', 'Nexgai'),
--     ('Manikanta Bavirisetti', 'manikanta.bavirisetti@nexgai.com', crypt('1234', gen_salt('bf', 10)), 'Manager', 'IT'),
--     ('Maria Vargese', 'mariya.varghese@nexgai.com', crypt('1234', gen_salt('bf', 10)), 'HR', 'IT'),
--     ('Jigar Patel', 'jigar.patel@nexgai.com', crypt('1234', gen_salt('bf', 10)), 'Team Lead', 'IT'),
--     ('Jay Kamdar', 'jay.kamdar@nexgai.com', crypt('1234', gen_salt('bf', 10)), 'Senior Developer', 'IT');


-- INSERT INTO interview_questions
-- (role, job_id, question_type, question, options, correct_answer)
-- VALUES
-- (
--   'AI Engineer',
--   'b864299b-5c4b-4a52-9c37-744cb1aaeae5',
--   'technical',
--   'What is the main advantage of Transformer models over RNNs in NLP tasks?',
--   '[
--     "They require less training data",
--     "They support parallel processing and handle long-range dependencies",
--     "They do not require labeled data",
--     "They work only for short text sequences"
--   ]',
--   'They support parallel processing and handle long-range dependencies'
-- );

-- INSERT INTO interview_questions
-- (role, job_id, question_type, question, options, correct_answer)
-- VALUES
-- (
--   'AI Engineer',
--   'b864299b-5c4b-4a52-9c37-744cb1aaeae5',
--   'logical',
--   'If a model performs well on training data but poorly on test data, what is the most likely issue?',
--   '[
--     "Underfitting",
--     "Overfitting",
--     "Data normalization",
--     "Feature scaling"
--   ]',
--   'Overfitting'
-- );

-- INSERT INTO interview_questions
-- (role, job_id, question_type, question, options, correct_answer)
-- VALUES
-- (
--   'Data Engineer',
--   'cc3b535f-343f-404c-a8c7-fe5e6e78b858',
--   'technical',
--   'What is the primary purpose of a data pipeline?',
--   '[
--     "Train machine learning models",
--     "Visualize dashboards",
--     "Ingest, transform, and move data reliably",
--     "Store data permanently"
--   ]',
--   'Ingest, transform, and move data reliably'
-- );



INSERT INTO interview_questions
(role, job_id, question_type, question, options, correct_answer)
VALUES
(
  'Data Engineer',
  'ae4d2144-2840-499c-9a26-9c98e439486b',
  'technical',
  'What is the primary purpose of a data pipeline?',
  '[
    "Train machine learning models",
    "Visualize dashboards",
    "Ingest, transform, and move data reliably",
    "Store data permanently"
  ]',
  'Ingest, transform, and move data reliably'
);
