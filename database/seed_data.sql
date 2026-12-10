-- ===================================================================
-- PLACIFY: Seed Data for Skills, Internships, Aptitude & HR Questions
-- ===================================================================

USE `placify_db`;

-- 1. Seed Skills (Technical & Soft)
INSERT INTO `skills` (`name`, `category`, `description`) VALUES
('Python', 'technical', 'High-level programming language for web, data science, and automation'),
('Java', 'technical', 'Object-oriented programming language widely used in enterprise software'),
('C++', 'technical', 'High-performance programming language for systems and competitive programming'),
('JavaScript', 'technical', 'Core language of modern web development (ES6+)'),
('React.js', 'technical', 'Frontend library for building dynamic user interfaces'),
('Node.js', 'technical', 'JavaScript runtime environment for backend development'),
('SQL & Relational Databases', 'technical', 'Querying and designing relational databases like MariaDB and PostgreSQL'),
('Data Structures & Algorithms', 'technical', 'Foundational concepts for problem solving and technical interviews'),
('HTML5 & CSS3', 'technical', 'Responsive web page markup and styling'),
('Git & GitHub', 'technical', 'Version control and collaborative software development'),
('Machine Learning', 'technical', 'Building predictive models and statistical analysis'),
('Docker & DevOps', 'technical', 'Containerization and CI/CD deployment pipelines'),
('Cloud Computing (AWS/GCP)', 'technical', 'Cloud infrastructure, serverless and storage services'),
('Communication Skills', 'soft', 'Articulating ideas clearly and active listening'),
('Teamwork & Collaboration', 'soft', 'Working effectively across multidisciplinary teams'),
('Problem Solving', 'soft', 'Analytical thinking and breaking down complex problems'),
('Time Management', 'soft', 'Prioritizing tasks and meeting project deadlines'),
('Adaptability', 'soft', 'Thriving in evolving environments and learning new tools quickly'),
('Critical Thinking', 'soft', 'Evaluating evidence and making reasoned judgments')
ON DUPLICATE KEY UPDATE `description` = VALUES(`description`);

-- 2. Seed Sample Internships
INSERT INTO `internships` 
(`company_name`, `title`, `job_role`, `description`, `requirements`, `required_skills`, `eligibility_criteria`, `stipend`, `location`, `location_type`, `application_deadline`, `openings`, `status`)
VALUES
(
  'Google', 
  'Software Engineering Intern - 2026', 
  'Software Engineer', 
  'Join Google engineering team to design, test, deploy and maintain software solutions that impact billions of global users. You will work on real engineering systems under expert mentorship.',
  'Proficiency in Python, Java, or C++; solid understanding of Data Structures and Algorithms; passion for building scalable software systems.',
  'Python, Data Structures & Algorithms, Git & GitHub',
  'Enrolled in Bachelor or Master degree in Computer Science or related engineering field graduating in 2026/2027. Minimum 7.5 CGPA.',
  '₹65,000 / month',
  'Bangalore / Hyderabad',
  'Hybrid',
  DATE_ADD(CURRENT_DATE, INTERVAL 45 DAY),
  15,
  'Open'
),
(
  'Microsoft', 
  'Cloud & DevOps Solutions Intern', 
  'DevOps Engineer', 
  'Help build next-generation enterprise infrastructure on Azure. Automate continuous integration, monitoring, and deployments for mission-critical cloud services.',
  'Hands-on experience with Linux, Git, Docker, and scripting languages (Python/Bash). Familiarity with cloud concepts.',
  'Python, Docker & DevOps, Cloud Computing (AWS/GCP)',
  'Students from B.E./B.Tech/MCA with strong foundation in operating systems and networking. Minimum 7.0 CGPA.',
  '₹55,000 / month',
  'Hyderabad',
  'On-site',
  DATE_ADD(CURRENT_DATE, INTERVAL 30 DAY),
  10,
  'Open'
),
(
  'Amazon', 
  'Frontend Developer Intern', 
  'Frontend Developer', 
  'Collaborate with product designers and backend engineers to craft responsive, accessible, high-performance web experiences for Amazon retail and seller portals.',
  'Strong foundation in JavaScript, React.js, HTML5/CSS3, state management, and modern responsive UI design patterns.',
  'JavaScript, React.js, HTML5 & CSS3, Git & GitHub',
  'Final and pre-final year students pursuing Computer Science, IT, or Electronics engineering.',
  '₹50,000 / month',
  'Bangalore',
  'Hybrid',
  DATE_ADD(CURRENT_DATE, INTERVAL 25 DAY),
  8,
  'Open'
),
(
  'Razorpay', 
  'Backend Engineering Intern', 
  'Backend Developer', 
  'Build secure, low-latency financial checkout APIs and transaction pipelines powering India fastest growing payment gateway.',
  'Experience with Python/Node.js, SQL database design, REST APIs, and writing clean, testable code.',
  'Python, SQL & Relational Databases, Node.js',
  'Open to all engineering branches with strong problem-solving skills.',
  '₹40,000 / month',
  'Bangalore',
  'Remote',
  DATE_ADD(CURRENT_DATE, INTERVAL 20 DAY),
  12,
  'Open'
),
(
  'Infosys', 
  'Systems Associate Intern', 
  'Full Stack Developer', 
  'Participate in building enterprise modernization applications, cloud migrations, and full-stack web solutions for global banking and retail clients.',
  'Knowledge of Python or Java, HTML/CSS, SQL queries, and basic software engineering lifecycle.',
  'Java, Python, SQL & Relational Databases, Communication Skills',
  'Graduating batches of 2025/2026 with minimum 60% throughout academics.',
  '₹25,000 / month',
  'Pune / Mysore',
  'On-site',
  DATE_ADD(CURRENT_DATE, INTERVAL 60 DAY),
  25,
  'Open'
);

