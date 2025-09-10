# 📋 AI RESUME RANKING SYSTEM - COMPREHENSIVE DOCUMENTATION

## 🎯 Tổng Quan Hệ Thống

Hệ thống AI Resume Ranking là một ứng dụng xử lý và phân tích CV tự động sử dụng các công nghệ AI/ML hiện đại. Hệ thống được thiết kế để trích xuất văn bản từ các file CV (.pdf, .docx) và xử lý chúng thông qua pipeline NLP để tạo ra các token đã được chuẩn hóa.

## 🔧 Stack Công Nghệ & Thư Viện

### 📚 Thư Viện AI/ML Chính

#### 1. **spaCy (v3.7.2)**

- **Mục đích**: Thư viện NLP chính cho xử lý ngôn ngữ tự nhiên
- **Model sử dụng**: `en_core_web_sm` (English Core Web Small)
- **Chức năng**:
  - Tokenization (tách từ)
  - Lemmatization (chuyển về dạng nguyên thể)
  - Part-of-speech tagging
  - Named entity recognition
  - Stopword removal
  - Punctuation filtering

#### 2. **scikit-learn (v1.3.2)**

- **Mục đích**: Framework machine learning cho feature engineering và classification
- **Tiềm năng sử dụng**:
  - Text vectorization (TF-IDF, CountVectorizer)
  - Similarity calculation
  - Clustering algorithms
  - Classification models

#### 3. **NumPy (>=1.24.3, <2.0.0)**

- **Mục đích**: Thư viện tính toán số học cơ bản
- **Chức năng**:
  - Array operations
  - Mathematical computations
  - Data preprocessing

#### 4. **Pandas (v2.0.3)**

- **Mục đích**: Data manipulation và analysis
- **Chức năng**:
  - DataFrame operations
  - Data cleaning
  - Statistical analysis

#### 5. **NLTK (v3.8.1)**

- **Mục đích**: Thư viện NLP bổ sung
- **Chức năng**:
  - Additional text processing utilities
  - Language detection
  - Sentiment analysis (future)

#### 6. **TextBlob (v0.17.1)**

- **Mục đích**: Simple NLP operations
- **Chức năng**:
  - Sentiment analysis
  - Noun phrase extraction
  - Language translation

### 📄 Thư Viện Xử Lý Tài Liệu

#### 1. **PyPDF2 (v3.0.1)**

- **Mục đích**: Trích xuất văn bản từ file PDF
- **Chức năng**:
  - PDF reading
  - Text extraction từ multiple pages
  - Error handling cho corrupted files

#### 2. **python-docx (v1.1.0)**

- **Mục đích**: Xử lý file Microsoft Word (.docx)
- **Chức năng**:
  - Document reading
  - Paragraph extraction
  - Table content extraction

#### 3. **pdfplumber (v0.10.0)**

- **Mục đích**: Advanced PDF processing (backup option)
- **Chức năng**:
  - Better text extraction
  - Table detection
  - Layout analysis

### 🌐 Web Framework & Database

#### 1. **Flask (v3.0.0)**

- **Mục đích**: Web framework chính
- **Extensions**:
  - Flask-SQLAlchemy (v3.1.1): ORM
  - Flask-CORS (v4.0.0): Cross-origin requests
  - Flask-Migrate (v4.0.5): Database migrations

#### 2. **SQLAlchemy (v2.0.23)**

- **Mục đích**: ORM và database abstraction
- **Database**: SQL Server (Techwiz6)
- **Features**:
  - Connection pooling
  - Query optimization
  - Model relationships

## 🧠 Thuật Toán AI/ML Đã Implement

### 1. **Text Preprocessing Pipeline**

```
Raw Text → Tokenization → Stopword Removal → Punctuation Filtering → Lemmatization → Clean Tokens
```

**Thuật toán chi tiết**:

1. **Tokenization**: Sử dụng spaCy tokenizer để tách văn bản thành tokens
2. **Stopword Removal**: Loại bỏ các từ dừng (the, and, is, etc.)
3. **Punctuation Filtering**: Loại bỏ dấu câu và ký tự đặc biệt
4. **Alphabetic Filtering**: Chỉ giữ lại tokens chứa chữ cái
5. **Lemmatization**: Chuyển từ về dạng nguyên thể (running → run)
6. **Length Filtering**: Loại bỏ tokens quá ngắn (<= 1 ký tự)

