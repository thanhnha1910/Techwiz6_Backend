#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import re
import logging
from typing import Dict, List, Set, Optional, Tuple
from collections import defaultdict
import nltk
from nltk.tokenize import sent_tokenize, word_tokenize
from nltk.corpus import stopwords

logger = logging.getLogger(__name__)

PROFICIENCY_PATTERNS = {
    'expert': [
        r'expert\s+(?:in|with|at)\s+(\w+)',
        r'(\w+)\s+expert',
        r'mastery\s+(?:of|in)\s+(\w+)',
        r'advanced\s+proficiency\s+(?:in|with)\s+(\w+)',
        r'deep\s+expertise\s+(?:in|with)\s+(\w+)'
    ],
    'advanced': [
        r'advanced\s+(\w+)',
        r'(\w+)\s+advanced',
        r'proficient\s+(?:in|with)\s+(\w+)',
        r'strong\s+(?:knowledge|skills?)\s+(?:in|with|of)\s+(\w+)',
        r'extensive\s+experience\s+(?:in|with)\s+(\w+)'
    ],
    'intermediate': [
        r'intermediate\s+(\w+)',
        r'(\w+)\s+intermediate',
        r'working\s+knowledge\s+(?:of|in)\s+(\w+)',
        r'familiar\s+with\s+(\w+)',
        r'experience\s+(?:in|with)\s+(\w+)'
    ],
    'beginner': [
        r'basic\s+(\w+)',
        r'(\w+)\s+basic',
        r'beginner\s+(?:in|with)\s+(\w+)',
        r'learning\s+(\w+)',
        r'introduction\s+to\s+(\w+)'
    ]
}

SKILL_EXPERIENCE_PATTERNS = [
    r'(\d+)\+?\s*(?:years?|yrs?)\s*(?:of\s*)?(?:experience\s*)?(?:in|with|using)\s+(\w+)',
    r'(\w+)\s*[:-]\s*(\d+)\+?\s*(?:years?|yrs?)',
    r'(\d+)\+?\s*(?:years?|yrs?)\s+(\w+)\s*(?:experience|development|programming)',
    r'(?:using|worked\s+with)\s+(\w+)\s+for\s+(\d+)\+?\s*(?:years?|yrs?)'
]

CRITICAL_SKILLS = {
    'python': 1.5, 'java': 1.5, 'javascript': 1.5, 'react': 1.4, 'node.js': 1.4,
    'sql': 1.3, 'aws': 1.4, 'docker': 1.3, 'kubernetes': 1.4, 'machine learning': 1.5,
    'data science': 1.5, 'artificial intelligence': 1.5, 'deep learning': 1.5,
    'tensorflow': 1.4, 'pytorch': 1.4, 'spring boot': 1.3, 'microservices': 1.3
}

PROFICIENCY_WEIGHTS = {
    'expert': 1.0,
    'advanced': 0.8,
    'intermediate': 0.6,
    'beginner': 0.3,
    'unknown': 0.5
}

def extract_skill_proficiency(text: str, skill: str) -> Tuple[str, float, str]:

    if not text or not skill:
        return 'unknown', 0.0, ''

    text_lower = text.lower()
    skill_lower = skill.lower()

    proficiency_level = 'unknown'
    context_sentences = []

    sentences = sent_tokenize(text)

    for sentence in sentences:
        sentence_lower = sentence.lower()
        if skill_lower in sentence_lower:
            context_sentences.append(sentence.strip())

            for level, patterns in PROFICIENCY_PATTERNS.items():
                for pattern in patterns:
                    if re.search(pattern.replace('(\\w+)', f'({re.escape(skill_lower)})'), sentence_lower):
                        proficiency_level = level
                        break
                if proficiency_level != 'unknown':
                    break

    years_experience = 0.0
    for pattern in SKILL_EXPERIENCE_PATTERNS:
        matches = re.findall(pattern, text_lower)
        for match in matches:
            if isinstance(match, tuple) and len(match) == 2:
                years_str, skill_match = match
                if skill_lower in skill_match or skill_match in skill_lower:
                    try:
                        years_experience = max(years_experience, float(years_str))
                    except ValueError:
                        continue
            elif skill_lower in str(match):
                try:
                    years_experience = max(years_experience, float(re.findall(r'\d+', str(match))[0]))
                except (ValueError, IndexError):
                    continue

    context = ' | '.join(context_sentences[:3])

    return proficiency_level, years_experience, context

