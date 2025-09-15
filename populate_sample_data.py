#!/usr/bin/env python3

import os
import sys
import hashlib
import logging
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Any

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config.database_config import initialize_database, get_database_session
from models import (
    User, Resume, JobDescription, ExtractedSkill, JobRequirement, 
    RankingResult, SkillDictionary, ProcessingLog, create_all_tables
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def hash_password(password: str) -> str:

    return hashlib.sha256(password.encode()).hexdigest()

def create_sample_users(session) -> Dict[str, List[int]]:

    logger.info("Creating sample users...")

    recruiters_data = [
        {
            'username': 'recruiter_tech',
            'email': 'recruiter.tech@company.com',
            'password': 'password123',
            'full_name': 'Sarah Johnson',
            'role': 'recruiter',
            'company': 'TechCorp Solutions'
        },
        {
            'username': 'recruiter_finance',
            'email': 'recruiter.finance@financegroup.com',
            'password': 'password123',
            'full_name': 'Michael Chen',
            'role': 'recruiter',
            'company': 'Finance Group Ltd'
        },
        {
            'username': 'recruiter_startup',
            'email': 'hr@innovativestartup.com',
            'password': 'password123',
            'full_name': 'Emma Rodriguez',
            'role': 'recruiter',
            'company': 'Innovative Startup Inc'
        }
    ]

    applicants_data = [
        {
            'username': 'john_developer',
            'email': 'john.smith@email.com',
            'password': 'password123',
            'full_name': 'John Smith',
            'role': 'applicant'
        },
        {
            'username': 'alice_datascientist',
            'email': 'alice.wong@email.com',
            'password': 'password123',
            'full_name': 'Alice Wong',
            'role': 'applicant'
        },
        {
            'username': 'bob_designer',
            'email': 'bob.johnson@email.com',
            'password': 'password123',
            'full_name': 'Bob Johnson',
            'role': 'applicant'
        },
        {
            'username': 'maria_analyst',
            'email': 'maria.garcia@email.com',
            'password': 'password123',
            'full_name': 'Maria Garcia',
            'role': 'applicant'
        },
        {
            'username': 'david_manager',
            'email': 'david.lee@email.com',
            'password': 'password123',
            'full_name': 'David Lee',
            'role': 'applicant'
        }
    ]

    recruiter_ids = []
    applicant_ids = []

    for recruiter_data in recruiters_data:

        existing_user = session.query(User).filter(
            (User.username == recruiter_data['username']) | 
            (User.email == recruiter_data['email'])
        ).first()

        if not existing_user:
            user = User(
                username=recruiter_data['username'],
                email=recruiter_data['email'],
                hashed_password=hash_password(recruiter_data['password']),
                role=recruiter_data['role'],
                created_at=datetime.now(timezone.utc)
            )
            session.add(user)
            session.flush()
            recruiter_ids.append(user.id)
            logger.info(f"Created recruiter: {recruiter_data['username']}")
        else:
            recruiter_ids.append(existing_user.id)
            logger.info(f"Recruiter already exists: {recruiter_data['username']}")

    for applicant_data in applicants_data:

        existing_user = session.query(User).filter(
            (User.username == applicant_data['username']) | 
            (User.email == applicant_data['email'])
        ).first()

        if not existing_user:
            user = User(
                username=applicant_data['username'],
                email=applicant_data['email'],
                hashed_password=hash_password(applicant_data['password']),
                role=applicant_data['role'],
                created_at=datetime.now(timezone.utc)
            )
            session.add(user)
            session.flush()
            applicant_ids.append(user.id)
            logger.info(f"Created applicant: {applicant_data['username']}")
        else:
            applicant_ids.append(existing_user.id)
            logger.info(f"Applicant already exists: {applicant_data['username']}")

    session.commit()
    return {'recruiters': recruiter_ids, 'applicants': applicant_ids}

def create_skill_dictionary(session) -> List[int]:

    logger.info("Creating skill dictionary...")

    skills_data = [

        {'skill_name': 'Python', 'category': 'Programming Language', 'synonyms': 'python,py'},
        {'skill_name': 'JavaScript', 'category': 'Programming Language', 'synonyms': 'javascript,js,node.js,nodejs'},
        {'skill_name': 'Java', 'category': 'Programming Language', 'synonyms': 'java'},
        {'skill_name': 'C++', 'category': 'Programming Language', 'synonyms': 'c++,cpp,c plus plus'},
        {'skill_name': 'C#', 'category': 'Programming Language', 'synonyms': 'c#,csharp,c sharp'},
        {'skill_name': 'PHP', 'category': 'Programming Language', 'synonyms': 'php'},
        {'skill_name': 'Ruby', 'category': 'Programming Language', 'synonyms': 'ruby,ruby on rails,rails'},
        {'skill_name': 'Go', 'category': 'Programming Language', 'synonyms': 'go,golang'},
        {'skill_name': 'Rust', 'category': 'Programming Language', 'synonyms': 'rust'},
        {'skill_name': 'Swift', 'category': 'Programming Language', 'synonyms': 'swift'},

        {'skill_name': 'React', 'category': 'Framework', 'synonyms': 'react,reactjs,react.js'},
        {'skill_name': 'Angular', 'category': 'Framework', 'synonyms': 'angular,angularjs'},
        {'skill_name': 'Vue.js', 'category': 'Framework', 'synonyms': 'vue,vuejs,vue.js'},
        {'skill_name': 'Django', 'category': 'Framework', 'synonyms': 'django'},
        {'skill_name': 'Flask', 'category': 'Framework', 'synonyms': 'flask'},
        {'skill_name': 'Spring Boot', 'category': 'Framework', 'synonyms': 'spring boot,spring,springboot'},
        {'skill_name': 'Express.js', 'category': 'Framework', 'synonyms': 'express,expressjs,express.js'},
        {'skill_name': 'TensorFlow', 'category': 'Machine Learning', 'synonyms': 'tensorflow,tf'},
        {'skill_name': 'PyTorch', 'category': 'Machine Learning', 'synonyms': 'pytorch,torch'},
        {'skill_name': 'Scikit-learn', 'category': 'Machine Learning', 'synonyms': 'scikit-learn,sklearn,scikit learn'},

        {'skill_name': 'MySQL', 'category': 'Database', 'synonyms': 'mysql'},
        {'skill_name': 'PostgreSQL', 'category': 'Database', 'synonyms': 'postgresql,postgres'},
        {'skill_name': 'MongoDB', 'category': 'Database', 'synonyms': 'mongodb,mongo'},
        {'skill_name': 'Redis', 'category': 'Database', 'synonyms': 'redis'},
        {'skill_name': 'SQLite', 'category': 'Database', 'synonyms': 'sqlite'},
        {'skill_name': 'Oracle', 'category': 'Database', 'synonyms': 'oracle,oracle db'},

        {'skill_name': 'AWS', 'category': 'Cloud Platform', 'synonyms': 'aws,amazon web services'},
        {'skill_name': 'Azure', 'category': 'Cloud Platform', 'synonyms': 'azure,microsoft azure'},
        {'skill_name': 'Google Cloud', 'category': 'Cloud Platform', 'synonyms': 'google cloud,gcp,google cloud platform'},
        {'skill_name': 'Docker', 'category': 'DevOps', 'synonyms': 'docker,containerization'},
        {'skill_name': 'Kubernetes', 'category': 'DevOps', 'synonyms': 'kubernetes,k8s'},
        {'skill_name': 'Jenkins', 'category': 'DevOps', 'synonyms': 'jenkins,ci/cd'},
        {'skill_name': 'Git', 'category': 'Version Control', 'synonyms': 'git,github,gitlab'},

        {'skill_name': 'Pandas', 'category': 'Data Science', 'synonyms': 'pandas'},
        {'skill_name': 'NumPy', 'category': 'Data Science', 'synonyms': 'numpy'},
        {'skill_name': 'Matplotlib', 'category': 'Data Visualization', 'synonyms': 'matplotlib'},
        {'skill_name': 'Seaborn', 'category': 'Data Visualization', 'synonyms': 'seaborn'},
        {'skill_name': 'Tableau', 'category': 'Data Visualization', 'synonyms': 'tableau'},
        {'skill_name': 'Power BI', 'category': 'Data Visualization', 'synonyms': 'power bi,powerbi'},
        {'skill_name': 'SQL', 'category': 'Database', 'synonyms': 'sql,structured query language'},

        {'skill_name': 'Project Management', 'category': 'Soft Skill', 'synonyms': 'project management,pm'},
        {'skill_name': 'Leadership', 'category': 'Soft Skill', 'synonyms': 'leadership,team lead'},
        {'skill_name': 'Communication', 'category': 'Soft Skill', 'synonyms': 'communication,verbal communication'},
        {'skill_name': 'Problem Solving', 'category': 'Soft Skill', 'synonyms': 'problem solving,analytical thinking'},
        {'skill_name': 'Agile', 'category': 'Methodology', 'synonyms': 'agile,scrum,kanban'},
    ]

    skill_ids = []

    for skill_data in skills_data:

        existing_skill = session.query(SkillDictionary).filter(
            SkillDictionary.skill_name == skill_data['skill_name']
        ).first()

        if not existing_skill:
            skill = SkillDictionary(
                skill_name=skill_data['skill_name'],
                synonyms=skill_data['synonyms']
            )
            session.add(skill)
            session.flush()
            skill_ids.append(skill.id)
            logger.info(f"Created skill: {skill_data['skill_name']}")
        else:
            skill_ids.append(existing_skill.id)

    session.commit()
    return skill_ids

def create_sample_jobs(session, recruiter_ids: List[int]) -> List[int]:

    logger.info("Creating sample job descriptions...")

    jobs_data = [
        {
            'title': 'Senior Python Developer',
            'description': '''We are looking for a Senior Python Developer to join our dynamic team. 

Responsibilities:
            - Develop and maintain Python applications using Django and Flask
            - Work with databases (PostgreSQL, MongoDB)
            - Implement RESTful APIs and microservices
            - Collaborate with cross-functional teams using Agile methodology
            - Write clean, maintainable, and well-documented code
            - Participate in code reviews and technical discussions

Requirements:
            - 5+ years of experience in Python development
            - Strong knowledge of Django and Flask frameworks
            - Experience with PostgreSQL and MongoDB
            - Proficiency in Git version control
            - Experience with AWS cloud services
            - Knowledge of Docker and containerization
            - Strong problem-solving and communication skills
            - Bachelor's degree in Computer Science or related field''',
            'requirements': ['Python', 'Django', 'Flask', 'PostgreSQL', 'MongoDB', 'Git', 'AWS', 'Docker', 'Problem Solving', 'Communication']
        },
        {
            'title': 'Data Scientist',
            'description': '''Join our data science team to drive insights and innovation through advanced analytics.

Responsibilities:
            - Develop machine learning models using Python and R
            - Analyze large datasets using Pandas, NumPy, and SQL
            - Create data visualizations using Matplotlib, Seaborn, and Tableau
            - Deploy models using TensorFlow and PyTorch
            - Collaborate with business stakeholders to understand requirements
            - Present findings to technical and non-technical audiences

Requirements:
            - 3+ years of experience in data science or analytics
            - Strong proficiency in Python and SQL
            - Experience with machine learning libraries (Scikit-learn, TensorFlow, PyTorch)
            - Knowledge of statistical analysis and data visualization
            - Experience with cloud platforms (AWS, Azure, or Google Cloud)
            - Strong analytical and problem-solving skills
            - Master's degree in Data Science, Statistics, or related field preferred''',
            'requirements': ['Python', 'SQL', 'Pandas', 'NumPy', 'Matplotlib', 'Seaborn', 'Tableau', 'TensorFlow', 'PyTorch', 'Scikit-learn', 'AWS', 'Problem Solving']
        },
        {
            'title': 'Full Stack JavaScript Developer',
            'description': '''We are seeking a talented Full Stack Developer to build modern web applications.

Responsibilities:
            - Develop frontend applications using React and Vue.js
            - Build backend services using Node.js and Express.js
            - Work with databases (MySQL, MongoDB)
            - Implement responsive web design
            - Participate in Agile development processes
            - Ensure code quality through testing and code reviews

Requirements:
            - 4+ years of JavaScript development experience
            - Proficiency in React and Vue.js
            - Experience with Node.js and Express.js
            - Knowledge of MySQL and MongoDB
            - Understanding of RESTful API design
            - Experience with Git version control
            - Knowledge of cloud deployment (AWS or Azure)
            - Strong communication and teamwork skills''',
            'requirements': ['JavaScript', 'React', 'Vue.js', 'Node.js', 'Express.js', 'MySQL', 'MongoDB', 'Git', 'AWS', 'Communication']
        },
        {
            'title': 'DevOps Engineer',
            'description': '''Looking for a DevOps Engineer to streamline our development and deployment processes.

Responsibilities:
            - Design and maintain CI/CD pipelines using Jenkins
            - Manage containerized applications with Docker and Kubernetes
            - Monitor and optimize cloud infrastructure on AWS
            - Implement infrastructure as code
            - Ensure system security and compliance
            - Collaborate with development teams for smooth deployments

Requirements:
            - 3+ years of DevOps or system administration experience
            - Strong knowledge of Docker and Kubernetes
            - Experience with Jenkins and CI/CD pipelines
            - Proficiency in AWS cloud services
            - Knowledge of infrastructure automation tools
            - Experience with monitoring and logging tools
            - Strong problem-solving and leadership skills''',
            'requirements': ['Docker', 'Kubernetes', 'Jenkins', 'AWS', 'Git', 'Problem Solving', 'Leadership']
        },
        {
            'title': 'UI/UX Designer & Frontend Developer',
            'description': '''Creative UI/UX Designer with frontend development skills to create amazing user experiences.

Responsibilities:
            - Design user interfaces and user experiences
            - Develop frontend applications using React and Angular
            - Create responsive and accessible web designs
            - Collaborate with product managers and developers
            - Conduct user research and usability testing
            - Maintain design systems and style guides

Requirements:
            - 3+ years of UI/UX design experience
            - Proficiency in React and Angular
            - Strong knowledge of HTML, CSS, and JavaScript
            - Experience with design tools (Figma, Sketch, Adobe Creative Suite)
            - Understanding of user-centered design principles
            - Portfolio demonstrating design and development skills
            - Excellent communication and collaboration skills''',
            'requirements': ['React', 'Angular', 'JavaScript', 'Communication', 'Problem Solving']
        }
    ]

    job_ids = []

    for i, job_data in enumerate(jobs_data):
        recruiter_id = recruiter_ids[i % len(recruiter_ids)]

        existing_job = session.query(JobDescription).filter(
            JobDescription.title == job_data['title']
        ).first()

        if not existing_job:
            job = JobDescription(
                title=job_data['title'],
                full_text=job_data['description'],
                recruiter_id=recruiter_id,
                created_at=datetime.now(timezone.utc)
            )
            session.add(job)
            session.flush()

            for requirement in job_data['requirements']:
                job_req = JobRequirement(
                    job_id=job.id,
                    entity_type='SKILL',
                    entity_value=requirement
                )
                session.add(job_req)

            job_ids.append(job.id)
            logger.info(f"Created job: {job_data['title']}")
        else:
            job_ids.append(existing_job.id)

    session.commit()
    return job_ids

def create_sample_resumes(session, applicant_ids: List[int]) -> List[int]:

    logger.info("Creating sample resumes...")

    resumes_data = [
        {
            'filename': 'john_smith_resume.pdf',
            'applicant_id': 0,
            'extracted_text': '''John Smith
Senior Software Developer

EXPERIENCE:
Senior Python Developer at TechCorp (2020-2024)
- Developed web applications using Django and Flask frameworks
- Worked with PostgreSQL and MongoDB databases
- Implemented RESTful APIs and microservices architecture
- Used Docker for containerization and AWS for cloud deployment
- Collaborated with teams using Git version control and Agile methodology

Software Developer at StartupXYZ (2018-2020)
- Built frontend applications using React and JavaScript
- Integrated with backend services and databases
- Participated in code reviews and technical discussions

EDUCATION:
Bachelor of Science in Computer Science
University of Technology (2014-2018)

SKILLS:
Python, Django, Flask, JavaScript, React, PostgreSQL, MongoDB, Git, Docker, AWS, Problem Solving, Communication''',
            'skills': ['Python', 'Django', 'Flask', 'JavaScript', 'React', 'PostgreSQL', 'MongoDB', 'Git', 'Docker', 'AWS', 'Problem Solving', 'Communication']
        },
        {
            'filename': 'alice_wong_resume.pdf',
            'applicant_id': 1,
            'extracted_text': '''Alice Wong
Data Scientist

EXPERIENCE:
Senior Data Scientist at DataCorp (2021-2024)
- Developed machine learning models using Python, TensorFlow, and PyTorch
- Analyzed large datasets using Pandas, NumPy, and SQL
- Created data visualizations using Matplotlib, Seaborn, and Tableau
- Deployed models on AWS cloud platform
- Collaborated with business stakeholders and presented findings

Data Analyst at Analytics Inc (2019-2021)
- Performed statistical analysis and data mining
- Built dashboards and reports using Tableau and Power BI
- Worked with various databases and data sources

EDUCATION:
Master of Science in Data Science
Data Science Institute (2017-2019)

Bachelor of Science in Statistics
State University (2013-2017)

SKILLS:
Python, SQL, Pandas, NumPy, Matplotlib, Seaborn, Tableau, Power BI, TensorFlow, PyTorch, Scikit-learn, AWS, Problem Solving''',
            'skills': ['Python', 'SQL', 'Pandas', 'NumPy', 'Matplotlib', 'Seaborn', 'Tableau', 'Power BI', 'TensorFlow', 'PyTorch', 'Scikit-learn', 'AWS', 'Problem Solving']
        },
        {
            'filename': 'bob_johnson_resume.pdf',
            'applicant_id': 2,
            'extracted_text': '''Bob Johnson
UI/UX Designer & Frontend Developer

EXPERIENCE:
Senior UI/UX Designer at DesignStudio (2020-2024)
- Designed user interfaces and experiences for web and mobile applications
- Developed frontend applications using React and Angular
- Created responsive designs and maintained design systems
- Collaborated with product managers and development teams
- Conducted user research and usability testing

Frontend Developer at WebAgency (2018-2020)
- Built interactive web applications using JavaScript, HTML, and CSS
- Worked with various JavaScript frameworks and libraries
- Ensured cross-browser compatibility and responsive design

EDUCATION:
Bachelor of Fine Arts in Graphic Design
Art Institute (2014-2018)

SKILLS:
React, Angular, JavaScript, HTML, CSS, UI/UX Design, Communication, Problem Solving''',
            'skills': ['React', 'Angular', 'JavaScript', 'Communication', 'Problem Solving']
        },
        {
            'filename': 'maria_garcia_resume.pdf',
            'applicant_id': 3,
            'extracted_text': '''Maria Garcia
Business Analyst & Data Specialist

EXPERIENCE:
Senior Business Analyst at FinanceCorp (2021-2024)
- Analyzed business processes and identified improvement opportunities
- Created reports and dashboards using Tableau and Power BI
- Worked with SQL databases to extract and analyze data
- Led project management initiatives using Agile methodology
- Collaborated with stakeholders across different departments

Data Analyst at ConsultingFirm (2019-2021)
- Performed data analysis and statistical modeling
- Created visualizations and presented findings to management
- Worked with various data sources and databases

EDUCATION:
Master of Business Administration
Business School (2017-2019)

Bachelor of Science in Economics
State University (2013-2017)

SKILLS:
SQL, Tableau, Power BI, Project Management, Leadership, Communication, Problem Solving, Agile''',
            'skills': ['SQL', 'Tableau', 'Power BI', 'Project Management', 'Leadership', 'Communication', 'Problem Solving', 'Agile']
        },
        {
            'filename': 'david_lee_resume.pdf',
            'applicant_id': 4,
            'extracted_text': '''David Lee
DevOps Engineer & System Administrator

EXPERIENCE:
DevOps Engineer at CloudTech (2020-2024)
- Designed and maintained CI/CD pipelines using Jenkins
- Managed containerized applications with Docker and Kubernetes
- Optimized cloud infrastructure on AWS and Azure
- Implemented infrastructure as code and automation
- Ensured system security, monitoring, and compliance

System Administrator at ITServices (2018-2020)
- Managed Linux servers and network infrastructure
- Implemented backup and disaster recovery solutions
- Provided technical support and troubleshooting

EDUCATION:
Bachelor of Science in Information Technology
Tech University (2014-2018)

SKILLS:
Docker, Kubernetes, Jenkins, AWS, Azure, Git, Linux, Problem Solving, Leadership''',
            'skills': ['Docker', 'Kubernetes', 'Jenkins', 'AWS', 'Azure', 'Git', 'Problem Solving', 'Leadership']
        }
    ]

    resume_ids = []

    for resume_data in resumes_data:
        applicant_id = applicant_ids[resume_data['applicant_id']]

        existing_resume = session.query(Resume).filter(
            Resume.filename == resume_data['filename']
        ).first()

        if not existing_resume:
            resume = Resume(
                filename=resume_data['filename'],
                file_path=f"/sample_resumes/{resume_data['filename']}",
                applicant_id=applicant_id,
                extracted_text=resume_data['extracted_text']
            )
            session.add(resume)
            session.flush()

            for skill_name in resume_data['skills']:
                extracted_skill = ExtractedSkill(
                    resume_id=resume.id,
                    skill_name=skill_name,
                    confidence_score=0.9,
                    extraction_method='sample_data_creation'
                )
                session.add(extracted_skill)

            resume_ids.append(resume.id)
            logger.info(f"Created resume: {resume_data['filename']}")
        else:
            resume_ids.append(existing_resume.id)

    session.commit()
    return resume_ids

def create_processing_logs(session, resume_ids: List[int]):

    logger.info("Creating processing logs...")

    for resume_id in resume_ids:

        existing_log = session.query(ProcessingLog).filter(
            ProcessingLog.resume_id == resume_id
        ).first()

        if not existing_log:
            log = ProcessingLog(
                resume_id=resume_id,
                process_type='sample_data_creation',
                status='success',
                error_message=None,
                processing_time_ms=2500
            )
            session.add(log)

    session.commit()

def main():

    logger.info("Starting sample data population...")

    db_initialized = initialize_database(echo=False)
    if not db_initialized:
        logger.error("Failed to initialize database connection!")
        return False

    from config.database_config import engine

    create_all_tables(engine)

    session = get_database_session()
    if not session:
        logger.error("Failed to create database session")
        return False

    try:

        user_ids = create_sample_users(session)
        skill_ids = create_skill_dictionary(session)
        job_ids = create_sample_jobs(session, user_ids['recruiters'])
        resume_ids = create_sample_resumes(session, user_ids['applicants'])
        create_processing_logs(session, resume_ids)

        logger.info("Sample data population completed successfully!")
        logger.info(f"Created:")
        logger.info(f"  - {len(user_ids['recruiters'])} recruiters")
        logger.info(f"  - {len(user_ids['applicants'])} applicants")
        logger.info(f"  - {len(skill_ids)} skills")
        logger.info(f"  - {len(job_ids)} job descriptions")
        logger.info(f"  - {len(resume_ids)} resumes")

        print("\n=== SAMPLE DATA CREATED SUCCESSFULLY ===")
        print("\nSample Login Credentials:")
        print("\nRecruiters:")
        print("  Username: recruiter_tech, Password: password123")
        print("  Username: recruiter_finance, Password: password123")
        print("  Username: recruiter_startup, Password: password123")
        print("\nApplicants:")
        print("  Username: john_developer, Password: password123")
        print("  Username: alice_datascientist, Password: password123")
        print("  Username: bob_designer, Password: password123")
        print("  Username: maria_analyst, Password: password123")
        print("  Username: david_manager, Password: password123")
        print("\nYou can now:")
        print("1. Start the application: python3 app.py")
        print("2. Login with any of the above credentials")
        print("3. Test the ranking functionality")
        print("4. Run tests: python3 test_end_to_end.py")

        return True

    except Exception as e:
        logger.error(f"Error populating sample data: {str(e)}")
        session.rollback()
        return False

    finally:
        session.close()

if __name__ == '__main__':
    success = main()
    if not success:
        sys.exit(1)