### 2. **Document Processing Algorithm**

```
File Input → Format Detection → Content Extraction → Text Validation → NLP Processing
```

**Chi tiết xử lý**:

- **PDF Processing**: Multi-page text extraction với error handling
- **DOCX Processing**: Paragraph + table content extraction
- **Text Validation**: Minimum length check, encoding validation

### 3. **Feature Engineering (Planned)**

- **TF-IDF Vectorization**: Chuyển đổi text thành numerical features
- **Skill Extraction**: Identify technical skills từ predefined lists
- **Experience Detection**: Extract years of experience patterns
- **Education Parsing**: Degree và institution extraction

## 🔍 Phân Tích Chi Tiết Các Module

### 📁 Module: `integrated_pipeline.py`

#### Class: `IntegratedResumeProcessor`

**Mục đích**: Main orchestrator cho toàn bộ pipeline xử lý CV

##### Methods:

1. **`__init__(self)`**

   - **Chức năng**: Khởi tạo processor với supported formats
   - **Input**: None
   - **Output**: None
   - **Thuật toán**: Simple initialization

2. **`process_resume_file(self, file_path: str) -> Dict[str, Any]`**

   - **Chức năng**: Xử lý một file CV qua toàn bộ pipeline
   - **Input**: Đường dẫn file CV
   - **Output**: Dictionary chứa kết quả xử lý
   - **Thuật toán**:
     ```
     1. Validate file existence và format
     2. Extract text using text_extraction module
     3. Validate extracted text
     4. Process với NLP pipeline
     5. Generate statistics
     6. Return comprehensive results
     ```

3. **`process_multiple_resumes(self, file_paths: List[str]) -> Dict[str, Dict[str, Any]]`**

   - **Chức năng**: Batch processing multiple CV files
   - **Input**: List các đường dẫn file
   - **Output**: Dictionary với results cho mỗi file
   - **Thuật toán**: Iterative processing với error isolation

4. **`get_processing_summary(self, results: Dict[str, Dict[str, Any]]) -> Dict[str, Any]`**
   - **Chức năng**: Tạo summary statistics cho batch processing
   - **Input**: Results từ multiple file processing
   - **Output**: Aggregated statistics
   - **Thuật toán**: Statistical aggregation (count, average, success rate)

#### Utility Functions:

1. **`process_single_resume(file_path: str) -> Dict[str, Any]`**

   - **Chức năng**: Convenience function cho single file processing
   - **Thuật toán**: Wrapper around IntegratedResumeProcessor

2. **`process_resume_directory(directory_path: str, file_extensions: List[str]) -> Dict[str, Dict[str, Any]]`**
   - **Chức năng**: Process tất cả CV files trong một directory
   - **Thuật toán**: Directory traversal + batch processing

### 📁 Module: `nlp_pipeline.py`

#### Functions:

1. **`process_nlp_with_spacy(raw_text: str) -> List[str]`**

   - **Chức năng**: Core NLP processing function
   - **Input**: Raw text từ CV
   - **Output**: List of processed tokens
   - **Thuật toán spaCy Pipeline**:
     ```python
     doc = nlp(raw_text)
     processed_tokens = [
         token.lemma_.lower()
         for token in doc
         if not token.is_stop      # Remove stopwords
         and not token.is_punct    # Remove punctuation
         and token.is_alpha        # Keep only alphabetic
         and len(token.lemma_.strip()) > 1  # Filter short tokens
     ]
     ```

2. **`validate_nlp_output(tokens: List[str]) -> Optional[List[str]]`**

   - **Chức năng**: Validate và clean NLP output
   - **Input**: Raw tokens từ NLP processing
   - **Output**: Cleaned và validated tokens
   - **Thuật toán**:
     ```
     1. Check input validity
     2. Remove empty tokens
     3. Remove duplicates (set conversion)
     4. Minimum token count validation
     ```

