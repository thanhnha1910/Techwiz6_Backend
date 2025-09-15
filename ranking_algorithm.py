#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import logging
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_

from models import (
    Resume, JobDescription, ExtractedSkill, JobRequirement, 
    RankingResult, User
)
from config.database_config import initialize_database, get_database_session

from classification_service import get_classification_service
from skill_filter import calculate_improved_skill_similarity, get_skill_improvement_suggestions
from advanced_skill_analyzer import analyze_resume_skills_advanced, calculate_advanced_skill_score
from advanced_experience_analyzer import calculate_advanced_experience_score
from semantic_category_analyzer import calculate_advanced_category_match
from project_impact_analyzer import calculate_project_impact_score
from talent_extra_analyzer import calculate_talent_extra_score
from dynamic_weights_calculator import calculate_dynamic_weights, get_weight_explanation

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def calculate_perfect_match_score_no_experience(
    matched_skills: int,
    total_job_skills: int,
    critical_skills_matched: int = 0,
    total_critical_skills: int = 0
) -> float:
    """
    Tính điểm match CV - Job khi job KHÔNG yêu cầu kinh nghiệm
    Tổng điểm max = 1.0
    """
    # Skill score với smoothing để job ít skill không quá nhạy
    alpha = 0.5
    skill_score = (matched_skills + alpha) / (total_job_skills + alpha)
    skill_score = min(skill_score, 1.0)

    # Critical skill bonus (tối đa 0.1)
    if total_critical_skills > 0:
        critical_ratio = critical_skills_matched / total_critical_skills
        critical_bonus = min(0.1, critical_ratio * 0.1)
    else:
        critical_bonus = 0.0

    # Tổng điểm = skill + critical bonus
    overall_score = skill_score + critical_bonus
    overall_score = min(overall_score, 1.0)

    return round(overall_score, 3)

