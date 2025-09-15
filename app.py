#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import logging
import hashlib
from werkzeug.security import check_password_hash
from flask import Flask, request, jsonify, session
from flask_cors import CORS
from werkzeug.utils import secure_filename
from werkzeug.exceptions import RequestEntityTooLarge
import tempfile
import uuid
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

from text_extraction import extract_text_from_file, validate_extracted_text
from nlp_pipeline import process_nlp_with_nltk, validate_nlp_output, get_nlp_stats
from integrated_pipeline import IntegratedResumeProcessor, process_single_resume

from config.database_config import initialize_database, get_database_session, close_database_connection
from models import User, Resume, JobDescription, ExtractedSkill, JobRequirement, RankingResult, SkillDictionary, ProcessingLog, create_all_tables
from skill_extraction import extract_skills_from_cv, extract_requirements_from_jd

from ranking_algorithm import rank_resumes_for_job, save_ranking_results

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'ai-resume-ranker-secret-key-2024')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

CORS(app, supports_credentials=True, origins=['http://localhost:5173', 'http://127.0.0.1:5173'])

UPLOAD_FOLDER = tempfile.gettempdir()
ALLOWED_EXTENSIONS = {'pdf', 'docx'}

def allowed_file(filename):

    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/health', methods=['GET'])
@app.route('/api/health', methods=['GET'])
def health_check():

    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'version': '1.0'
    })

def hash_password(password):

    return hashlib.sha256(password.encode()).hexdigest()