3. **`get_nlp_stats(tokens: List[str]) -> dict`**
   - **Chức năng**: Generate statistics về NLP processing results
   - **Input**: Processed tokens
   - **Output**: Statistics dictionary
   - **Metrics tính toán**:
     - Total tokens count
     - Unique tokens count
     - Average token length
     - Min/Max token length

### 📁 Module: `text_extraction.py`

#### Functions:

1. **`extract_text_from_file(file_path) -> str | None`**

   - **Chức năng**: Universal text extraction từ PDF và DOCX
   - **Input**: File path
   - **Output**: Extracted text hoặc None nếu failed
   - **Thuật toán**:
     ```
     1. File existence validation
     2. Extension detection (.pdf vs .docx)
     3. Format-specific extraction:
        - PDF: PyPDF2 multi-page extraction
        - DOCX: Paragraph + table extraction
     4. Error handling và logging
     ```

2. **`validate_extracted_text(text) -> str | None`**
   - **Chức năng**: Validate và clean extracted text
   - **Input**: Raw extracted text
   - **Output**: Cleaned text hoặc None
   - **Thuật toán**:
     ```
     1. Empty text check
     2. Whitespace normalization
     3. Minimum length validation (50 chars)
     4. Warning cho suspicious content
     ```

### 📁 Module: `config/database_config.py`

#### Class: `DatabaseConfig`

**Mục đích**: Database configuration và connection management

##### Methods:

1. **`get_connection_string(cls, trusted_connection=False) -> str`**

   - **Chức năng**: Generate SQL Server connection string
   - **Input**: Authentication method choice
   - **Output**: SQLAlchemy connection string
   - **Support**: Windows Auth và SQL Server Auth

2. **`create_engine_instance(cls, trusted_connection=False, echo=False)`**
   - **Chức năng**: Create optimized SQLAlchemy engine
   - **Input**: Connection preferences
   - **Output**: Configured engine instance
   - **Features**: Connection pooling, timeout handling

## 📊 So Sánh Requirements Files

### 🔄 `requirements.txt` vs `requirements_nlp.txt`

#### **requirements.txt** (46 dòng)

- **Mục đích**: Production dependencies cho full application
- **Scope**: Web framework + AI/ML + Database + Testing
- **Đặc điểm**:
  - Pinned versions cho stability
  - Complete Flask ecosystem
  - Production-ready packages
  - Testing framework included

#### **requirements_nlp.txt** (1813 dòng)

- **Mục đích**: Development dependencies với auto-generated content
- **Scope**: NLP-focused với extensive dev tools
- **Đặc điểm**:
  - Version ranges cho flexibility
  - Extensive development tools
  - Documentation tools (Sphinx)
  - Profiling và monitoring tools
  - **VẤN ĐỀ**: File quá dài, có thể chứa unnecessary dependencies

#### **Khuyến Nghị**:

1. **Giữ `requirements.txt`** - Đây là file chính cho production
2. **Xem xét rút gọn `requirements_nlp.txt`** - Chỉ giữ essential NLP dependencies
3. **Tạo `requirements-dev.txt`** - Separate file cho development tools

## 🚀 Hướng Dẫn Setup Cho Team Members

### 📋 Prerequisites

```bash
# Python 3.8+
python --version

# SQL Server (local hoặc remote)
# ODBC Driver 17 for SQL Server
```

### 🔧 Installation Steps

1. **Clone Repository**

```bash
git clone <repository-url>
cd AI_RESUME_RANKING
```

2. **Create Virtual Environment**

```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# hoặc
venv\Scripts\activate     # Windows
```

3. **Install Dependencies**

```bash
pip install -r requirements.txt
```

4. **Install spaCy Model**

```bash
python -m spacy download en_core_web_sm
```

5. **Database Setup**

```bash
# Copy environment file
cp .env.example .env

# Edit .env với database credentials
# DB_SERVER=your_server
# DB_NAME=Techwiz6
# DB_USERNAME=your_username
# DB_PASSWORD=your_password
```

6. **Test Installation**

```bash
# Test NLP pipeline
python nlp_pipeline.py

# Test text extraction
python text_extraction.py

# Test integrated pipeline
python integrated_pipeline.py sample_resume.pdf
```