def calculate_advanced_skill_score(resume_skills: Dict[str, Dict], job_skills: Set[str]) -> float:

    if not job_skills:
        return 0.5

    if not resume_skills:
        return 0.0

    total_weighted_score = 0.0
    total_job_weight = 0.0
    matched_skills = 0

    clean_job_skills = {skill.lower().strip() for skill in job_skills}
    clean_resume_skills = {skill.lower().strip(): data for skill, data in resume_skills.items()}

    for job_skill in clean_job_skills:

        skill_weight = CRITICAL_SKILLS.get(job_skill, 1.0)
        total_job_weight += skill_weight

        skill_data = None
        for resume_skill, data in clean_resume_skills.items():
            if job_skill == resume_skill or _is_fuzzy_match(job_skill, resume_skill):
                skill_data = data
                matched_skills += 1
                break

        if skill_data:

            proficiency_weight = PROFICIENCY_WEIGHTS.get(skill_data.get('proficiency_level', 'unknown'), 0.5)
            confidence_score = skill_data.get('confidence_score', 0.8)
            years_experience = skill_data.get('years_experience', 0.0)

            experience_bonus = min(0.3, years_experience * 0.05)

            skill_score = (proficiency_weight * 0.6 + confidence_score * 0.3 + experience_bonus * 0.1)

            weighted_score = skill_score * skill_weight
            total_weighted_score += weighted_score

    base_score = total_weighted_score / total_job_weight if total_job_weight > 0 else 0.0

    if matched_skills >= len(clean_job_skills):

        base_score += 0.2

        extra_skills = len(clean_resume_skills) - matched_skills
        if extra_skills > 0:
            extra_bonus = min(0.3, extra_skills * 0.05)
            base_score += extra_bonus

    return min(2.0, base_score)

def _is_fuzzy_match(skill1: str, skill2: str, threshold: float = 0.8) -> bool:

    if len(skill1) < 3 or len(skill2) < 3:
        return False

    if skill1 in skill2 or skill2 in skill1:
        return True

    synonyms = {
        'js': 'javascript',
        'ts': 'typescript',
        'py': 'python',
        'ml': 'machine learning',
        'ai': 'artificial intelligence',
        'k8s': 'kubernetes',
        'react.js': 'react',
        'vue.js': 'vue',
        'node.js': 'nodejs'
    }

    skill1_normalized = synonyms.get(skill1, skill1)
    skill2_normalized = synonyms.get(skill2, skill2)

    return skill1_normalized == skill2_normalized

def analyze_resume_skills_advanced(resume_text: str, extracted_skills: Set[str]) -> Dict[str, Dict]:

    advanced_skills = {}

    for skill in extracted_skills:
        proficiency_level, years_experience, context = extract_skill_proficiency(resume_text, skill)

        advanced_skills[skill] = {
            'proficiency_level': proficiency_level,
            'years_experience': years_experience,
            'confidence_score': 0.8,
            'context': context
        }

    return advanced_skills

if __name__ == '__main__':

    sample_text = """
    I have 5 years of experience in Python programming and am an expert in machine learning.
    Advanced knowledge of React and 3 years working with Node.js.
    Familiar with Docker and basic understanding of Kubernetes.
    """

    skills = {'python', 'machine learning', 'react', 'node.js', 'docker', 'kubernetes'}
    result = analyze_resume_skills_advanced(sample_text, skills)

    for skill, data in result.items():
        print(f"{skill}: {data}")