@app.route('/api/login', methods=['POST'])
def login():

    db_session = None
    try:
        data = request.get_json()

        if not data:
            return jsonify({'error': 'No data provided'}), 400

        username = data.get('username')
        password = data.get('password')
        role = data.get('role')

        if not all([username, password, role]):
            return jsonify({'error': 'Missing required fields'}), 400

        db_session = get_database_session()
        if not db_session:
            return jsonify({'error': 'Database connection not available'}), 500

        user = db_session.query(User).filter_by(
            username=username,
            role=role
        ).first()

        if not user:
            return jsonify({'error': 'Invalid credentials'}), 401

        if user.hashed_password.startswith('scrypt:'):
            password_valid = check_password_hash(user.hashed_password, password)
        else:

            password_valid = user.hashed_password == hash_password(password)

        if not password_valid:
            return jsonify({'error': 'Invalid credentials'}), 401

        session['user_id'] = user.id
        session['username'] = user.username
        session['role'] = user.role
        session['logged_in'] = True

        logger.info(f"User {username} (ID: {user.id}) logged in with role {role}")

        return jsonify({
            'success': True,
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'role': user.role
            },
            'message': 'Login successful'
        })

    except Exception as e:
        logger.error(f"Login error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500
    finally:
        if db_session:
            db_session.close()

@app.route('/api/logout', methods=['POST'])
def logout():

    session.clear()
    return jsonify({'success': True, 'message': 'Logged out successfully'})

@app.route('/api/extract-text', methods=['POST'])
def extract_text_api():

    try:

        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400

        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400

        if not allowed_file(file.filename):
            return jsonify({'error': 'File type not allowed. Only PDF and DOCX files are supported'}), 400

        filename = secure_filename(file.filename)
        file_id = str(uuid.uuid4())
        temp_filename = f"{file_id}_{filename}"
        temp_filepath = os.path.join(UPLOAD_FOLDER, temp_filename)

        file.save(temp_filepath)

        try:

            extracted_text = extract_text_from_file(temp_filepath)

            if extracted_text is None:
                return jsonify({'error': 'Failed to extract text from file'}), 400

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

            if os.path.exists(temp_filepath):
                os.remove(temp_filepath)

    except RequestEntityTooLarge:
        return jsonify({'error': 'File too large. Maximum size is 16MB'}), 413
    except Exception as e:
        logger.error(f"Text extraction error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/nlp-process', methods=['POST'])
def process_nlp_api():

    try:

        data = request.get_json()
        if not data or 'text' not in data:
            return jsonify({'error': 'No text provided'}), 400

        text = data['text']
        if not text or not text.strip():
            return jsonify({'error': 'Empty text provided'}), 400

        nlp_result = process_nlp_with_nltk(text)

        if not nlp_result:
            return jsonify({'error': 'NLP processing failed'}), 400

        validated_tokens = validate_nlp_output(nlp_result)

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

@app.route('/api/create-test-resume', methods=['POST'])
def create_test_resume_api():

    db_session = None
    try:

        if not session.get('logged_in'):
            return jsonify({'error': 'Authentication required'}), 401

        data = request.get_json()
        if not data:
            return jsonify({'error': 'No data provided'}), 400

        applicant_name = data.get('applicant_name', '')
        extracted_text = data.get('extracted_text', '')
        email = data.get('email', '')

        if not extracted_text:
            return jsonify({'error': 'extracted_text is required'}), 400

        db_session = get_database_session()
        if not db_session:
            return jsonify({'error': 'Database connection not available'}), 500

        resume_record = Resume(
    filename=filename,
    file_path=temp_path,
    extracted_text=result.get('extracted_text', ''),
    processed_tokens=result.get('processed_tokens', []),
    applicant_id=session.get('user_id', 1),
    upload_timestamp=datetime.utcnow()
)

        db_session.add(resume_record)
        db_session.flush()

        try:
            extracted_skills = extract_skills_from_cv(extracted_text)

            for skill_name in extracted_skills:
                skill_record = ExtractedSkill(
                    resume_id=resume_record.id,
                    skill_name=skill_name,
                    confidence_score=0.8,
                    extraction_method='test_creation'
                )
                db_session.add(skill_record)
        except Exception as e:
            logger.warning(f"Skill extraction failed: {str(e)}")
            extracted_skills = []

        db_session.commit()

        return jsonify({
            'success': True,
            'data': {
                'resume_id': resume_record.id,
                'applicant_name': applicant_name,
                'email': email,
                'extracted_skills': list(extracted_skills),
                'skills_count': len(extracted_skills)
            }
        })

    except Exception as e:
        logger.error(f"Test resume creation error: {str(e)}")
        if db_session:
            db_session.rollback()
        return jsonify({'error': f'Resume creation failed: {str(e)}'}), 500
    finally:
        if db_session:
            db_session.close()

@app.route('/api/process-resume', methods=['POST'])
def process_resume_api():

    db_session = None
    try:

        if not session.get('logged_in'):
            return jsonify({'error': 'Authentication required'}), 401

        if 'file' not in request.files:
            return jsonify({'error': 'No file uploaded'}), 400

        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400

        if not allowed_file(file.filename):
            return jsonify({'error': 'Invalid file type. Only PDF and DOCX allowed'}), 400

        filename = secure_filename(file.filename)
        temp_path = os.path.join(UPLOAD_FOLDER, f"{uuid.uuid4()}_{filename}")
        file.save(temp_path)

        try:

            result = process_single_resume(temp_path)

            if not result or not result.get('success'):
                return jsonify({'error': 'Resume processing failed'}), 400

            db_session = get_database_session()
            if not db_session:
                logger.warning("Database session not available, skipping skill extraction")
                return jsonify({
                    'success': True,
                    'filename': filename,
                    'data': result,
                    'warning': 'Skill extraction skipped due to database unavailability'
                })

            resume_record = Resume(
                filename=filename,
                original_text=result.get('extracted_text', ''),
                processed_tokens=result.get('processed_tokens', []),
                user_id=session.get('user_id', 1),
                upload_date=datetime.utcnow()
            )

            db_session.add(resume_record)
            db_session.flush()

            processed_tokens = result.get('processed_tokens', [])
            if processed_tokens:
                try:
                    extracted_skills = extract_skills_from_cv(processed_tokens, db_session)

                    skill_names = []
                    for skill_dict in extracted_skills:
                        extracted_skill = ExtractedSkill(
                            resume_id=resume_record.id,
                            skill_name=skill_dict.skill_name,
                            confidence_score=1.0,
                            extraction_method='dictionary_based'
                        )
                        db_session.add(extracted_skill)
                        skill_names.append(skill_dict.skill_name)

                    db_session.commit()

                    result['extracted_skills'] = skill_names
                    result['skills_count'] = len(skill_names)
                    result['resume_id'] = resume_record.id

                    logger.info(f"Successfully processed resume with {len(skill_names)} skills extracted: {filename}")

                except Exception as skill_error:
                    logger.error(f"Skill extraction error: {str(skill_error)}")
                    db_session.rollback()

                    result['skill_extraction_error'] = str(skill_error)
            else:
                db_session.commit()
                result['extracted_skills'] = []
                result['skills_count'] = 0
                result['resume_id'] = resume_record.id

            return jsonify({
                'success': True,
                'filename': filename,
                'data': result
            })

        finally:

            if os.path.exists(temp_path):
                os.remove(temp_path)

    except Exception as e:
        logger.error(f"Resume processing error: {str(e)}")
        if db_session:
            db_session.rollback()
        return jsonify({'error': 'Internal server error'}), 500
    finally:
        if db_session:
            db_session.close()

@app.route('/api/process-jd', methods=['POST'])
def process_job_description_api():

    db_session = None
    try:

        if not session.get('logged_in'):
            return jsonify({'error': 'Authentication required'}), 401

        if session.get('role') != 'recruiter':
            return jsonify({'error': 'Access denied. Recruiter role required'}), 403

        data = request.get_json()
        if not data:
            return jsonify({'error': 'No data provided'}), 400

        job_description_text = data.get('full_text', '') or data.get('job_description', '')
        job_title = data.get('title', '') or data.get('job_title', 'Untitled Position')

        if not job_description_text:
            return jsonify({'error': 'Job description text is required'}), 400

        db_session = get_database_session()
        if not db_session:
            return jsonify({'error': 'Database connection not available'}), 500

        db_session = get_database_session()
        if not db_session:
            return jsonify({'error': 'Database connection not available'}), 500

        recruiter_id = session.get('user_id')
        if not recruiter_id:
            return jsonify({
                'success': False,
                'error': 'User not logged in. Please login as a recruiter to create job descriptions.'
            }), 401

        jd_record = JobDescription(
            title=job_title,
            full_text=job_description_text,
            recruiter_id=recruiter_id,
            created_at=datetime.utcnow()
        )

        db_session.add(jd_record)
        db_session.flush()

        extracted_requirements = extract_requirements_from_jd(job_description_text)

        all_requirements = []

        for req_type, req_set in extracted_requirements.items():
            for req_text in req_set:
                job_requirement = JobRequirement(
                    job_id=jd_record.id,
                    entity_type=req_type.upper(),
                    entity_value=req_text
                )
                db_session.add(job_requirement)
                all_requirements.append({
                    'type': req_type,
                    'text': req_text
                })

        db_session.commit()

        total_requirements = len(all_requirements)
        logger.info(f"Successfully processed job description with {total_requirements} requirements extracted")

        return jsonify({
            'success': True,
            'data': {
                'job_description_id': jd_record.id,
                'job_title': job_title,
                'extracted_requirements': all_requirements,
                'requirements_count': total_requirements,
                'requirements_by_type': {
                    req_type: len(req_set) for req_type, req_set in extracted_requirements.items()
                }
            }
        })

    except Exception as e:
        logger.error(f"Job description processing error: {str(e)}")
        if db_session:
            db_session.rollback()
        return jsonify({'error': 'Internal server error'}), 500
    finally:
        if db_session:
            db_session.close()

@app.route('/api/jobs', methods=['GET'])
def get_jobs_api():

    try:
        session_obj = get_database_session()
        if not session_obj:
            return jsonify({
                'success': False,
                'error': 'Database connection failed'
            }), 500

        jobs = session_obj.query(JobDescription).filter(
            JobDescription.status == 'active'
        ).order_by(JobDescription.created_at.desc()).all()

        jobs_data = []
        for job in jobs:
            jobs_data.append({
                'id': job.id,
                'title': job.title,
                'full_text': job.full_text,
                'recruiter_id': job.recruiter_id,
                'created_at': job.created_at.isoformat() if job.created_at else None
            })

        return jsonify({
            'success': True,
            'jobs': jobs_data,
            'total': len(jobs_data)
        })

    except Exception as e:
        logger.error(f"Get jobs error: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to retrieve jobs'
        }), 500
    finally:
        if 'session_obj' in locals():
            session_obj.close()

@app.route('/api/apply/<int:job_id>', methods=['POST'])
def apply_for_job_api(job_id):

    try:

        if not session.get('logged_in'):
            return jsonify({
                'success': False,
                'error': 'Please login first'
            }), 401

        if 'file' not in request.files:
            return jsonify({
                'success': False,
                'error': 'No file uploaded'
            }), 400

        file = request.files['file']
        if file.filename == '':
            return jsonify({
                'success': False,
                'error': 'No file selected'
            }), 400

        if not allowed_file(file.filename):
            return jsonify({
                'success': False,
                'error': 'File type not allowed. Please upload PDF or DOCX files.'
            }), 400

        session_obj = get_database_session()
        if not session_obj:
            return jsonify({
                'success': False,
                'error': 'Database connection failed'
            }), 500

        job = session_obj.query(JobDescription).filter(
            JobDescription.id == job_id,
            JobDescription.status == 'active'
        ).first()

        if not job:
            return jsonify({
                'success': False,
                'error': 'Job not found or inactive'
            }), 404

        filename = secure_filename(file.filename)
        unique_filename = f"{uuid.uuid4()}_{filename}"
        file_path = os.path.join(UPLOAD_FOLDER, unique_filename)
        file.save(file_path)

        extracted_text = extract_text_from_file(file_path)
        if not validate_extracted_text(extracted_text):
            os.remove(file_path)
            return jsonify({
                'success': False,
                'error': 'Failed to extract text from file'
            }), 400

        resume = Resume(
            filename=filename,
            file_path=file_path,
            applicant_id=session.get('user_id', 1),
            job_id=job_id,
            extracted_text=extracted_text,
            processing_status='completed'
        )

        session_obj.add(resume)
        session_obj.flush()

        try:

            from nltk.tokenize import word_tokenize
            tokens = word_tokenize(extracted_text.lower())

            extracted_skills = extract_skills_from_cv(tokens, session_obj)

            for skill_obj in extracted_skills:
                skill_record = ExtractedSkill(
                    resume_id=resume.id,
                    skill_name=skill_obj.skill_name,
                    confidence_score=0.8,
                    extraction_method='nlp_based'
                )
                session_obj.add(skill_record)

            logger.info(f"Extracted {len(extracted_skills)} skills from resume {resume.id}")
        except Exception as e:
            logger.error(f"Skill extraction failed for resume {resume.id}: {str(e)}")

        session_obj.commit()

        processor = IntegratedResumeProcessor()
        processing_result = processor.process_resume(file_path)

        all_resumes_for_job = session_obj.query(Resume).filter(
            Resume.job_id == job_id,
            Resume.processing_status == 'completed'
        ).all()

        all_resume_ids = [r.id for r in all_resumes_for_job]

        logger.info(f"Found {len(all_resume_ids)} resumes for job {job_id}, ranking all of them")

        if all_resume_ids:
            ranking_result = rank_resumes_for_job(
                job_id=job_id,
                resume_ids=all_resume_ids,
                db_session=session_obj
            )

            if ranking_result and len(ranking_result) > 0:
                save_ranking_results(ranking_result, job_id, session_obj)
                logger.info(f"Successfully ranked and saved {len(ranking_result)} resumes for job {job_id}")
        else:
            logger.warning(f"No resumes found to rank for job {job_id}")

        return jsonify({
            'success': True,
            'message': 'Application submitted successfully',
            'resume_id': resume.id,
            'job_id': job_id,
            'processing_result': processing_result
        })

    except Exception as e:
        logger.error(f"Apply for job error: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to submit application'
        }), 500
    finally:
        if 'session_obj' in locals():
            session_obj.close()