### 🗄️ Database Migration Commands

**Chuyển từ Mock sang Real Database:**

1. **Initialize Database**

```bash
flask db init
flask db migrate -m "Initial migration"
flask db upgrade
```

2. **Create Tables**

```python
from config.database_config import initialize_database, Base
from sqlalchemy import create_engine

# Initialize database
engine = initialize_database()
Base.metadata.create_all(engine)
```

3. **Test Connection**

```python
from config.database_config import get_database_session

session = get_database_session()
if session:
    print("✅ Database connection successful")
    session.close()
else:
    print("❌ Database connection failed")
```

## 📈 Tình Trạng Hoàn Thành Project

### ✅ **Đã Hoàn Thành**

1. **Core NLP Pipeline** (100%)

   - Text extraction từ PDF/DOCX
   - spaCy-based text processing
   - Token validation và statistics
   - Error handling comprehensive

2. **Integrated Processing System** (100%)

   - Single file processing
   - Batch processing
   - Summary generation
   - Logging system

3. **Database Configuration** (90%)

   - SQL Server setup
   - Connection pooling
   - Environment-based config
   - Flask integration ready

4. **Development Infrastructure** (85%)
   - Testing framework setup
   - Code quality tools
   - Documentation structure

### 🔄 **Đang Phát Triển**

1. **Web API Endpoints** (30%)

   - Flask routes cần implement
   - File upload handling
   - Response formatting

2. **Database Models** (20%)
   - Resume model definition
   - Processing results storage
   - User management (nếu cần)

### ❌ **Chưa Implement**

1. **Advanced AI Features** (0%)

   - Skill extraction algorithms
   - Experience parsing
   - Education detection
   - Resume ranking algorithms
   - Similarity matching

2. **Frontend Interface** (0%)

   - File upload UI
   - Results visualization
   - Dashboard
   - User authentication

3. **Production Features** (0%)

   - Caching system (Redis)
   - Background job processing
   - API rate limiting
   - Security middleware

4. **Advanced Analytics** (0%)
   - Resume scoring algorithms
   - Keyword matching
   - Industry classification
   - Performance metrics

## 🎯 Roadmap - Các Chức Năng Cần Hoàn Thành

### 🔥 **Priority 1 - Core Features**

1. **Resume Ranking Algorithm**

   - Implement TF-IDF vectorization
   - Skill matching algorithms
   - Experience weight calculation
   - Overall scoring system

2. **Web API Development**

   - File upload endpoints
   - Processing status tracking
   - Results retrieval APIs
   - Batch processing endpoints

3. **Database Models**
   - Resume storage model
   - Processing results model
   - Job requirements model
   - Matching results model

### 🔥 **Priority 2 - Enhanced Features**

1. **Advanced NLP Features**

   - Named Entity Recognition for skills
   - Education parsing
   - Contact information extraction
   - Language detection

2. **Matching Algorithms**

   - Job-resume similarity
   - Skill gap analysis
   - Experience level matching
   - Industry classification

3. **Performance Optimization**
   - Caching layer implementation
   - Background processing
   - Database query optimization
   - Memory usage optimization

### 🔥 **Priority 3 - Production Ready**

1. **Frontend Development**

   - React/Vue.js dashboard
   - File upload interface
   - Results visualization
   - Admin panel

2. **Security & Monitoring**

   - Authentication system
   - API security
   - Logging và monitoring
   - Error tracking

3. **Deployment & DevOps**
   - Docker containerization
   - CI/CD pipeline
   - Production deployment
   - Backup strategies

## 📝 **Kết Luận**

Hệ thống AI Resume Ranking đã có foundation vững chắc với:

- ✅ Complete NLP processing pipeline
- ✅ Robust text extraction system
- ✅ Comprehensive error handling
- ✅ Database configuration ready
- ✅ Testing framework setup

**Next Steps**: Focus vào implementing core ranking algorithms và web API để tạo ra một MVP functional system.

---

_Tài liệu được tạo tự động bởi AI Assistant_  
_Cập nhật lần cuối: 2024_
