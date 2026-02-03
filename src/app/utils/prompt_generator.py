def create_prompt(content: str, obj: dict) -> str:
    prompt=f"""Extract a ask details below 
                    candidate_name VARCHAR(255) NOT NULL,
                    email VARCHAR(255),
                    phone VARCHAR(50),
                    job_id UUID REFERENCES job_descriptions(id) ON DELETE SET NULL,
                    job_title VARCHAR(255),
                    resume_text TEXT,
                    cv_filepath VARCHAR(500),
                    cv_original_filename VARCHAR(255),

                    -- Extracted information
                    skills JSONB DEFAULT '[]'::jsonb,  -- Array of skills
                    experience_years VARCHAR(50),
                    education TEXT,
                    current_company VARCHAR(255),
                    current_position VARCHAR(255),

                    -- Analysis results
                    match_score DECIMAL(5, 2),  -- 0-100 score
                    analysis_summary TEXT,
                    strengths JSONB DEFAULT '[]'::jsonb,  -- Array of strengths
                    weaknesses JSONB DEFAULT '[]'::jsonb,  -- Array of areas for improvement

                    -- Status tracking
                    status VARCHAR(50) DEFAULT 'new',  -- new, reviewed, shortlisted, rejected, hired
                    reviewer_notes TEXT,
            put all requiredSkills for given technology, and generate preferredSkills for given job title
        from the following content:\n\n{content} and {obj} then return as a JSON object without json````` marks."""
        
    return prompt