-- 3. Seed Aptitude Questions
-- Quantitative Aptitude
INSERT INTO `aptitude_questions` (`category`, `question_text`, `option_a`, `option_b`, `option_c`, `option_d`, `correct_option`, `explanation`, `difficulty`) VALUES
(
  'Quantitative Aptitude',
  'A can complete a piece of work in 12 days and B can complete the same work in 18 days. If they work together, in how many days will the work be completed?',
  '7.2 days', '6.5 days', '8.0 days', '5.4 days',
  'A',
  '1 day work of A = 1/12. 1 day work of B = 1/18. Together in 1 day = 1/12 + 1/18 = (3+2)/36 = 5/36. Therefore, total time = 36/5 = 7.2 days.',
  'Easy'
),
(
  'Quantitative Aptitude',
  'A train 240 m long passes a pole in 24 seconds. How long will it take to pass a platform 650 m long?',
  '65 seconds', '89 seconds', '100 seconds', '75 seconds',
  'B',
  'Speed of train = 240 / 24 = 10 m/s. Total distance to cross platform = 240 + 650 = 890 m. Time = 890 / 10 = 89 seconds.',
  'Medium'
),
(
  'Quantitative Aptitude',
  'If 20% of a number is added to another number, the second number increases by 50%. What is the ratio between the first and the second number?',
  '3:2', '2:5', '5:2', '4:3',
  'C',
  'Let numbers be x and y. y + 0.20x = y + 0.50y => 0.20x = 0.50y => x/y = 50/20 = 5/2. Ratio is 5:2.',
  'Medium'
),
(
  'Quantitative Aptitude',
  'A shopkeeper sells an article at a profit of 15%. If he had bought it at 10% less and sold it for ₹4 less, he would have gained 25%. What is the cost price?',
  '₹140', '₹160', '₹180', '₹200',
  'B',
  'Let CP = 100x. SP = 115x. New CP = 90x. New SP = 90x * 1.25 = 112.5x. Difference: 115x - 112.5x = 2.5x = 4 => x = 4 / 2.5 = 1.6. CP = 100 * 1.6 = ₹160.',
  'Hard'
),
(
  'Quantitative Aptitude',
  'Two cards are drawn from a well-shuffled pack of 52 cards. What is the probability that both are Kings?',
  '1/221', '1/169', '1/26', '2/51',
  'A',
  'Total ways = 52C2 = (52*51)/2 = 1326. Favorable ways = 4C2 = 6. Probability = 6 / 1326 = 1 / 221.',
  'Medium'
);