@app.route('/api/jobs/<int:job_id>/rankings', methods=['GET'])
def get_job_rankings_api(job_id):

    try:

        if not session.get('logged_in'):
            return jsonify({
                'success': False,
                'error': 'Please login first'
            }), 401

        if session.get('role') != 'recruiter':
            return jsonify({
                'success': False,
                'error': 'Access denied. Recruiter role required.'
            }), 403

        session_obj = get_database_session()
        if not session_obj:
            return jsonify({
                'success': False,
                'error': 'Database connection failed'
            }), 500

        job = session_obj.query(JobDescription).filter(
            JobDescription.id == job_id
        ).first()

        if not job:
            return jsonify({
                'success': False,
                'error': 'Job not found'
            }), 404

        rankings = session_obj.query(RankingResult).join(Resume).filter(
            RankingResult.job_id == job_id
        ).order_by(RankingResult.overall_score.desc()).all()

        rankings_data = []
        for ranking in rankings:
            resume = ranking.resume
            rankings_data.append({
                'ranking_id': ranking.id,
                'resume_id': ranking.resume_id,
                'resume_filename': resume.filename if resume else 'Unknown',
                'applicant_id': resume.applicant_id if resume else None,
                'overall_score': ranking.overall_score,
                'score_breakdown': ranking.score_breakdown,
                'rank': ranking.rank,
                'is_shortlisted': ranking.is_shortlisted,
                'ranked_at': ranking.ranked_at.isoformat() if ranking.ranked_at else None
            })

        return jsonify({
            'success': True,
            'job_id': job_id,
            'job_title': job.title,
            'rankings': rankings_data,
            'total_applicants': len(rankings_data)
        })

    except Exception as e:
        logger.error(f"Get job rankings error: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to retrieve job rankings'
        }), 500
    finally:
        if 'session_obj' in locals():
            session_obj.close()

