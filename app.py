#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI Resume Ranker - Flask API Server

API server cung cấp các endpoints cho:
- Text extraction từ CV files
- NLP processing
- Integrated pipeline
- Authentication

Author: AI Resume Ranker Team
Version: 1.0
"""

import os
import logging
from flask import Flask, request, jsonify, session
from flask_cors import CORS
from werkzeug.utils import secure_filename
from werkzeug.exceptions import RequestEntityTooLarge
import tempfile
import uuid
from datetime import datetime

# Import các modules xử lý
from text_extraction import extract_text_from_file, validate_extracted_text
from nlp_pipeline import process_nlp_with_spacy, validate_nlp_output, get_nlp_stats
from integrated_pipeline import IntegratedResumeProcessor, process_single_resume

# Cấu hình logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Khởi tạo Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'ai-resume-ranker-secret-key-2024')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Cấu hình CORS
CORS(app, supports_credentials=True, origins=['http://localhost:5173', 'http://127.0.0.1:5173'])

# Cấu hình upload
UPLOAD_FOLDER = tempfile.gettempdir()
ALLOWED_EXTENSIONS = {'pdf', 'docx'}

def allowed_file(filename):
    """Kiểm tra file extension có được phép không"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Demo users cho authentication
DEMO_USERS = {
    'recruiter1': {
        'password': 'password123',
        'role': 'recruiter'
    },
    'applicant1': {
        'password': 'password123', 
        'role': 'applicant'
    }
}

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'version': '1.0'
    })

