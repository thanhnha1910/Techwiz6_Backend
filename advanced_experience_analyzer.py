#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import re
import logging
from typing import Dict, List, Set, Optional, Tuple, Any
from collections import defaultdict
import nltk
from nltk.tokenize import sent_tokenize, word_tokenize
from nltk.corpus import stopwords
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

logger = logging.getLogger(__name__)

JOB_LEVEL_PATTERNS = {
    'intern': [
        r'intern(?:ship)?',
        r'trainee',
        r'student\s+(?:worker|assistant)',
        r'entry\s+level'
    ],
    'junior': [
        r'junior\s+(?:developer|engineer|analyst|consultant)',
        r'(?:developer|engineer|analyst)\s+(?:i|1)',
        r'associate\s+(?:developer|engineer|analyst)',
        r'entry\s+level\s+(?:developer|engineer)',
        r'graduate\s+(?:developer|engineer)'
    ],
    'mid': [
        r'(?:developer|engineer|analyst|consultant)\s+(?:ii|2)',
        r'(?:software|web|backend|frontend)\s+(?:developer|engineer)',
        r'(?:data|business)\s+analyst',
        r'(?:full\s+stack|fullstack)\s+developer',
        r'(?:mobile|ios|android)\s+developer'
    ],
    'senior': [
        r'senior\s+(?:developer|engineer|analyst|consultant|specialist)',
        r'(?:developer|engineer|analyst)\s+(?:iii|3)',
        r'lead\s+(?:developer|engineer)',
        r'principal\s+(?:developer|engineer)',
        r'staff\s+(?:developer|engineer)',
        r'expert\s+(?:developer|engineer)'
    ],
    'lead': [
        r'(?:team\s+)?lead(?:er)?',
        r'(?:technical|tech)\s+lead',
        r'(?:project|product)\s+(?:manager|lead)',
        r'engineering\s+manager',
        r'head\s+of\s+(?:engineering|development)',
        r'chief\s+(?:technology|technical)\s+officer',
        r'cto'
    ]
}

DOMAIN_KEYWORDS = {
    'fintech': ['banking', 'finance', 'payment', 'trading', 'investment', 'cryptocurrency', 'blockchain', 'insurance'],
    'ecommerce': ['ecommerce', 'e-commerce', 'retail', 'marketplace', 'shopping', 'cart', 'checkout', 'inventory'],
    'healthcare': ['healthcare', 'medical', 'hospital', 'clinic', 'patient', 'health', 'pharmaceutical', 'telemedicine'],
    'education': ['education', 'learning', 'school', 'university', 'course', 'student', 'teacher', 'edtech'],
    'gaming': ['gaming', 'game', 'entertainment', 'mobile game', 'console', 'unity', 'unreal'],
    'social': ['social media', 'social network', 'community', 'messaging', 'chat', 'communication'],
    'enterprise': ['enterprise', 'b2b', 'saas', 'crm', 'erp', 'business intelligence', 'analytics'],
    'iot': ['iot', 'internet of things', 'embedded', 'hardware', 'sensor', 'automation'],
    'ai_ml': ['artificial intelligence', 'machine learning', 'deep learning', 'nlp', 'computer vision', 'data science'],
    'cloud': ['cloud computing', 'aws', 'azure', 'gcp', 'devops', 'infrastructure', 'microservices']
}

COMPLEXITY_INDICATORS = {
    'high': [
        r'(?:led|managed)\s+(?:team|project)\s+of\s+(\d+)',
        r'(?:architected|designed)\s+(?:system|platform|infrastructure)',
        r'(?:scaled|optimized)\s+(?:to|for)\s+(?:\d+(?:k|m|million|thousand))',
        r'(?:microservices|distributed\s+system|high\s+availability)',
        r'(?:machine\s+learning|ai|deep\s+learning)\s+(?:model|system)',
        r'(?:real\s+time|real-time)\s+(?:processing|system)',
        r'(?:big\s+data|data\s+pipeline|etl)'
    ],
    'medium': [
        r'(?:developed|built|created)\s+(?:web|mobile)\s+(?:application|app)',
        r'(?:api|rest|graphql)\s+(?:development|integration)',
        r'(?:database|sql)\s+(?:design|optimization)',
        r'(?:frontend|backend)\s+development',
        r'(?:testing|automation|ci/cd)',
        r'(?:integration|third\s+party)\s+(?:api|service)'
    ],
    'low': [
        r'(?:bug\s+fix|maintenance|support)',
        r'(?:documentation|manual|guide)',
        r'(?:basic|simple)\s+(?:website|application)',
        r'(?:html|css|javascript)\s+(?:coding|development)',
        r'(?:data\s+entry|content\s+management)'
    ]
}

LEVEL_WEIGHTS = {
    'intern': 0.2,
    'junior': 0.4,
    'mid': 0.7,
    'senior': 1.0,
    'lead': 1.2
}