@app.route('/api/rank-resumes', methods=['POST'])
def rank_resumes_api():

    try:

        if not session.get('logged_in'):
            return jsonify({'error': 'Authentication required'}), 401

        if session.get('role') != 'recruiter':
            return jsonify({'error': 'Access denied. Recruiter role required'}), 403

        data = request.get_json()
        if not data:
            return jsonify({'error': 'No data provided'}), 400

        job_id = data.get('job_id')
        resume_ids = data.get('resume_ids', [])

        if not job_id:
            return jsonify({'error': 'job_id is required'}), 400

        if not resume_ids or not isinstance(resume_ids, list):
            return jsonify({'error': 'resume_ids must be a non-empty list'}), 400

        db_session = get_database_session()
        if not db_session:
            return jsonify({'error': 'Database connection failed'}), 500

        try:
            job = db_session.query(JobDescription).filter(JobDescription.id == job_id).first()
            if not job:
                return jsonify({'error': f'Job with ID {job_id} not found'}), 404

            existing_resumes = db_session.query(Resume).filter(Resume.id.in_(resume_ids)).all()
            existing_resume_ids = [r.id for r in existing_resumes]

            if len(existing_resume_ids) != len(resume_ids):
                missing_ids = set(resume_ids) - set(existing_resume_ids)
                return jsonify({
                    'error': f'Resumes not found: {list(missing_ids)}'
                }), 404

            logger.info(f"Starting ranking for Job {job_id} with {len(resume_ids)} resumes")

            ranking_results = rank_resumes_for_job(job_id, resume_ids, db_session)

            save_success = save_ranking_results(ranking_results, job_id, db_session)
            if not save_success:
                logger.warning("Failed to save ranking results to database")

            ranked_resumes = []
            for result in ranking_results:
                resume_id = result['resume_id']
                score_data = result['score_data']
                rank = result['rank']

                resume = db_session.query(Resume).filter(Resume.id == resume_id).first()

                ranked_resume = {
                    'resume_id': resume_id,
                    'filename': resume.filename if resume else f'Resume_{resume_id}',
                    'overall_score': score_data['overall_score'],
                    'rank': rank,
                    'score_breakdown': score_data['score_breakdown'],
                    'is_shortlisted': rank <= 5
                }

                if 'metadata' in score_data:
                    metadata = score_data['metadata']
                    ranked_resume.update({
                        'common_skills': metadata.get('common_skills', []),
                        'common_skills_count': metadata.get('common_skills_count', 0),
                        'resume_skills_count': metadata.get('resume_skills_count', 0),
                        'job_skills_count': metadata.get('job_skills_count', 0)
                    })

                ranked_resumes.append(ranked_resume)

            logger.info(f"Successfully ranked {len(ranked_resumes)} resumes for Job {job_id}")

            return jsonify({
                'success': True,
                'data': {
                    'job_id': job_id,
                    'job_title': job.title,
                    'total_resumes': len(ranked_resumes),
                    'ranked_resumes': ranked_resumes,
                    'ranking_metadata': {
                        'algorithm_version': '1.0',
                        'ranked_at': datetime.now().isoformat(),
                        'saved_to_database': save_success
                    }
                }
            })

        finally:
            db_session.close()

    except ValueError as ve:
        logger.error(f"Validation error in ranking: {str(ve)}")
        return jsonify({'error': str(ve)}), 400

    except Exception as e:
        logger.error(f"Resume ranking error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(405)
def method_not_allowed(error):
    return jsonify({'error': 'Method not allowed'}), 405

@app.route('/api/resume/<int:resume_id>/download', methods=['GET'])
def download_resume(resume_id):

    try:

        if not session.get('logged_in'):
            return jsonify({
                'success': False,
                'error': 'Please login first'
            }), 401

        if session.get('role') != 'recruiter':
            return jsonify({
                'success': False,
                'error': 'Access denied. Recruiter role required.'
            }), 403

        session_obj = get_database_session()
        if not session_obj:
            return jsonify({
                'success': False,
                'error': 'Database connection failed'
            }), 500

        resume = session_obj.query(Resume).filter(Resume.id == resume_id).first()

        if not resume:
            return jsonify({
                'success': False,
                'error': 'Resume not found'
            }), 404

        if not os.path.exists(resume.file_path):
            return jsonify({
                'success': False,
                'error': 'Resume file not found on server'
            }), 404

        from flask import send_file
        import mimetypes

        mimetype, _ = mimetypes.guess_type(resume.filename)
        if not mimetype:
            if resume.filename.lower().endswith('.pdf'):
                mimetype = 'application/pdf'
            elif resume.filename.lower().endswith(('.docx', '.doc')):
                mimetype = 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
            else:
                mimetype = 'application/octet-stream'

        return send_file(
            resume.file_path,
            as_attachment=True,
            download_name=resume.filename,
            mimetype=mimetype
        )

    except Exception as e:
        logger.error(f"Download resume error: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to download resume'
        }), 500
    finally:
        if 'session_obj' in locals():
            session_obj.close()