-- Logical Reasoning
INSERT INTO `aptitude_questions` (`category`, `question_text`, `option_a`, `option_b`, `option_c`, `option_d`, `correct_option`, `explanation`, `difficulty`) VALUES
(
  'Logical Reasoning',
  'Look at this series: 2, 6, 12, 20, 30, ... What number should come next?',
  '40', '42', '44', '48',
  'B',
  'The differences are consecutive even integers: 6-2=4, 12-6=6, 20-12=8, 30-20=10. Next difference is 12, so 30 + 12 = 42. Alternatively, n*(n+1): 1*2, 2*3, 3*4, 4*5, 5*6, 6*7=42.',
  'Easy'
),
(
  'Logical Reasoning',
  'Pointing to a photograph, a woman says, "He is the only son of my mother only daughter." How is the woman related to the boy in the photo?',
  'Aunt', 'Sister', 'Mother', 'Grandmother',
  'C',
  'The woman mother only daughter is the woman herself. So the boy is her only son. Therefore, the woman is his mother.',
  'Easy'
),
(
  'Logical Reasoning',
  'Statements: 1. All engineers are innovators. 2. Some innovators are leaders. Conclusions: I. Some engineers are leaders. II. All innovators are engineers.',
  'Only I follows', 'Only II follows', 'Neither I nor II follows', 'Both I and II follow',
  'C',
  'Since the middle term "innovators" is not distributed in both premises, no definite conclusion linking engineers and leaders can be drawn. Neither follows.',
  'Medium'
),
(
  'Logical Reasoning',
  'In a certain code language, "SYSTEM" is written as "SYSMET" and "NEARER" is written as "AENRER". How will "FRACTION" be written in that code?',
  'CARFNOIT', 'CARFTION', 'ARFCNOIT', 'FRACNOIT',
  'A',
  'The first half is reversed (FRAC -> CARF) and the second half is reversed (TION -> NOIT). Result: CARFNOIT.',
  'Medium'
),
(
  'Logical Reasoning',
  'Five friends A, B, C, D, E are sitting around a circular table facing center. B is between A and E. C is to the immediate right of E. Who is to the immediate left of A?',
  'B', 'D', 'C', 'E',
  'B',
  'Clockwise arrangement: A, B, E, C, D. B is between A and E. To the immediate left of A (clockwise) is B.',
  'Hard'
);

-- Verbal Ability
INSERT INTO `aptitude_questions` (`category`, `question_text`, `option_a`, `option_b`, `option_c`, `option_d`, `correct_option`, `explanation`, `difficulty`) VALUES
(
  'Verbal Ability',
  'Select the synonym of the word: "PRAGMATIC"',
  'Theoretical', 'Practical', 'Idealistic', 'Mysterious',
  'B',
  'Pragmatic means dealing with things sensibly and realistically based on practical rather than theoretical considerations.',
  'Easy'
),
(
  'Verbal Ability',
  'Identify the grammatically correct sentence:',
  'Neither the teacher nor the students was present.',
  'Neither the teacher nor the students were present.',
  'Neither the students nor the teacher were present.',
  'Neither the teacher or the students was present.',
  'B',
  'When subjects are connected by "neither...nor", the verb agrees with the subject closer to it ("students" is plural, so "were").',
  'Medium'
),
(
  'Verbal Ability',
  'Fill in the blank: The management decided to _____ the new policy until further feedback was collected.',
  'defer', 'differ', 'deter', 'defy',
  'A',
  '"Defer" means to put off to a later time or postpone.',
  'Easy'
),
(
  'Verbal Ability',
  'What does the idiom "Bite the bullet" mean?',
  'To eat something dangerous',
  'To face a difficult or unpleasant situation with courage',
  'To shoot accidentally',
  'To act recklessly without thinking',
  'B',
  'To "bite the bullet" means to bravely endure a grim, painful or difficult situation that cannot be avoided.',
  'Medium'
),
(
  'Verbal Ability',
  'Choose the antonym of the word: "EPHEMERAL"',
  'Transient', 'Fleeting', 'Permanent', 'Fragile',
  'C',
  'Ephemeral means lasting for a very short time. Its antonym is permanent or eternal.',
  'Medium'
);