def calculate_match_score(resume_id: int, job_id: int, db_session: Session) -> Dict[str, Any]:

    try:

        resume = db_session.query(Resume).filter(Resume.id == resume_id).first()
        if not resume:
            raise ValueError(f"Resume với ID {resume_id} không tồn tại")

        job = db_session.query(JobDescription).filter(JobDescription.id == job_id).first()
        if not job:
            raise ValueError(f"Job Description với ID {job_id} không tồn tại")

        logger.info(f"Tính toán match score cho Resume {resume_id} và Job {job_id}")

        resume_skills_query = db_session.query(ExtractedSkill.skill_name).filter(
            ExtractedSkill.resume_id == resume_id
        )
        resume_skills = {skill.skill_name.lower().strip() for skill in resume_skills_query.all()}

        job_skills_query = db_session.query(JobRequirement.entity_value).filter(
            and_(
                JobRequirement.job_id == job_id,
                JobRequirement.entity_type == 'SKILL'
            )
        )
        job_skills = {skill.entity_value.lower().strip() for skill in job_skills_query.all()}

        logger.debug(f"Resume skills: {resume_skills}")
        logger.debug(f"Job required skills: {job_skills}")

        # Kiểm tra xem job có yêu cầu kinh nghiệm không
        experience_requirements = db_session.query(JobRequirement.entity_value).filter(
            and_(
                JobRequirement.job_id == job_id,
                JobRequirement.entity_type == 'EXPERIENCE'
            )
        ).all()
        
        has_experience_requirement = bool(experience_requirements)
        
        # Nếu job không yêu cầu kinh nghiệm, sử dụng hàm tính điểm mới
        if not has_experience_requirement:
            # Tính matched skills
            matched_skills = len(resume_skills.intersection(job_skills))
            total_job_skills = len(job_skills)
            
            # Tính critical skills
            critical_skills = {'python', 'java', 'javascript', 'react', 'node.js', 'sql', 'aws', 'docker'}
            critical_job_skills = job_skills.intersection(critical_skills)
            critical_skills_matched = len(resume_skills.intersection(critical_job_skills))
            total_critical_skills = len(critical_job_skills)
            
            overall_score = calculate_perfect_match_score_no_experience(
                matched_skills, total_job_skills, critical_skills_matched, total_critical_skills
            )
            
            result = {
                "overall_score": overall_score,
                "score_breakdown": {
                    "skill_match": round((matched_skills + 0.5) / (total_job_skills + 0.5), 3),
                    "critical_bonus": round(min(0.1, (critical_skills_matched / total_critical_skills * 0.1)) if total_critical_skills > 0 else 0.0, 3),
                    "experience_match": 0.0,  # Không có yêu cầu kinh nghiệm
                    "category_match": 0.0,
                    "skill_coverage": round(matched_skills / total_job_skills if total_job_skills > 0 else 0.0, 3)
                },
                "metadata": {
                    "resume_skills_count": len(resume_skills),
                    "job_skills_count": len(job_skills),
                    "common_skills_count": matched_skills,
                    "common_skills": list(resume_skills.intersection(job_skills)),
                    "critical_skills_matched": critical_skills_matched,
                    "total_critical_skills": total_critical_skills,
                    "no_experience_required": True
                }
            }
            
            logger.info(f"Match score calculated (no experience): {overall_score:.3f}")
            return result

        # Logic cũ cho job có yêu cầu kinh nghiệm
        skill_match_score = calculate_weighted_skill_match(job_skills, resume_skills, None, resume.extracted_text or "")

        experience_match_score = calculate_experience_match(resume_id, job_id, db_session)

        category_match_score = calculate_category_match(resume_id, job_id, db_session)

        skill_coverage_score = calculate_skill_coverage(resume_skills, job_skills)

        project_impact_score = 0.0
        if resume.extracted_text:
            try:
                project_result = calculate_project_impact_score(
                    resume.extracted_text, 
                    job.full_text if job else None
                )
                project_impact_score = project_result['overall_score']
                logger.debug(f"Project impact score for resume {resume_id}: {project_impact_score:.3f}")
            except Exception as e:
                logger.warning(f"Project impact analysis failed for resume {resume_id}: {e}")

        talent_extra_score = 0.0
        if resume.extracted_text:
            try:

                job_domain = None
                if job and job.category:
                    job_domain = job.category.lower()

                talent_result = calculate_talent_extra_score(
                    resume.extracted_text, 
                    job_domain
                )
                talent_extra_score = talent_result['overall_score']
                logger.debug(f"Talent extra score for resume {resume_id}: {talent_extra_score:.3f}")
            except Exception as e:
                logger.warning(f"Talent extra analysis failed for resume {resume_id}: {e}")

        skill_weight = 0.6
        category_weight = 0.2
        experience_weight = 0.2

        logger.debug(f"New scoring formula applied - Skills: {skill_weight}, Category: {category_weight}, Experience: {experience_weight}")

        overall_score = (
            skill_match_score * skill_weight +
            category_match_score * category_weight +
            experience_match_score * experience_weight
        )

        bonus_score = 0.0
        if project_impact_score > 0.8:
            bonus_score += 0.05
        if talent_extra_score > 0.8:
            bonus_score += 0.05

        overall_score += bonus_score

        overall_score = max(0.0, min(1.0, overall_score))

        result = {
            "overall_score": round(overall_score, 3),
            "score_breakdown": {
                "skill_match": round(skill_match_score, 3),
                "category_match": round(category_match_score, 3),
                "experience_match": round(experience_match_score, 3),
                "skill_coverage": round(skill_coverage_score, 3),
                "project_impact": round(project_impact_score, 3),
                "talent_extra": round(talent_extra_score, 3),
                "skill_weight": skill_weight,
                "category_weight": category_weight,
                "experience_weight": experience_weight
            },
            "metadata": {
                "resume_skills_count": len(resume_skills),
                "job_skills_count": len(job_skills),
                "common_skills_count": len(resume_skills.intersection(job_skills)),
                "common_skills": list(resume_skills.intersection(job_skills)),
                "no_experience_required": False
            }
        }

        logger.info(f"Match score calculated: {overall_score:.3f}")
        return result

    except Exception as e:
        logger.error(f"Lỗi khi tính toán match score: {str(e)}")
        raise

def calculate_jaccard_similarity(set1: set, set2: set) -> float:

    if not set1 and not set2:
        return 0.0

    if not set1 or not set2:
        return 0.0

    intersection = len(set1.intersection(set2))
    union = len(set1.union(set2))

    return intersection / union if union > 0 else 0.0