@app.route('/api/jobs/<int:job_id>/export', methods=['GET'])
def export_job_rankings(job_id):

    try:

        if not session.get('logged_in'):
            return jsonify({
                'success': False,
                'error': 'Please login first'
            }), 401

        if session.get('role') != 'recruiter':
            return jsonify({
                'success': False,
                'error': 'Access denied. Recruiter role required.'
            }), 403

        export_format = request.args.get('format', 'excel').lower()
        if export_format not in ['excel', 'pdf']:
            return jsonify({
                'success': False,
                'error': 'Invalid format. Use excel or pdf'
            }), 400

        session_obj = get_database_session()
        if not session_obj:
            return jsonify({
                'success': False,
                'error': 'Database connection failed'
            }), 500

        job = session_obj.query(JobDescription).filter(JobDescription.id == job_id).first()
        if not job:
            return jsonify({
                'success': False,
                'error': 'Job not found'
            }), 404

        rankings = session_obj.query(RankingResult).join(Resume).filter(
            RankingResult.job_id == job_id
        ).order_by(RankingResult.overall_score.desc()).all()

        if not rankings:
            return jsonify({
                'success': False,
                'error': 'No rankings found for this job'
            }), 404

        if export_format == 'excel':
            return export_to_excel(job, rankings)
        else:
            return export_to_pdf(job, rankings)

    except Exception as e:
        logger.error(f"Export rankings error: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to export rankings'
        }), 500
    finally:
        if 'session_obj' in locals():
            session_obj.close()

