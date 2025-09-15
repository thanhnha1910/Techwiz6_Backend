# AI Resume Ranking Backend

## 📋 Overview

The AI Resume Ranking backend system is built with Flask and integrates Machine Learning technologies to analyze and rank candidate resumes based on job descriptions.

## 🛠️ Technologies Used

- **Framework**: Flask (Python)
- **Database**: SQL Server với SQLAlchemy ORM
- **Machine Learning**: scikit-learn, NLTK
- **Document Processing**: PyPDF2, python-docx, pdfplumber
- **Data Processing**: pandas, numpy
- **API**: RESTful API với CORS support

## 📦 Installation

### System Requirements
- Python 3.8 or higher
- pip (Python package manager)

### Step 1: Install dependencies
```bash
pip install -r requirements.txt
```

### Step 2: Environment Configuration
Create `.env` file in the root directory:
```env
DB_TYPE=sqlserver
DB_SERVER=localhost
DB_NAME=Techwiz
DB_USERNAME=sa
DB_PASSWORD=Password.1
DB_DRIVER=ODBC Driver 17 for SQL Server
DB_PORT=1433
SECRET_KEY=ai-resume-ranker-secret-key-2024
```

### Step 3: Run the application
```bash
python app.py
```

Server will run at: `http://localhost:5001`

## 🏗️ Project Structure

```
AI_RESUME_RANKING/
├── app.py                          # Main Flask application
├── requirements.txt                # Python dependencies
├── .env                           # Environment variables
├── .gitignore                     # Git ignore file
├── config/
│   └── database_config.py         # Database configuration
├── models.py                      # Database models
├── text_extraction.py             # Document text extraction
├── nlp_pipeline.py                # NLP processing pipeline
├── skill_extraction.py            # Skill analysis
├── skill_dictionary.py            # Skill dictionary
├── skill_filter.py                # Skill filtering
├── advanced_skill_analyzer.py     # Advanced skill analysis
├── advanced_experience_analyzer.py # Experience analysis
├── semantic_category_analyzer.py  # Semantic categorization
├── talent_extra_analyzer.py       # Additional talent analysis
├── project_impact_analyzer.py     # Project impact analysis
├── dynamic_weights_calculator.py  # Dynamic weight calculation
├── classification_service.py      # ML classification service
├── ranking_algorithm.py           # Resume ranking algorithm
├── integrated_pipeline.py         # Integrated processing pipeline
├── populate_sample_data.py        # Sample data population
└── models/                        # ML models
    ├── classifier.joblib          # Trained classifier
    └── vectorizer.joblib          # Text vectorizer
```

## 🌐 API Endpoints

### Authentication
- `POST /api/login` - User login
- `POST /api/logout` - User logout
- `GET /health` - Check server status

### Resume Processing
- `POST /api/process-resume` - Process and analyze resume
- `POST /api/extract-text` - Extract text from resume
- `POST /api/nlp-process` - NLP processing for text
- `POST /api/extract-skills` - Extract skills from resume

### Job Management
- `GET /api/jobs` - Get job listings
- `POST /api/process-jd` - Process job description
- `POST /api/rank-resumes` - Rank resumes by job

### Data Management
- `GET /api/resumes` - Get resume list
- `GET /api/ranking-results` - Get ranking results
- `POST /api/export-results` - Export results (Excel/PDF)

## 🤖 AI/ML Components

### 1. Text Extraction (`text_extraction.py`)
- Extract text from PDF, DOCX files
- Handle encoding and formatting
- Clean text data

### 2. NLP Pipeline (`nlp_pipeline.py`)
- Tokenization and preprocessing
- Named Entity Recognition
- Part-of-speech tagging
- Sentiment analysis

### 3. Skill Analysis
- **Skill Extraction** (`skill_extraction.py`): Extract skills from resumes
- **Skill Dictionary** (`skill_dictionary.py`): Skill dictionary
- **Advanced Skill Analyzer** (`advanced_skill_analyzer.py`): Advanced skill analysis
- **Skill Filter** (`skill_filter.py`): Filter and normalize skills

### 4. Experience Analysis (`advanced_experience_analyzer.py`)
- Analyze work experience
- Calculate years of experience
- Evaluate compatibility level

### 5. Ranking Algorithm (`ranking_algorithm.py`)
- Multi-criteria ranking algorithm
- Calculate compatibility scores
- Weighted scoring system

### 6. Classification Service (`classification_service.py`)
- Machine Learning classification
- Model training and prediction
- Feature engineering

## 📊 Database Schema

### Main Tables:
- `users` - User information
- `resumes` - Resume data
- `job_descriptions` - Job descriptions
- `extracted_skills` - Extracted skills
- `ranking_results` - Ranking results
- `nlp_results` - NLP processing results

## 🧪 Testing

### Run tests
```bash
python -m pytest tests/
```

### Test API endpoints
```bash
# Test health endpoint
curl http://localhost:5001/health

# Test login
curl -X POST http://localhost:5001/api/login \
  -H "Content-Type: application/json" \
  -d '{"username":"test","password":"test"}'
```

## 🔧 Configuration

### Environment Variables
- `DB_TYPE`: Database type (sqlserver/sqlite)
- `DB_SERVER`: Database server
- `DB_NAME`: Database name
- `DB_USERNAME`: Database username
- `DB_PASSWORD`: Database password
- `SECRET_KEY`: Secret key for Flask session

### ML Model Configuration
- Models are stored in `models/` directory
- `classifier.joblib`: Trained classification model
- `vectorizer.joblib`: Text vectorization model

## 🚀 Deployment

### Production Setup
```bash
# Install production dependencies
pip install gunicorn

# Run with Gunicorn
gunicorn -w 4 -b 0.0.0.0:5001 app:app
```

### Docker Setup
```dockerfile
FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 5001
CMD ["python", "app.py"]
```

## 🐛 Troubleshooting

### Common Issues

1. **Database connection error**:
   - Check if SQL Server is running
   - Verify connection information in `.env`

2. **Module not found**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Port already in use**:
   - Change port in `app.py`
   - Or kill process using port 5001

4. **ML model not found**:
   - Ensure `classifier.joblib` and `vectorizer.joblib` files exist in `models/` directory

## 📈 Performance

- **Text Processing**: ~2-5 seconds/resume
- **Skill Extraction**: ~1-3 seconds/resume
- **Ranking Algorithm**: ~0.5-1 second/100 resumes
- **Database Queries**: <100ms average

## 🤝 Contributing

1. Fork repository
2. Create feature branch
3. Commit changes
4. Push to branch
5. Create Pull Request

## 📄 License

This project is developed for educational purposes within the TechWiz 6 competition framework.

## 👥 Team COGNI

**Backend Development Team**
- AI/ML Pipeline Development
- Database Design & Implementation
- API Development
- Performance Optimization

---

*