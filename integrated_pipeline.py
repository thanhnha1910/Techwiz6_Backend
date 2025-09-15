#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime

from text_extraction import extract_text_from_file, validate_extracted_text
from nlp_pipeline import process_nlp_with_nltk, validate_nlp_output, get_nlp_stats
from skill_extraction import extract_skills_from_cv
from ranking_algorithm import calculate_match_score

logger = logging.getLogger(__name__)

class IntegratedResumeProcessor:

    def __init__(self, db_session=None):

        self.db_session = db_session
        self.processing_stats = {
            'total_processed': 0,
            'successful': 0,
            'failed': 0,
            'errors': []
        }

    def process_resume(self, file_path: str, user_id: Optional[int] = None) -> Dict[str, Any]:

        logger.info(f"Starting integrated processing for: {file_path}")

        result = {
            'file_path': file_path,
            'user_id': user_id,
            'timestamp': datetime.now().isoformat(),
            'success': False,
            'text_extraction': {},
            'nlp_processing': {},
            'skill_extraction': {},
            'errors': []
        }

        try:

            logger.info("Step 1: Extracting text from file...")
            extracted_text = extract_text_from_file(file_path)

            if not extracted_text:
                raise ValueError("Failed to extract text from file")

            text_validation = validate_extracted_text(extracted_text)

            result['text_extraction'] = {
                'success': True,
                'text_length': len(extracted_text),
                'validation': text_validation,
                'preview': extracted_text[:200] + '...' if len(extracted_text) > 200 else extracted_text
            }

            logger.info("Step 2: Processing with NLP pipeline...")
            nlp_result = process_nlp_with_nltk(extracted_text)

            if not nlp_result:
                raise ValueError("NLP processing failed")

            nlp_validation = validate_nlp_output(nlp_result)
            nlp_stats = get_nlp_stats(nlp_result)

            result['nlp_processing'] = {
                'success': True,
                'validation': nlp_validation,
                'stats': nlp_stats,
                'entities': nlp_result.get('entities', []),
                'keywords': nlp_result.get('keywords', [])
            }

            logger.info("Step 3: Extracting skills...")
            extracted_skills = extract_skills_from_cv(file_path, self.db_session)

            if not extracted_skills:
                logger.warning("No skills extracted from CV")
                extracted_skills = {}

            result['skill_extraction'] = {
                'success': True,
                'skills': extracted_skills,
                'total_skills': sum(len(skills) for skills in extracted_skills.values())
            }

            result['success'] = True
            self.processing_stats['successful'] += 1

            logger.info(f"Successfully processed resume: {file_path}")

        except Exception as e:
            error_msg = f"Error processing resume {file_path}: {str(e)}"
            logger.error(error_msg)
            result['errors'].append(error_msg)
            self.processing_stats['failed'] += 1
            self.processing_stats['errors'].append(error_msg)

        finally:
            self.processing_stats['total_processed'] += 1

        return result

    def process_multiple_resumes(self, file_paths: List[str], user_id: Optional[int] = None) -> List[Dict[str, Any]]:

        logger.info(f"Processing {len(file_paths)} resume files...")

        results = []
        for file_path in file_paths:
            result = self.process_resume(file_path, user_id)
            results.append(result)

        logger.info(f"Completed processing {len(file_paths)} files")
        logger.info(f"Success rate: {self.processing_stats['successful']}/{self.processing_stats['total_processed']}")

        return results

    def get_processing_stats(self) -> Dict[str, Any]:

        return self.processing_stats.copy()

    def reset_stats(self):

        self.processing_stats = {
            'total_processed': 0,
            'successful': 0,
            'failed': 0,
            'errors': []
        }

def process_single_resume(file_path: str, db_session=None, user_id: Optional[int] = None) -> Dict[str, Any]:

    processor = IntegratedResumeProcessor(db_session)
    return processor.process_resume(file_path, user_id)

def process_resume_for_job_matching(file_path: str, job_requirements: Dict[str, Any], db_session=None) -> Dict[str, Any]:

    logger.info(f"Processing resume for job matching: {file_path}")

    result = process_single_resume(file_path, db_session)

    if result['success']:
        try:

            resume_skills = set()
            for category_skills in result['skill_extraction']['skills'].values():
                resume_skills.update(category_skills)

            job_skills = set(job_requirements.get('required_skills', []))

            match_score = calculate_match_score(
                resume_skills=resume_skills,
                job_skills=job_skills,
                experience_years=0,
                education_level='bachelor',
                job_requirements=job_requirements
            )

            result['job_matching'] = {
                'success': True,
                'match_score': match_score,
                'resume_skills': list(resume_skills),
                'job_skills': list(job_skills),
                'matched_skills': list(resume_skills.intersection(job_skills)),
                'missing_skills': list(job_skills - resume_skills)
            }

            logger.info(f"Job matching score: {match_score:.3f}")

        except Exception as e:
            error_msg = f"Error calculating job match: {str(e)}"
            logger.error(error_msg)
            result['job_matching'] = {
                'success': False,
                'error': error_msg
            }

    return result

def validate_processing_result(result: Dict[str, Any]) -> bool:

    required_keys = ['file_path', 'timestamp', 'success', 'text_extraction', 'nlp_processing', 'skill_extraction']

    for key in required_keys:
        if key not in result:
            logger.error(f"Missing required key in result: {key}")
            return False

    if result['success']:

        if not all([
            result['text_extraction'].get('success', False),
            result['nlp_processing'].get('success', False),
            result['skill_extraction'].get('success', False)
        ]):
            logger.error("Result marked as successful but processing steps failed")
            return False

    return True

def get_processing_summary(results: List[Dict[str, Any]]) -> Dict[str, Any]:

    total = len(results)
    successful = sum(1 for r in results if r.get('success', False))
    failed = total - successful

    all_errors = []
    for result in results:
        all_errors.extend(result.get('errors', []))

    text_lengths = []
    total_skills = []

    for result in results:
        if result.get('success', False):
            text_len = result.get('text_extraction', {}).get('text_length', 0)
            if text_len > 0:
                text_lengths.append(text_len)

            skill_count = result.get('skill_extraction', {}).get('total_skills', 0)
            total_skills.append(skill_count)

    summary = {
        'total_files': total,
        'successful': successful,
        'failed': failed,
        'success_rate': (successful / total * 100) if total > 0 else 0,
        'average_text_length': sum(text_lengths) / len(text_lengths) if text_lengths else 0,
        'average_skills_extracted': sum(total_skills) / len(total_skills) if total_skills else 0,
        'total_errors': len(all_errors),
        'unique_errors': len(set(all_errors))
    }

    return summary