def calculate_weighted_skill_match(job_skills: set, resume_skills: set, critical_skills: set = None, resume_text: str = "") -> float:

    if not job_skills:
        return 0.5

    if not resume_skills:
        return 0.0

    if critical_skills is None:
        critical_skills = {'python', 'java', 'javascript', 'react', 'node.js', 'sql', 'aws', 'docker'}

    if resume_text and len(resume_text.strip()) > 50:
        try:

            advanced_skills = analyze_resume_skills_advanced(resume_text, resume_skills)

            advanced_score = calculate_advanced_skill_score(advanced_skills, job_skills)

            critical_job_skills = job_skills.intersection(critical_skills)
            if critical_job_skills:
                critical_resume_skills = resume_skills.intersection(critical_skills)
                critical_match_ratio = len(critical_resume_skills) / len(critical_job_skills)
                critical_bonus = critical_match_ratio * 0.2
                advanced_score += critical_bonus

            final_score = min(2.0, advanced_score)
            logger.debug(f"Advanced skill match calculation: {final_score:.3f}")
            return final_score

        except Exception as e:
            logger.warning(f"Advanced skill analysis failed: {e}. Falling back to basic analysis.")

    base_score = calculate_improved_skill_similarity(resume_skills, job_skills)

    critical_job_skills = job_skills.intersection(critical_skills)
    if critical_job_skills:
        critical_score = calculate_improved_skill_similarity(resume_skills, critical_job_skills)
        critical_bonus = critical_score * 0.3
    else:
        critical_bonus = 0.0

    final_score = min(1.0, base_score + critical_bonus)

    intersection = resume_skills.intersection(job_skills)
    logger.debug(f"Improved skill match calculation: {len(intersection)} exact matches out of {len(job_skills)} required")
    logger.debug(f"Base score: {base_score:.3f}, Final score: {final_score:.3f}")

    return final_score

def calculate_skill_coverage(resume_skills: set, job_skills: set) -> float:

    if not job_skills:
        return 1.0

    if not resume_skills:
        return 0.0

    matched_skills = resume_skills.intersection(job_skills)
    coverage_ratio = len(matched_skills) / len(job_skills)

    return coverage_ratio

def extract_years_of_experience(text: str) -> int:

    if not text:
        return None

    import re

    patterns = [
        r'(\d+)\+?\s*(?:years?|yrs?)\s*(?:of\s*)?(?:experience|exp)',
        r'(?:experience|exp)\s*:?\s*(\d+)\+?\s*(?:years?|yrs?)',
        r'(\d+)\+?\s*(?:years?|yrs?)\s*(?:in|with)',
        r'(?:over|more than|above)\s*(\d+)\s*(?:years?|yrs?)',
        r'(\d+)\s*to\s*(\d+)\s*(?:years?|yrs?)',
        r'(\d+)-(\d+)\s*(?:years?|yrs?)',
    ]

    text_lower = text.lower()

    for pattern in patterns:
        matches = re.findall(pattern, text_lower)
        if matches:
            if isinstance(matches[0], tuple):

                return min(int(matches[0][0]), int(matches[0][1]))
            else:

                return int(matches[0])

    return None

def calculate_category_match(resume_id: int, job_id: int, db_session: Session) -> float:

    try:

        resume = db_session.query(Resume).filter(Resume.id == resume_id).first()
        job = db_session.query(JobDescription).filter(JobDescription.id == job_id).first()

        if not resume or not job:
            logger.warning(f"Resume {resume_id} hoặc Job {job_id} không tồn tại")
            return 0.0

        classification_service = get_classification_service()

        if not classification_service.is_loaded:
            logger.warning("Classification service chưa được load")
            return 0.5

        resume_category_result = classification_service.predict_from_text(resume.extracted_text or "")

        if not resume_category_result:
            logger.warning(f"Không thể predict category cho Resume {resume_id}")
            return 0.5

        resume_category, resume_confidence = resume_category_result

        job_text = f"{job.title} {job.full_text}" if job.title and job.full_text else ""
        job_category_result = classification_service.predict_from_text(job_text)

        if not job_category_result:
            logger.warning(f"Không thể predict category cho Job {job_id}")
            return 0.5

        job_category, job_confidence = job_category_result

        logger.debug(f"Resume category: {resume_category} (confidence: {resume_confidence:.3f})")
        logger.debug(f"Job category: {job_category} (confidence: {job_confidence:.3f})")

        if (resume.extracted_text and len(resume.extracted_text.strip()) > 100 and 
            job_text and len(job_text.strip()) > 50):
            try:
                result = calculate_advanced_category_match(
                    job_text, resume.extracted_text, job_category, resume_category
                )
                category_score = result['overall_score']
                logger.debug(f"Advanced category analysis: {category_score:.3f}")
                return min(1.0, category_score)
            except Exception as e:
                logger.warning(f"Advanced category analysis failed: {e}. Using basic analysis.")

        if resume_category == job_category:

            base_score = 1.0
            confidence_factor = (resume_confidence + job_confidence) / 2
            category_score = base_score * confidence_factor
        else:

            category_score = 0.1

        category_score = max(0.0, min(1.0, category_score))

        logger.info(f"Category match score: {category_score:.3f} (Resume: {resume_category}, Job: {job_category})")

        return category_score

    except Exception as e:
        logger.error(f"Lỗi khi tính category match: {str(e)}")
        return 0.5

