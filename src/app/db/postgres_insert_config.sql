
-- INSERT INTO interview_status (code, label, sort_order) VALUES
-- ('ai_interview', 'AI Interview', 1),
-- ('screening', 'Screening', 2),
-- ('technical', 'Technical Interview', 3),
-- ('hr', 'HR Interview', 4),
-- ('hired', 'Hired', 5),
-- ('rejected', 'Rejected', 6);

-- INSERT INTO admin_roles (username, email, password, position, department) 
-- VALUES 
--     ('Prity Padhy', 'priti.padhy@nexgai.com', crypt('1234', gen_salt('bf', 10)), 'CEO', 'Nexgai'),
--     ('Manikanta Bavirisetti', 'manikanta.bavirisetti@nexgai.com', crypt('1234', gen_salt('bf', 10)), 'Manager', 'IT'),
--     ('Maria Vargese', 'mariya.varghese@nexgai.com', crypt('1234', gen_salt('bf', 10)), 'HR', 'IT'),
--     ('Jigar Patel', 'jigar.patel@nexgai.com', crypt('1234', gen_salt('bf', 10)), 'Team Lead', 'IT'),
--     ('Jay Kamdar', 'jay.kamdar@nexgai.com', crypt('1234', gen_salt('bf', 10)), 'Senior Developer', 'IT');
--     ('Saurin Shah', 'saurin.shah@nexgai.com', crypt('1234', gen_salt('bf', 10)), 'Senior Developer', 'IT');


INSERT INTO interview_questions
(role, job_id, question_type, question, options, correct_answer)
VALUES
(
  'AI Engineer',
  '5277aa11-9993-4e86-b8f5-3d65f2a33bde',
  'technical',
  'What is the main advantage of Transformer models over RNNs in NLP tasks?',
  '[
    "They require less training data",
    "They support parallel processing and handle long-range dependencies",
    "They do not require labeled data",
    "They work only for short text sequences"
  ]',
  'They support parallel processing and handle long-range dependencies'
);

INSERT INTO interview_questions
(role, job_id, question_type, question, options, correct_answer)
VALUES
(
  'AI Engineer',
  '5277aa11-9993-4e86-b8f5-3d65f2a33bde',
  'logical',
  'If a model performs well on training data but poorly on test data, what is the most likely issue?',
  '[
    "Underfitting",
    "Overfitting",
    "Data normalization",
    "Feature scaling"
  ]',
  'Overfitting'
);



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
