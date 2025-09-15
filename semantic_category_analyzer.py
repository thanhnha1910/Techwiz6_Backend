#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import re
import logging
import numpy as np
from typing import Dict, List, Set, Optional, Tuple, Any
from collections import defaultdict
import nltk
from nltk.tokenize import sent_tokenize, word_tokenize
from nltk.corpus import stopwords

try:
    from sentence_transformers import SentenceTransformer
    from sklearn.metrics.pairwise import cosine_similarity
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False
    logging.warning("sentence-transformers not available. Falling back to basic similarity.")

logger = logging.getLogger(__name__)

JOB_CATEGORIES = {
    'software_development': {
        'keywords': ['software', 'developer', 'programming', 'coding', 'engineer', 'backend', 'frontend', 'fullstack'],
        'description': 'Software development, programming, web development, mobile app development, system engineering',
        'related_skills': ['python', 'java', 'javascript', 'react', 'node.js', 'sql', 'git', 'api']
    },
    'data_science': {
        'keywords': ['data', 'scientist', 'analytics', 'machine learning', 'ai', 'statistics', 'analysis'],
        'description': 'Data science, machine learning, artificial intelligence, data analytics, statistical analysis',
        'related_skills': ['python', 'r', 'sql', 'pandas', 'numpy', 'scikit-learn', 'tensorflow', 'pytorch']
    },
    'devops': {
        'keywords': ['devops', 'infrastructure', 'cloud', 'deployment', 'automation', 'ci/cd', 'docker', 'kubernetes'],
        'description': 'DevOps, cloud infrastructure, deployment automation, CI/CD, containerization, orchestration',
        'related_skills': ['aws', 'docker', 'kubernetes', 'jenkins', 'terraform', 'ansible', 'linux', 'bash']
    },
    'product_management': {
        'keywords': ['product', 'manager', 'strategy', 'roadmap', 'requirements', 'stakeholder', 'agile'],
        'description': 'Product management, strategy development, roadmap planning, stakeholder management, agile methodologies',
        'related_skills': ['agile', 'scrum', 'jira', 'confluence', 'analytics', 'user research', 'wireframing']
    },
    'ui_ux_design': {
        'keywords': ['ui', 'ux', 'design', 'user experience', 'interface', 'prototype', 'wireframe', 'figma'],
        'description': 'UI/UX design, user experience design, interface design, prototyping, user research',
        'related_skills': ['figma', 'sketch', 'adobe', 'prototyping', 'user research', 'wireframing', 'html', 'css']
    },
    'cybersecurity': {
        'keywords': ['security', 'cybersecurity', 'penetration', 'vulnerability', 'compliance', 'risk', 'audit'],
        'description': 'Cybersecurity, information security, penetration testing, vulnerability assessment, compliance',
        'related_skills': ['penetration testing', 'vulnerability assessment', 'compliance', 'risk management', 'audit']
    },
    'quality_assurance': {
        'keywords': ['qa', 'quality', 'testing', 'automation', 'test', 'bug', 'selenium', 'manual'],
        'description': 'Quality assurance, software testing, test automation, manual testing, bug tracking',
        'related_skills': ['selenium', 'junit', 'testng', 'automation', 'manual testing', 'bug tracking', 'jira']
    },
    'business_analysis': {
        'keywords': ['business', 'analyst', 'requirements', 'process', 'workflow', 'documentation', 'stakeholder'],
        'description': 'Business analysis, requirements gathering, process improvement, workflow optimization',
        'related_skills': ['requirements gathering', 'process mapping', 'documentation', 'stakeholder management']
    }
}

_semantic_model = None

def get_semantic_model():

    global _semantic_model

    if not TRANSFORMERS_AVAILABLE:
        return None

    if _semantic_model is None:
        try:

            _semantic_model = SentenceTransformer('all-MiniLM-L6-v2')
            logger.info("Semantic similarity model loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load semantic model: {e}")
            return None

    return _semantic_model

def extract_category_features(text: str) -> Dict[str, Any]:

    if not text:
        return {}

    text_lower = text.lower()

    category_scores = {}
    for category, info in JOB_CATEGORIES.items():
        score = 0
        matched_keywords = []

        for keyword in info['keywords']:
            if keyword in text_lower:
                score += text_lower.count(keyword)
                matched_keywords.append(keyword)

        for skill in info['related_skills']:
            if skill in text_lower:
                score += text_lower.count(skill) * 0.5

        if score > 0:
            category_scores[category] = {
                'score': score,
                'matched_keywords': matched_keywords,
                'confidence': min(1.0, score / len(info['keywords']))
            }

    return category_scores