def calculate_experience_match(resume_id: int, job_id: int, db_session: Session) -> float:

    try:

        resume = db_session.query(Resume).filter(Resume.id == resume_id).first()
        job = db_session.query(JobDescription).filter(JobDescription.id == job_id).first()

        if not resume or not job:
            return 0.5

        resume_experience_years = extract_years_of_experience(resume.extracted_text or "")
        if resume_experience_years is None:
            resume_experience_years = 0.0

        if (resume.extracted_text and len(resume.extracted_text.strip()) > 100 and 
            job.full_text and job.title):
            try:

                advanced_result = calculate_advanced_experience_score(
                    job.full_text or "",
                    job.title or "",
                    resume_experience_years,
                    resume.extracted_text or ""
                )

                advanced_score = advanced_result['overall_score']
                logger.debug(f"Advanced experience analysis: {advanced_score:.3f}")
                logger.debug(f"Domain similarity: {advanced_result['domain_similarity']:.3f}")
                logger.debug(f"Level match: {advanced_result['level_match_score']:.3f}")

                return min(1.0, advanced_score)

            except Exception as e:
                logger.warning(f"Advanced experience analysis failed: {e}. Falling back to basic analysis.")

        experience_requirements = db_session.query(JobRequirement.entity_value).filter(
            and_(
                JobRequirement.job_id == job_id,
                JobRequirement.entity_type == 'EXPERIENCE'
            )
        ).all()

        job_experience = None
        if experience_requirements:
            for req in experience_requirements:
                years = extract_years_of_experience(req.entity_value)
                if years is not None:
                    job_experience = years
                    break

        if job_experience is None:
            return 0.8

        experience_diff = resume_experience_years - job_experience

        if experience_diff >= 0:

            if experience_diff <= 2:
                return 1.0
            elif experience_diff <= 5:
                return 0.9
            elif experience_diff <= 10:
                return 0.7
            else:
                return 0.5
        else:

            experience_gap = abs(experience_diff)
            if experience_gap <= 1:
                return 0.8
            elif experience_gap <= 2:
                return 0.6
            elif experience_gap <= 3:
                return 0.4
            else:
                return 0.2

    except Exception as e:
        logger.warning(f"Lỗi khi tính experience match: {str(e)}")
        return 0.5