-- 4. Seed HR Questions
INSERT INTO `hr_questions` (`question_title`, `category`, `sample_answer`, `answer_tips`) VALUES
(
  'Tell me about yourself.',
  'General / Introduction',
  'I am a final-year Computer Science engineering student with a strong passion for full-stack software development and problem solving. Over the past three years, I have built multiple end-to-end web applications using Python, Flask, and React, including a campus skill management platform. I have solved 250+ algorithmic problems on competitive platforms and completed an internship where I optimized API response times by 35%. I thrive in collaborative team environments and look forward to contributing my technical skills to impactful projects at your organization.',
  'Use the Present-Past-Future formula: 1) What you do now (academics, core strengths), 2) Past achievements & projects that demonstrate value, 3) Why you are excited for this specific role and company.'
),
(
  'What are your greatest strengths and weaknesses?',
  'Self-Awareness',
  'Strength: My greatest strength is rapid problem breakdown and structured execution. When assigned a complex technical task, I systematically decompose it into modular milestones and maintain clean version-controlled code. \nWeakness: Earlier, I tended to hesitate asking for clarification early on, spending extra time attempting to solve ambiguities alone. Recognizing this, I implemented a 30-minute self-troubleshooting rule: if I am blocked after 30 minutes of thorough investigation, I proactively reach out with concise context and specific questions, which significantly improved my team velocity.',
  'Always pair a genuine weakness with an active, measurable mitigation strategy. Never say "I have no weaknesses" or "I am a perfectionist".'
),
(
  'Where do you see yourself in 5 years? (Career Goals)',
  'Career Vision',
  'In the next 2-3 years, my primary goal is to become an exceptional core contributor on high-impact software systems, mastering system design, cloud scalability, and robust software patterns. Over 5 years, I aim to grow into a senior technical lead role where I can architect scalable backend microservices, mentor incoming junior engineers, and drive technical roadmaps aligned with business objectives.',
  'Show ambition grounded in realistic progression. Emphasize continuous skill growth, leadership capacity, and organizational commitment.'
),
(
  'Why should we hire you over other candidates?',
  'Value Proposition',
  'You should hire me because I combine solid computer science fundamentals with proven hands-on delivery. In addition to a consistent 8.5 CGPA, I have built production-grade database-driven applications and demonstrated quick adaptability by mastering modern web frameworks within tight project timelines. Furthermore, I bring strong collaboration and clear communication skills, ensuring I hit the ground running with minimal handholding.',
  'Connect your unique intersection of technical rigor, practical project experience, and interpersonal collaboration directly to the company requirements.'
),
(
  'Describe a challenging project situation and how you handled it (STAR Method).',
  'Behavioral / STAR',
  'Situation: During our final semester capstone project, our third-party authentication API experienced deprecation two weeks before the final presentation.\nTask: As the lead backend engineer, I needed to replace the entire auth subsystem without causing data loss or delay.\nAction: I researched and migrated to a custom tokenized session architecture with MariaDB storage, coordinated API contract updates with my frontend teammate, and wrote automated unit tests covering all edge cases.\nResult: We completed the migration 3 days ahead of the deadline, achieved zero regressions, and scored the highest distinction in our batch.',
  'Follow STAR strictly: Situation (context), Task (your exact role), Action (your specific technical/interpersonal steps), Result (quantifiable positive outcome).'
),
(
  'Tell me about a time you had a disagreement with a team member. How did you resolve it?',
  'Teamwork & Conflict Resolution',
  'While designing a microservice architecture for a hackathon, a teammate strongly preferred MongoDB while I advocated for a relational database like PostgreSQL/MariaDB due to strict ACID requirements for financial transactions. Rather than arguing personal preferences, I suggested we evaluate both against concrete criteria: schema consistency, transaction safety, and query complexity. After benchmarking our transaction payload requirements, we both agreed that a relational schema provided critical data integrity guarantees. We won runner-up in that hackathon.',
  'Focus on professionalism, objective criteria, constructive dialogue, and achieving the best collective outcome without personal friction.'
),
(
  'How do you handle tight deadlines and high stress?',
  'Stress & Adaptability',
  'I manage high-pressure situations through systematic prioritization and calm communication. I start by categorizing pending tasks using the Eisenhower Matrix (urgent vs important), breaking larger deliverables into 1-hour sprints. I also keep stakeholders transparently informed of progress so expectations remain realistic. During our college tech symposium, unexpected hardware glitches occurred an hour before live demos; by staying calm, delegating backup server failovers, and leading the team systematically, we delivered a flawless presentation.',
  'Highlight composure, methodical triage, transparent communication, and resilience under pressure.'
);
