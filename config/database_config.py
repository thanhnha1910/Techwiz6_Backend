# =====================================================
# AI RESUME RANKER - DATABASE CONFIGURATION
# Database: Techwiz6 (SQL Server)
# Framework: Flask with SQLAlchemy
# =====================================================

import os
from urllib.parse import quote_plus
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# Base class for all models
Base = declarative_base()

class DatabaseConfig:
    """
    Database configuration class for AI Resume Ranker
    Supports both development and production environments
    """
    
    # SQL Server Configuration
    DB_SERVER = os.getenv('DB_SERVER', 'localhost')
    DB_NAME = os.getenv('DB_NAME', 'Techwiz6')
    DB_USERNAME = os.getenv('DB_USERNAME', 'sa')
    DB_PASSWORD = os.getenv('DB_PASSWORD', 'your_password')
    DB_DRIVER = os.getenv('DB_DRIVER', 'ODBC Driver 17 for SQL Server')
    DB_PORT = os.getenv('DB_PORT', '1433')
    
    # Connection Pool Settings
    POOL_SIZE = int(os.getenv('DB_POOL_SIZE', '10'))
    MAX_OVERFLOW = int(os.getenv('DB_MAX_OVERFLOW', '20'))
    POOL_TIMEOUT = int(os.getenv('DB_POOL_TIMEOUT', '30'))
    POOL_RECYCLE = int(os.getenv('DB_POOL_RECYCLE', '3600'))
    
    @classmethod
    def get_connection_string(cls, trusted_connection=False):
        """
        Generate SQL Server connection string
        
        Args:
            trusted_connection (bool): Use Windows Authentication if True
            
        Returns:
            str: SQLAlchemy connection string
        """
        if trusted_connection:
            # Windows Authentication
            connection_string = (
                f"mssql+pyodbc://@{cls.DB_SERVER}:{cls.DB_PORT}/{cls.DB_NAME}"
                f"?driver={quote_plus(cls.DB_DRIVER)}&trusted_connection=yes"
            )
        else:
            # SQL Server Authentication
            connection_string = (
                f"mssql+pyodbc://{cls.DB_USERNAME}:{quote_plus(cls.DB_PASSWORD)}"
                f"@{cls.DB_SERVER}:{cls.DB_PORT}/{cls.DB_NAME}"
                f"?driver={quote_plus(cls.DB_DRIVER)}"
            )
        
        return connection_string
    
    @classmethod
    def create_engine_instance(cls, trusted_connection=False, echo=False):
        """
        Create SQLAlchemy engine with optimized settings
        
        Args:
            trusted_connection (bool): Use Windows Authentication
            echo (bool): Enable SQL query logging
            
        Returns:
            Engine: SQLAlchemy engine instance
        """
        connection_string = cls.get_connection_string(trusted_connection)
        
        engine = create_engine(
            connection_string,
            pool_size=cls.POOL_SIZE,
            max_overflow=cls.MAX_OVERFLOW,
            pool_timeout=cls.POOL_TIMEOUT,
            pool_recycle=cls.POOL_RECYCLE,
            echo=echo,
            # SQL Server specific settings
            connect_args={
                "check_same_thread": False,
                "timeout": 30,
                "autocommit": False
            }
        )
        
        return engine

# Global engine and session instances
engine = None
SessionLocal = None

def initialize_database(trusted_connection=False, echo=False):
    """
    Initialize database engine and session factory
    
    Args:
        trusted_connection (bool): Use Windows Authentication
        echo (bool): Enable SQL query logging
    """
    global engine, SessionLocal
    
    try:
        engine = DatabaseConfig.create_engine_instance(trusted_connection, echo)
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        
        # Test connection
        with engine.connect() as connection:
            connection.execute("SELECT 1")
        
        print("✅ Database connection initialized successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Database connection failed: {str(e)}")
        return False

def get_database_session():
    """
    Get database session for operations
    
    Returns:
        Session: SQLAlchemy session instance
    """
    if SessionLocal is None:
        raise RuntimeError("Database not initialized. Call initialize_database() first.")
    
    return SessionLocal()

def close_database_connection():
    """
    Close database connection and cleanup resources
    """
    global engine
    
    if engine:
        engine.dispose()
        print("🔒 Database connection closed.")

# Flask Configuration Class
class FlaskConfig:
    """
    Flask application configuration
    """
    
    # Basic Flask settings
    SECRET_KEY = os.getenv('SECRET_KEY', 'your-secret-key-change-in-production')
    DEBUG = os.getenv('FLASK_DEBUG', 'False').lower() == 'true'
    
    # SQLAlchemy settings
    SQLALCHEMY_DATABASE_URI = DatabaseConfig.get_connection_string()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_size': DatabaseConfig.POOL_SIZE,
        'max_overflow': DatabaseConfig.MAX_OVERFLOW,
        'pool_timeout': DatabaseConfig.POOL_TIMEOUT,
        'pool_recycle': DatabaseConfig.POOL_RECYCLE,
    }
    
    # File upload settings
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size
    UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'uploads')
    ALLOWED_EXTENSIONS = {'pdf', 'docx', 'doc'}
    
    # AI Processing settings
    PROCESSING_TIMEOUT = 30  # seconds
    MAX_BATCH_SIZE = 50  # maximum CVs per batch
    
    # Cache settings (Redis)
    CACHE_TYPE = 'redis'
    CACHE_REDIS_URL = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
    CACHE_DEFAULT_TIMEOUT = 3600  # 1 hour

# Environment-specific configurations
class DevelopmentConfig(FlaskConfig):
    """Development environment configuration"""
    DEBUG = True
    SQLALCHEMY_ECHO = True

class ProductionConfig(FlaskConfig):
    """Production environment configuration"""
    DEBUG = False
    SQLALCHEMY_ECHO = False
    
    # Production security settings
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'

class TestingConfig(FlaskConfig):
    """Testing environment configuration"""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'

# Configuration mapping
config_by_name = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}

def get_config(config_name=None):
    """
    Get configuration class by name
    
    Args:
        config_name (str): Configuration name (development, production, testing)
        
    Returns:
        Config class
    """
    if config_name is None:
        config_name = os.getenv('FLASK_ENV', 'default')
    
    return config_by_name.get(config_name, DevelopmentConfig)