def export_to_excel(job, rankings):

    try:
        import pandas as pd
        from io import BytesIO
        from flask import send_file

        data = []
        for i, ranking in enumerate(rankings, 1):
            resume = ranking.resume
            score_breakdown = ranking.score_breakdown or {}

            data.append({
                'Rank': i,
                'Resume Filename': resume.filename if resume else 'Unknown',
                'Applicant ID': resume.applicant_id if resume else 'N/A',
                'Overall Score': f"{ranking.overall_score * 100:.1f}%",
                'Skill Score': f"{score_breakdown.get('skill_match', 0) * 100:.1f}%",
                'Experience Score': f"{score_breakdown.get('experience_match', 0) * 100:.1f}%",
                'Category Score': f"{score_breakdown.get('category_match', 0) * 100:.1f}%",
                'Project Score': f"{score_breakdown.get('project_impact', 0) * 100:.1f}%",
                'Talent Score': f"{score_breakdown.get('talent_extra', 0) * 100:.1f}%",
                'Skill Coverage': f"{score_breakdown.get('skill_coverage', 0) * 100:.1f}%",
                'Shortlisted': 'Yes' if ranking.is_shortlisted else 'No',
                'Applied Date': ranking.ranked_at.strftime('%Y-%m-%d') if ranking.ranked_at else 'N/A',
                'Resume Skills Count': score_breakdown.get('metadata', {}).get('resume_skills_count', 0),
                'Job Skills Count': score_breakdown.get('metadata', {}).get('job_skills_count', 0),
                'Common Skills Count': score_breakdown.get('metadata', {}).get('common_skills_count', 0)
            })

        df = pd.DataFrame(data)

        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Rankings', index=False)

            job_info = pd.DataFrame([
                ['Job Title', job.title],
                ['Job ID', job.id],
                ['Total Applicants', len(rankings)],
                ['Export Date', datetime.now().strftime('%Y-%m-%d %H:%M:%S')]
            ], columns=['Field', 'Value'])

            job_info.to_excel(writer, sheet_name='Job Info', index=False)

        output.seek(0)

        filename = f"job_{job.id}_rankings_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"

        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=filename
        )

    except ImportError:
        return jsonify({
            'success': False,
            'error': 'pandas library not installed. Cannot export to Excel.'
        }), 500
    except Exception as e:
        logger.error(f"Excel export error: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to create Excel file'
        }), 500