def calculate_semantic_similarity(text1: str, text2: str) -> float:

    if not text1 or not text2:
        return 0.0

    model = get_semantic_model()
    if model is None:

        return calculate_basic_similarity(text1, text2)

    try:

        embeddings = model.encode([text1, text2])

        similarity = cosine_similarity([embeddings[0]], [embeddings[1]])[0][0]

        return max(0.0, min(1.0, similarity))

    except Exception as e:
        logger.warning(f"Semantic similarity calculation failed: {e}. Using basic similarity.")
        return calculate_basic_similarity(text1, text2)

def calculate_basic_similarity(text1: str, text2: str) -> float:

    if not text1 or not text2:
        return 0.0

    words1 = set(text1.lower().split())
    words2 = set(text2.lower().split())

    if not words1 or not words2:
        return 0.0

    intersection = words1.intersection(words2)
    union = words1.union(words2)

    return len(intersection) / len(union) if union else 0.0

def predict_category_semantic(text: str) -> Tuple[str, float, Dict[str, float]]:

    if not text:
        return 'unknown', 0.0, {}

    category_features = extract_category_features(text)

    semantic_scores = {}

    for category, info in JOB_CATEGORIES.items():

        category_text = f"{info['description']} {' '.join(info['keywords'])}"

        semantic_sim = calculate_semantic_similarity(text, category_text)

        if category in category_features:
            keyword_score = category_features[category]['confidence']

            combined_score = semantic_sim * 0.7 + keyword_score * 0.3
        else:
            combined_score = semantic_sim * 0.8

        semantic_scores[category] = combined_score

    if not semantic_scores:
        return 'unknown', 0.0, {}

    best_category = max(semantic_scores.items(), key=lambda x: x[1])

    return best_category[0], best_category[1], semantic_scores

def calculate_advanced_category_match(job_text: str, resume_text: str, 
                                    job_category: str = None, resume_category: str = None) -> Dict[str, Any]:

    if not job_category:
        job_category, job_confidence, job_scores = predict_category_semantic(job_text)
    else:
        job_confidence = 0.8
        job_scores = {job_category: job_confidence}

    if not resume_category:
        resume_category, resume_confidence, resume_scores = predict_category_semantic(resume_text)
    else:
        resume_confidence = 0.8
        resume_scores = {resume_category: resume_confidence}

    direct_similarity = calculate_semantic_similarity(job_text, resume_text)

    if job_category == resume_category:

        category_similarity = 1.0
    else:

        category_similarity = calculate_category_relatedness(job_category, resume_category)

    confidence_factor = (job_confidence + resume_confidence) / 2

    overall_score = (
        category_similarity * 0.5 +
        direct_similarity * 0.3 +
        confidence_factor * 0.2
    )

    return {
        'overall_score': min(1.0, overall_score),
        'category_similarity': category_similarity,
        'direct_similarity': direct_similarity,
        'confidence_factor': confidence_factor,
        'job_category': job_category,
        'resume_category': resume_category,
        'job_confidence': job_confidence,
        'resume_confidence': resume_confidence,
        'job_scores': job_scores,
        'resume_scores': resume_scores
    }

def calculate_category_relatedness(category1: str, category2: str) -> float:

    if category1 == category2:
        return 1.0

    related_categories = {
        'software_development': ['devops', 'quality_assurance', 'data_science'],
        'data_science': ['software_development', 'business_analysis'],
        'devops': ['software_development', 'cybersecurity'],
        'ui_ux_design': ['software_development', 'product_management'],
        'product_management': ['business_analysis', 'ui_ux_design'],
        'quality_assurance': ['software_development', 'devops'],
        'cybersecurity': ['devops', 'software_development'],
        'business_analysis': ['product_management', 'data_science']
    }

    if category1 in related_categories:
        if category2 in related_categories[category1]:
            return 0.6

    if category2 in related_categories:
        if category1 in related_categories[category2]:
            return 0.6

    if category1 in JOB_CATEGORIES and category2 in JOB_CATEGORIES:
        desc1 = JOB_CATEGORIES[category1]['description']
        desc2 = JOB_CATEGORIES[category2]['description']
        return calculate_semantic_similarity(desc1, desc2) * 0.5

    return 0.1

if __name__ == '__main__':

    job_text = "We are looking for a Senior Python Developer with experience in machine learning and data science."
    resume_text = "Experienced software engineer with 5 years in Python development, worked on ML projects and data analysis."

    result = calculate_advanced_category_match(job_text, resume_text)

    print("Advanced Category Match Analysis:")
    for key, value in result.items():
        print(f"{key}: {value}")