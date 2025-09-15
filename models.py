

from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, JSON, Float, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from config.database_config import Base

class User(Base):

    __tablename__ = 'users'

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(255), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    role = Column(String(50), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    resumes = relationship("Resume", back_populates="applicant", cascade="all, delete-orphan")
    job_descriptions = relationship("JobDescription", back_populates="recruiter", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User(id={self.id}, username='{self.username}', role='{self.role}')>"

class Resume(Base):

    __tablename__ = 'resumes'

    id = Column(Integer, primary_key=True, autoincrement=True)
    filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    applicant_id = Column(Integer, ForeignKey('users.id'), nullable=True)
    job_id = Column(Integer, ForeignKey('job_descriptions.id'), nullable=True)
    upload_timestamp = Column(DateTime, default=datetime.utcnow)
    processing_status = Column(String(50), default='pending')
    extracted_text = Column(Text, nullable=True)
    processed_tokens = Column(JSON, nullable=True)

    applicant = relationship("User", back_populates="resumes")
    job = relationship("JobDescription", foreign_keys=[job_id])
    extracted_skills = relationship("ExtractedSkill", back_populates="resume", cascade="all, delete-orphan")
    ranking_results = relationship("RankingResult", back_populates="resume", cascade="all, delete-orphan")
    processing_logs = relationship("ProcessingLog", back_populates="resume", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Resume(id={self.id}, filename='{self.filename}', status='{self.processing_status}')>"

class JobDescription(Base):

    __tablename__ = 'job_descriptions'

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(255), nullable=False)
    full_text = Column(Text, nullable=False)
    recruiter_id = Column(Integer, ForeignKey('users.id'), nullable=True)
    status = Column(String(50), default='active')
    created_at = Column(DateTime, default=datetime.utcnow)

    recruiter = relationship("User", back_populates="job_descriptions")
    job_requirements = relationship("JobRequirement", back_populates="job", cascade="all, delete-orphan")
    ranking_results = relationship("RankingResult", back_populates="job", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<JobDescription(id={self.id}, title='{self.title}', status='{self.status}')>"

class ExtractedSkill(Base):

    __tablename__ = 'extracted_skills'

    id = Column(Integer, primary_key=True, autoincrement=True)
    resume_id = Column(Integer, ForeignKey('resumes.id'), nullable=False)
    skill_id = Column(Integer, ForeignKey('skill_dictionary.id'), nullable=True)
    skill_name = Column(String(255), nullable=False)
    confidence_score = Column(Float, nullable=True, default=0.8)
    extraction_method = Column(String(50), nullable=True)
    proficiency_level = Column(String(50), nullable=True)
    years_experience = Column(Float, nullable=True)
    context_info = Column(Text, nullable=True)

    resume = relationship("Resume", back_populates="extracted_skills")
    skill_dict = relationship("SkillDictionary", foreign_keys=[skill_id])

    def __repr__(self):
        return f"<ExtractedSkill(id={self.id}, skill='{self.skill_name}', confidence={self.confidence_score}, method='{self.extraction_method}')>"

class JobRequirement(Base):

    __tablename__ = 'job_requirements'

    id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(Integer, ForeignKey('job_descriptions.id'), nullable=False)
    entity_type = Column(String(100), nullable=False)
    entity_value = Column(String(255), nullable=False)

    job = relationship("JobDescription", back_populates="job_requirements")

    def __repr__(self):
        return f"<JobRequirement(id={self.id}, type='{self.entity_type}', value='{self.entity_value}')>"

class RankingResult(Base):

    __tablename__ = 'ranking_results'

    id = Column(Integer, primary_key=True, autoincrement=True)
    resume_id = Column(Integer, ForeignKey('resumes.id'), nullable=False)
    job_id = Column(Integer, ForeignKey('job_descriptions.id'), nullable=False)
    overall_score = Column(Float, nullable=False)
    score_breakdown = Column(JSON, nullable=True)
    rank = Column(Integer, nullable=True)
    is_shortlisted = Column(Boolean, default=False)
    ranked_at = Column(DateTime, default=datetime.utcnow)
    algorithm_version = Column(String(20), nullable=True)

    resume = relationship("Resume", back_populates="ranking_results")
    job = relationship("JobDescription", back_populates="ranking_results")

    def __repr__(self):
        return f"<RankingResult(id={self.id}, score={self.overall_score}, rank={self.rank})>"

class SkillDictionary(Base):

    __tablename__ = 'skill_dictionary'

    id = Column(Integer, primary_key=True, autoincrement=True)
    skill_name = Column(String(255), unique=True, nullable=False)
    synonyms = Column(JSON, nullable=True)
    weight = Column(Float, default=1.0)

    def __repr__(self):
        return f"<SkillDictionary(id={self.id}, skill='{self.skill_name}', weight={self.weight})>"

class ProcessingLog(Base):

    __tablename__ = 'processing_logs'

    id = Column(Integer, primary_key=True, autoincrement=True)
    resume_id = Column(Integer, ForeignKey('resumes.id'), nullable=True)
    process_type = Column(String(50), nullable=False)
    status = Column(String(20), nullable=False)
    processing_time_ms = Column(Integer, nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    resume = relationship("Resume", back_populates="processing_logs")

    def __repr__(self):
        return f"<ProcessingLog(id={self.id}, type='{self.process_type}', status='{self.status}')>"

def create_all_tables(engine):

    Base.metadata.create_all(engine)
    print("✅ All database tables created successfully!")

def drop_all_tables(engine):

    Base.metadata.drop_all(engine)
    print("⚠️ All database tables dropped!")

if __name__ == "__main__":

    from config.database_config import initialize_database
    import config.database_config as db_config

    print("🔧 Initializing database connection...")
    success = initialize_database(echo=True)

    if success and db_config.engine:
        print("📊 Creating database tables...")
        create_all_tables(db_config.engine)
        print("✅ Database setup completed!")
    else:
        print("❌ Failed to initialize database connection!")
        print(f"Success: {success}, Engine: {db_config.engine}")