def export_to_pdf(job, rankings):

    try:
        from reportlab.lib.pagesizes import letter, A4
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors
        from reportlab.lib.units import inch
        from io import BytesIO
        from flask import send_file

        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=16,
            spaceAfter=30,
            alignment=1
        )

        story = []

        story.append(Paragraph(f"Resume Rankings Report", title_style))
        story.append(Paragraph(f"Job: {job.title}", styles['Heading2']))
        story.append(Paragraph(f"Job ID: {job.id}", styles['Normal']))
        story.append(Paragraph(f"Total Applicants: {len(rankings)}", styles['Normal']))
        story.append(Paragraph(f"Export Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal']))
        story.append(Spacer(1, 20))

        data = [['Rank', 'Resume', 'Overall Score', 'Skill Score', 'Experience Score', 'Category Score', 'Project Score', 'Talent Score', 'Skill Coverage', 'Resume Skills', 'Job Skills', 'Common Skills', 'Shortlisted']]

        for i, ranking in enumerate(rankings, 1):
            resume = ranking.resume
            score_breakdown = ranking.score_breakdown or {}

            data.append([
                str(i),
                resume.filename[:30] + '...' if resume and len(resume.filename) > 30 else (resume.filename if resume else 'Unknown'),
                f"{ranking.overall_score * 100:.1f}%",
                f"{score_breakdown.get('skill_match', 0) * 100:.1f}%",
                f"{score_breakdown.get('experience_match', 0) * 100:.1f}%",
                f"{score_breakdown.get('category_match', 0) * 100:.1f}%",
                f"{score_breakdown.get('project_impact', 0) * 100:.1f}%",
                f"{score_breakdown.get('talent_extra', 0) * 100:.1f}%",
                f"{score_breakdown.get('skill_coverage', 0) * 100:.1f}%",
                str(score_breakdown.get('metadata', {}).get('resume_skills_count', 0)),
                str(score_breakdown.get('metadata', {}).get('job_skills_count', 0)),
                str(score_breakdown.get('metadata', {}).get('common_skills_count', 0)),
                'Yes' if ranking.is_shortlisted else 'No'
            ])

        col_widths = [0.3*inch, 1.2*inch, 0.6*inch, 0.6*inch, 0.6*inch, 0.6*inch, 0.6*inch, 0.6*inch, 0.6*inch, 0.5*inch, 0.5*inch, 0.5*inch, 0.6*inch]
        table = Table(data, colWidths=col_widths)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 8),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 7),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
        ]))

        story.append(table)

        doc.build(story)
        buffer.seek(0)

        filename = f"job_{job.id}_rankings_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"

        return send_file(
            buffer,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=filename
        )

    except ImportError:
        return jsonify({
            'success': False,
            'error': 'reportlab library not installed. Cannot export to PDF.'
        }), 500
    except Exception as e:
        logger.error(f"PDF export error: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to create PDF file'
        }), 500

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':

    os.makedirs(UPLOAD_FOLDER, exist_ok=True)

    logger.info("Starting AI Resume Ranker API Server...")
    logger.info(f"Upload folder: {UPLOAD_FOLDER}")
    logger.info(f"Allowed file extensions: {ALLOWED_EXTENSIONS}")

    try:
        logger.info("🔧 Initializing database connection...")

        db_initialized = initialize_database(trusted_connection=False, echo=False)
        if db_initialized:
            logger.info("📊 Creating database tables if not exist...")
            from config.database_config import engine
            create_all_tables(engine)
            logger.info("✅ Database setup completed!")
        else:
            logger.error("❌ Failed to initialize database connection!")
    except Exception as e:
        logger.error(f"❌ Database initialization error: {str(e)}")
        logger.warning("⚠️ Continuing without database connection...")

    app.run(
        host='0.0.0.0',
        port=5001,
        debug=True
    )