def extract_job_level(job_title: str, job_description: str = "") -> Tuple[str, float]:

    text = f"{job_title} {job_description}".lower()

    level_scores = defaultdict(int)

    for level, patterns in JOB_LEVEL_PATTERNS.items():
        for pattern in patterns:
            matches = len(re.findall(pattern, text))
            level_scores[level] += matches

    if not level_scores:
        return 'mid', 0.3

    best_level = max(level_scores.items(), key=lambda x: x[1])

    total_matches = sum(level_scores.values())
    confidence = min(0.9, best_level[1] / max(1, total_matches) * 0.8 + 0.2)

    return best_level[0], confidence

def extract_domain_keywords(text: str) -> Dict[str, float]:

    text_lower = text.lower()
    domain_scores = {}

    for domain, keywords in DOMAIN_KEYWORDS.items():
        score = 0
        for keyword in keywords:

            if keyword in text_lower:

                score += text_lower.count(keyword) * 1.0
            else:

                for word in keyword.split():
                    if word in text_lower:
                        score += text_lower.count(word) * 0.3

        if score > 0:

            domain_scores[domain] = min(1.0, score / len(keywords))

    return domain_scores

def calculate_domain_similarity(job_domains: Dict[str, float], experience_domains: Dict[str, float]) -> float:

    if not job_domains or not experience_domains:
        return 0.3

    common_domains = set(job_domains.keys()).intersection(set(experience_domains.keys()))

    if not common_domains:
        return 0.1

    similarity_score = 0.0
    total_weight = 0.0

    for domain in common_domains:
        job_weight = job_domains[domain]
        exp_weight = experience_domains[domain]

        contribution = min(job_weight, exp_weight)
        similarity_score += contribution
        total_weight += max(job_weight, exp_weight)

    if total_weight == 0:
        return 0.1

    return min(1.0, similarity_score / total_weight)

def assess_project_complexity(experience_text: str) -> Tuple[str, float, List[str]]:

    text_lower = experience_text.lower()
    complexity_scores = defaultdict(list)

    for complexity, patterns in COMPLEXITY_INDICATORS.items():
        for pattern in patterns:
            matches = re.findall(pattern, text_lower)
            if matches:
                complexity_scores[complexity].extend(matches)

    if not complexity_scores:
        return 'low', 0.2, []

    weights = {'high': 1.0, 'medium': 0.6, 'low': 0.3}
    total_score = 0.0
    all_indicators = []

    for complexity, indicators in complexity_scores.items():
        weight = weights[complexity]
        score = len(indicators) * weight
        total_score += score
        all_indicators.extend([f"{complexity}: {ind}" for ind in indicators[:3]])

    if complexity_scores['high']:
        level = 'high'
        score = min(1.0, total_score / 5.0)
    elif complexity_scores['medium']:
        level = 'medium'
        score = min(0.8, total_score / 3.0)
    else:
        level = 'low'
        score = min(0.5, total_score / 2.0)

    return level, score, all_indicators[:5]

def calculate_advanced_experience_score(job_description: str, job_title: str, 
                                      experience_years: float, experience_text: str) -> Dict[str, Any]:

    job_level, job_level_confidence = extract_job_level(job_title, job_description)
    job_domains = extract_domain_keywords(job_description)

    exp_level, exp_level_confidence = extract_job_level("", experience_text)
    exp_domains = extract_domain_keywords(experience_text)

    complexity_level, complexity_score, complexity_indicators = assess_project_complexity(experience_text)

    domain_similarity = calculate_domain_similarity(job_domains, exp_domains)

    job_level_weight = LEVEL_WEIGHTS.get(job_level, 0.7)
    exp_level_weight = LEVEL_WEIGHTS.get(exp_level, 0.7)

    level_diff = abs(job_level_weight - exp_level_weight)
    level_match_score = max(0.1, 1.0 - level_diff)

    years_score = min(1.0, experience_years / 10.0)

    overall_score = (
        domain_similarity * 0.4 +
        level_match_score * 0.3 +
        years_score * 0.2 +
        complexity_score * 0.1
    )

    if exp_level_weight > job_level_weight:
        overqualification_bonus = min(0.2, (exp_level_weight - job_level_weight) * 0.1)
        overall_score += overqualification_bonus

    return {
        'overall_score': min(1.0, overall_score),
        'domain_similarity': domain_similarity,
        'level_match_score': level_match_score,
        'years_score': years_score,
        'complexity_score': complexity_score,
        'job_level': job_level,
        'experience_level': exp_level,
        'job_domains': job_domains,
        'experience_domains': exp_domains,
        'complexity_level': complexity_level,
        'complexity_indicators': complexity_indicators,
        'confidence': {
            'job_level': job_level_confidence,
            'exp_level': exp_level_confidence
        }
    }

if __name__ == '__main__':

    job_desc = "We are looking for a Senior Python Developer with experience in fintech and machine learning."
    job_title = "Senior Python Developer"
    exp_text = "Led a team of 5 developers to build a real-time trading platform using Python and microservices architecture. Implemented machine learning models for fraud detection."

    result = calculate_advanced_experience_score(job_desc, job_title, 6.0, exp_text)

    print("Advanced Experience Analysis:")
    for key, value in result.items():
        print(f"{key}: {value}")