def rank_resumes_for_job(job_id: int, resume_ids: List[int], db_session: Session) -> List[Dict[str, Any]]:

    logger.info(f"Bắt đầu xếp hạng {len(resume_ids)} CV cho Job {job_id} (optimized)")

    if not resume_ids:
        logger.warning("Không có CV nào để xếp hạng")
        return []

    try:

        job = db_session.query(JobDescription).filter(JobDescription.id == job_id).first()
        if not job:
            logger.error(f"Job Description với ID {job_id} không tồn tại")
            return []

        resumes = db_session.query(Resume).filter(Resume.id.in_(resume_ids)).all()
        existing_resume_ids = {r.id for r in resumes}

        all_resume_skills = db_session.query(ExtractedSkill).filter(
            ExtractedSkill.resume_id.in_(resume_ids)
        ).all()

        job_requirements = db_session.query(JobRequirement).filter(
            JobRequirement.job_id == job_id
        ).all()

        resume_skills_map = {}
        for skill in all_resume_skills:
            if skill.resume_id not in resume_skills_map:
                resume_skills_map[skill.resume_id] = set()
            resume_skills_map[skill.resume_id].add(skill.skill_name.lower().strip())

        job_skills = {req.entity_value.lower().strip() for req in job_requirements if req.entity_type == 'SKILL'}

        logger.info(f"Loaded data: {len(resumes)} resumes, {len(all_resume_skills)} skills, {len(job_requirements)} job requirements")

        results = []

        for resume_id in resume_ids:
            try:
                if resume_id not in existing_resume_ids:
                    logger.warning(f"Resume {resume_id} không tồn tại, bỏ qua")
                    continue

                resume_skills = resume_skills_map.get(resume_id, set())

                if job_skills and resume_skills:
                    skill_match_score = calculate_jaccard_similarity(resume_skills, job_skills)
                else:
                    skill_match_score = 0.0

                experience_match_score = calculate_experience_match(resume_id, job_id, db_session)

                overall_score = min(1.0, (skill_match_score * 0.7) + (experience_match_score * 0.3))

                score_data = {
                    'overall_score': round(overall_score, 4),
                    'score_breakdown': {
                        'skill_match': round(skill_match_score, 4),
                        'experience_match': round(experience_match_score, 4)
                    },
                    'skill_details': {
                        'resume_skills_count': len(resume_skills),
                        'job_skills_count': len(job_skills),
                        'matched_skills': len(resume_skills.intersection(job_skills)) if resume_skills and job_skills else 0
                    }
                }

                results.append({
                    'resume_id': resume_id,
                    'score_data': score_data
                })

            except Exception as e:
                logger.error(f"Lỗi khi tính điểm cho Resume {resume_id}: {str(e)}")

                results.append({
                    'resume_id': resume_id,
                    'score_data': {
                        'overall_score': 0.0,
                        'score_breakdown': {'skill_match': 0.0, 'experience_match': 0.0},
                        'error': str(e)
                    }
                })

    except Exception as e:
        logger.error(f"Lỗi trong quá trình batch processing: {str(e)}")

        results = []
        for resume_id in resume_ids:
            try:
                score_data = calculate_match_score(resume_id, job_id, db_session)
                results.append({
                    'resume_id': resume_id,
                    'score_data': score_data
                })
            except Exception as e:
                logger.error(f"Lỗi khi tính điểm cho Resume {resume_id}: {str(e)}")
                results.append({
                    'resume_id': resume_id,
                    'score_data': {
                        'overall_score': 0.0,
                        'score_breakdown': {'skill_match': 0.0, 'experience_match': 0.0},
                        'error': str(e)
                    }
                })

    results.sort(key=lambda x: x['score_data']['overall_score'], reverse=True)

    for i, result in enumerate(results, 1):
        result['rank'] = i

    if results:
        logger.info(f"Hoàn thành xếp hạng. Top CV: Resume {results[0]['resume_id']} với điểm {results[0]['score_data']['overall_score']:.3f}")
    else:
        logger.info("Không có CV nào để xếp hạng")

    return results

def save_ranking_results(ranking_results: List[Dict[str, Any]], job_id: int, db_session: Session, algorithm_version: str = "1.0") -> bool:

    try:

        db_session.query(RankingResult).filter(RankingResult.job_id == job_id).delete()

        for result in ranking_results:
            ranking_record = RankingResult(
                resume_id=result['resume_id'],
                job_id=job_id,
                overall_score=result['score_data']['overall_score'],
                score_breakdown=result['score_data'].get('score_breakdown', {}),
                rank=result['rank'],
                is_shortlisted=result['rank'] <= 5,
                ranked_at=datetime.utcnow(),
                algorithm_version=algorithm_version
            )
            db_session.add(ranking_record)

        db_session.commit()
        logger.info(f"Đã lưu {len(ranking_results)} kết quả ranking vào database")
        return True

    except Exception as e:
        logger.error(f"Lỗi khi lưu ranking results: {str(e)}")
        db_session.rollback()
        return False

if __name__ == '__main__':
    """
    Ranking Algorithm module - can be imported and used by other modules
    """
    pass