@app.route('/api/login', methods=['POST'])
def login():
    """Authentication endpoint"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No data provided'}), 400
            
        username = data.get('username')
        password = data.get('password')
        role = data.get('role')
        
        if not all([username, password, role]):
            return jsonify({'error': 'Missing required fields'}), 400
            
        # Kiểm tra credentials - sửa logic để check đúng
        if username in DEMO_USERS:
            user = DEMO_USERS[username]
            if user['password'] == password and user['role'] == role:
                # Login thành công
                pass
            else:
                return jsonify({'error': 'Invalid credentials'}), 401
        else:
            return jsonify({'error': 'Invalid credentials'}), 401
            
        # Lưu session
        session['user_id'] = username
        session['role'] = role
        session['logged_in'] = True
        
        logger.info(f"User {username} logged in with role {role}")
        
        return jsonify({
            'success': True,
            'user': {
                'username': username,
                'role': role
            },
            'message': 'Login successful'
        })
        
    except Exception as e:
        logger.error(f"Login error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/logout', methods=['POST'])
def logout():
    """Logout endpoint"""
    session.clear()
    return jsonify({'success': True, 'message': 'Logged out successfully'})

@app.route('/api/extract-text', methods=['POST'])
def extract_text_api():
    """Text extraction endpoint"""
    try:
        # Tạm thời bỏ authentication check cho testing
        # if not session.get('logged_in'):
        #     return jsonify({'error': 'Authentication required'}), 401
            
        # Kiểm tra file upload
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
            
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
            
        if not allowed_file(file.filename):
            return jsonify({'error': 'File type not allowed. Only PDF and DOCX files are supported'}), 400
            
        # Lưu file tạm thời
        filename = secure_filename(file.filename)
        file_id = str(uuid.uuid4())
        temp_filename = f"{file_id}_{filename}"
        temp_filepath = os.path.join(UPLOAD_FOLDER, temp_filename)
        
        file.save(temp_filepath)
        
        try:
            # Trích xuất text
            extracted_text = extract_text_from_file(temp_filepath)
            
            if extracted_text is None:
                return jsonify({'error': 'Failed to extract text from file'}), 400
                
            # Validate và clean text
            cleaned_text = validate_extracted_text(extracted_text)
            
            if cleaned_text is None:
                return jsonify({'error': 'Extracted text is empty or invalid'}), 400
                
            logger.info(f"Text extracted successfully from {filename} ({len(cleaned_text)} characters)")
            
            return jsonify({
                'success': True,
                'data': {
                    'filename': filename,
                    'file_id': file_id,
                    'extracted_text': cleaned_text,
                    'text_length': len(cleaned_text),
                    'preview': cleaned_text[:200] + '...' if len(cleaned_text) > 200 else cleaned_text
                }
            })
            
        finally:
            # Xóa file tạm
            if os.path.exists(temp_filepath):
                os.remove(temp_filepath)
                
    except RequestEntityTooLarge:
        return jsonify({'error': 'File too large. Maximum size is 16MB'}), 413
    except Exception as e:
        logger.error(f"Text extraction error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/nlp-process', methods=['POST'])
def process_nlp_api():
    """NLP processing endpoint"""
    try:
        # Tạm thời bỏ authentication check cho testing
        # if not session.get('logged_in'):
        #     return jsonify({'error': 'Authentication required'}), 401
            
        data = request.get_json()
        if not data or 'text' not in data:
            return jsonify({'error': 'No text provided'}), 400
            
        text = data['text']
        if not text or not text.strip():
            return jsonify({'error': 'Empty text provided'}), 400
            
        # Xử lý NLP
        nlp_result = process_nlp_with_spacy(text)
        
        if not nlp_result:
            return jsonify({'error': 'NLP processing failed'}), 400
            
        # Validate output
        validated_tokens = validate_nlp_output(nlp_result)
        
        # Tính toán statistics
        stats = get_nlp_stats(validated_tokens)
        
        logger.info(f"NLP processing completed. Processed {stats['total_tokens']} tokens")
        
        return jsonify({
            'success': True,
            'data': {
                'processed_tokens': validated_tokens,
                'statistics': stats,
                'original_length': len(text),
                'processed_length': len(' '.join(validated_tokens))
            }
        })
        
    except Exception as e:
        logger.error(f"NLP processing error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/process-resume', methods=['POST'])
def process_resume_api():
    """Integrated resume processing endpoint"""
    try:
        # Tạm thời bỏ authentication check cho testing
        # if not session.get('logged_in'):
        #     return jsonify({'error': 'Authentication required'}), 401
            
        # Kiểm tra file upload
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
            
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
            
        if not allowed_file(file.filename):
            return jsonify({'error': 'File type not allowed. Only PDF and DOCX files are supported'}), 400
            
        # Lưu file tạm thời
        filename = secure_filename(file.filename)
        file_id = str(uuid.uuid4())
        temp_filename = f"{file_id}_{filename}"
        temp_filepath = os.path.join(UPLOAD_FOLDER, temp_filename)
        
        file.save(temp_filepath)
        
        try:
            # Xử lý integrated pipeline
            result = process_single_resume(temp_filepath)
            
            if not result or not result.get('success'):
                return jsonify({'error': 'Resume processing failed'}), 400
                
            logger.info(f"Resume processed successfully: {filename}")
            
            return jsonify({
                'success': True,
                'data': {
                    'filename': filename,
                    'file_id': file_id,
                    'processing_result': result
                }
            })
            
        finally:
            # Xóa file tạm
            if os.path.exists(temp_filepath):
                os.remove(temp_filepath)
                
    except RequestEntityTooLarge:
        return jsonify({'error': 'File too large. Maximum size is 16MB'}), 413
    except Exception as e:
        logger.error(f"Resume processing error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/rank-resumes', methods=['POST'])
def rank_resumes_api():
    """Resume ranking endpoint (placeholder for future implementation)"""
    try:
        # Kiểm tra authentication
        if not session.get('logged_in'):
            return jsonify({'error': 'Authentication required'}), 401
            
        # Kiểm tra role (chỉ recruiter mới có thể rank)
        if session.get('role') != 'recruiter':
            return jsonify({'error': 'Access denied. Recruiter role required'}), 403
            
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No data provided'}), 400
            
        job_description = data.get('job_description', '')
        resume_data = data.get('resumes', [])
        
        if not job_description:
            return jsonify({'error': 'Job description is required'}), 400
            
        if not resume_data:
            return jsonify({'error': 'No resumes provided for ranking'}), 400
            
        # Placeholder implementation
        # TODO: Implement actual ranking algorithm
        ranked_resumes = []
        for i, resume in enumerate(resume_data):
            ranked_resumes.append({
                'resume_id': resume.get('id', f'resume_{i}'),
                'filename': resume.get('filename', f'resume_{i}.pdf'),
                'score': 85 - (i * 5),  # Mock scoring
                'rank': i + 1,
                'match_keywords': ['Python', 'Machine Learning', 'API'],  # Mock keywords
                'summary': f'Resume {i+1} shows strong technical skills relevant to the position.'
            })
            
        logger.info(f"Ranked {len(ranked_resumes)} resumes for job description")
        
        return jsonify({
            'success': True,
            'data': {
                'job_description': job_description,
                'total_resumes': len(ranked_resumes),
                'ranked_resumes': ranked_resumes
            }
        })
        
    except Exception as e:
        logger.error(f"Resume ranking error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(405)
def method_not_allowed(error):
    return jsonify({'error': 'Method not allowed'}), 405

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    # Tạo thư mục upload nếu chưa tồn tại
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    
    logger.info("Starting AI Resume Ranker API Server...")
    logger.info(f"Upload folder: {UPLOAD_FOLDER}")
    logger.info(f"Allowed file extensions: {ALLOWED_EXTENSIONS}")
    
    # Chạy development server
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=True
    )