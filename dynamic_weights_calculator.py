#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import re
import logging
import numpy as np
from typing import Dict, List, Set, Optional, Tuple, Any
from collections import defaultdict

logger = logging.getLogger(__name__)

JOB_LEVELS = {
    'entry': {
        'keywords': ['junior', 'entry', 'graduate', 'intern', 'trainee', 'associate', '0-2 years'],
        'skill_weight': 0.50,
        'experience_weight': 0.10,
        'project_weight': 0.15,
        'talent_weight': 0.05
    },
    'mid': {
        'keywords': ['mid', 'intermediate', 'regular', '2-5 years', '3-6 years'],
        'skill_weight': 0.45,
        'experience_weight': 0.15,
        'project_weight': 0.12,
        'talent_weight': 0.08
    },
    'senior': {
        'keywords': ['senior', 'lead', 'principal', '5+ years', '7+ years', 'expert'],
        'skill_weight': 0.40,
        'experience_weight': 0.20,
        'project_weight': 0.15,
        'talent_weight': 0.10
    },
    'staff': {
        'keywords': ['staff', 'principal', 'architect', 'distinguished', '10+ years'],
        'skill_weight': 0.35,
        'experience_weight': 0.25,
        'project_weight': 0.18,
        'talent_weight': 0.12
    },
    'management': {
        'keywords': ['manager', 'director', 'head', 'vp', 'chief', 'team lead'],
        'skill_weight': 0.30,
        'experience_weight': 0.25,
        'project_weight': 0.20,
        'talent_weight': 0.15
    }
}

JOB_TYPES = {
    'technical_specialist': {
        'keywords': ['developer', 'engineer', 'programmer', 'architect', 'specialist'],
        'skill_boost': 0.1,
        'project_boost': 0.05,
        'talent_penalty': -0.05
    },
    'research_development': {
        'keywords': ['research', 'scientist', 'r&d', 'innovation', 'ai', 'ml'],
        'skill_boost': 0.05,
        'project_boost': 0.1,
        'talent_boost': 0.1
    },
    'product_management': {
        'keywords': ['product', 'manager', 'strategy', 'roadmap'],
        'skill_penalty': -0.1,
        'experience_boost': 0.05,
        'project_boost': 0.1,
        'talent_boost': 0.05
    },
    'consulting': {
        'keywords': ['consultant', 'advisory', 'solutions'],
        'experience_boost': 0.1,
        'project_boost': 0.05,
        'talent_boost': 0.1
    },
    'startup': {
        'keywords': ['startup', 'early stage', 'founding', 'entrepreneurial'],
        'skill_boost': 0.05,
        'project_boost': 0.15,
        'talent_boost': 0.05
    }
}

INDUSTRY_ADJUSTMENTS = {
    'fintech': {
        'keywords': ['financial', 'banking', 'payment', 'trading', 'blockchain'],
        'experience_boost': 0.05,
        'talent_boost': 0.05
    },
    'healthcare': {
        'keywords': ['healthcare', 'medical', 'clinical', 'pharma'],
        'experience_boost': 0.1,
        'talent_boost': 0.05
    },
    'enterprise': {
        'keywords': ['enterprise', 'b2b', 'saas', 'platform'],
        'skill_boost': 0.05,
        'project_boost': 0.05,
        'experience_boost': 0.05
    },
    'gaming': {
        'keywords': ['gaming', 'game', 'entertainment', 'graphics'],
        'skill_boost': 0.1,
        'project_boost': 0.1
    },
    'security': {
        'keywords': ['security', 'cybersecurity', 'infosec', 'compliance'],
        'skill_boost': 0.05,
        'experience_boost': 0.1,
        'talent_boost': 0.1
    }
}

SKILL_RARITY = {
    'rare': {
        'keywords': ['rust', 'go', 'kotlin', 'scala', 'blockchain', 'quantum', 'webassembly'],
        'skill_boost': 0.15
    },
    'emerging': {
        'keywords': ['ai', 'ml', 'deep learning', 'nlp', 'computer vision', 'edge computing'],
        'skill_boost': 0.1,
        'talent_boost': 0.05
    },
    'specialized': {
        'keywords': ['embedded', 'real-time', 'high-frequency', 'distributed systems'],
        'skill_boost': 0.08,
        'experience_boost': 0.05
    }
}

DEFAULT_WEIGHTS = {
    'skill_weight': 0.45,
    'category_weight': 0.15,
    'experience_weight': 0.15,
    'coverage_weight': 0.08,
    'project_weight': 0.10,
    'talent_weight': 0.07
}

def detect_job_level(job_text: str) -> Tuple[str, float]:

    if not job_text:
        return 'mid', 0.5

    job_lower = job_text.lower()
    level_scores = {}

    for level, info in JOB_LEVELS.items():
        score = 0
        for keyword in info['keywords']:
            if keyword in job_lower:
                score += job_lower.count(keyword)

        if score > 0:
            level_scores[level] = score

    if not level_scores:
        return 'mid', 0.3

    best_level = max(level_scores.items(), key=lambda x: x[1])
    confidence = min(1.0, best_level[1] / 3)

    return best_level[0], confidence

def detect_job_type(job_text: str) -> List[Tuple[str, float]]:

    if not job_text:
        return []

    job_lower = job_text.lower()
    type_scores = {}

    for job_type, info in JOB_TYPES.items():
        score = 0
        for keyword in info['keywords']:
            if keyword in job_lower:
                score += job_lower.count(keyword)

        if score > 0:
            type_scores[job_type] = score

    sorted_types = sorted(type_scores.items(), key=lambda x: x[1], reverse=True)

    result = []
    for job_type, score in sorted_types[:3]:
        confidence = min(1.0, score / 2)
        result.append((job_type, confidence))

    return result

def detect_industry(job_text: str) -> List[Tuple[str, float]]:

    if not job_text:
        return []

    job_lower = job_text.lower()
    industry_scores = {}

    for industry, info in INDUSTRY_ADJUSTMENTS.items():
        score = 0
        for keyword in info['keywords']:
            if keyword in job_lower:
                score += job_lower.count(keyword)

        if score > 0:
            industry_scores[industry] = score

    sorted_industries = sorted(industry_scores.items(), key=lambda x: x[1], reverse=True)

    result = []
    for industry, score in sorted_industries:
        confidence = min(1.0, score / 2)
        result.append((industry, confidence))

    return result

def detect_skill_rarity(job_skills: List[str]) -> Dict[str, float]:

    if not job_skills:
        return {}

    skills_text = ' '.join(job_skills).lower()
    rarity_adjustments = {}

    for rarity_level, info in SKILL_RARITY.items():
        for keyword in info['keywords']:
            if keyword in skills_text:

                for adj_type, boost in info.items():
                    if adj_type != 'keywords':
                        if adj_type not in rarity_adjustments:
                            rarity_adjustments[adj_type] = 0
                        rarity_adjustments[adj_type] += boost * 0.5

    return rarity_adjustments

def calculate_dynamic_weights(job_text: str, job_skills: List[str] = None) -> Dict[str, float]:

    weights = DEFAULT_WEIGHTS.copy()

    if not job_text:
        return weights

    job_level, level_confidence = detect_job_level(job_text)
    job_types = detect_job_type(job_text)
    industries = detect_industry(job_text)
    skill_rarity = detect_skill_rarity(job_skills or [])

    logger.debug(f"Job level: {job_level} (confidence: {level_confidence:.2f})")
    logger.debug(f"Job types: {job_types}")
    logger.debug(f"Industries: {industries}")
    logger.debug(f"Skill rarity adjustments: {skill_rarity}")

    if job_level in JOB_LEVELS and level_confidence > 0.3:
        level_info = JOB_LEVELS[job_level]
        adjustment_factor = level_confidence

        for weight_type in ['skill_weight', 'experience_weight', 'project_weight', 'talent_weight']:
            if weight_type in level_info:
                target_weight = level_info[weight_type]
                current_weight = weights[weight_type]
                weights[weight_type] = current_weight + (target_weight - current_weight) * adjustment_factor

    for job_type, confidence in job_types:
        if job_type in JOB_TYPES and confidence > 0.3:
            type_info = JOB_TYPES[job_type]
            adjustment_factor = confidence * 0.5

            for adj_type, adjustment in type_info.items():
                if adj_type == 'keywords':
                    continue

                weight_key = adj_type.replace('_boost', '_weight').replace('_penalty', '_weight')
                if weight_key in weights:
                    weights[weight_key] += adjustment * adjustment_factor

    for industry, confidence in industries:
        if industry in INDUSTRY_ADJUSTMENTS and confidence > 0.3:
            industry_info = INDUSTRY_ADJUSTMENTS[industry]
            adjustment_factor = confidence * 0.3

            for adj_type, adjustment in industry_info.items():
                if adj_type == 'keywords':
                    continue

                weight_key = adj_type.replace('_boost', '_weight')
                if weight_key in weights:
                    weights[weight_key] += adjustment * adjustment_factor

    for adj_type, adjustment in skill_rarity.items():
        weight_key = adj_type.replace('_boost', '_weight')
        if weight_key in weights:
            weights[weight_key] += adjustment

    total_weight = sum(weights.values())
    if total_weight > 0:
        for key in weights:
            weights[key] = weights[key] / total_weight

    for key in weights:
        weights[key] = max(0.05, min(0.70, weights[key]))

    total_weight = sum(weights.values())
    if total_weight > 0:
        for key in weights:
            weights[key] = weights[key] / total_weight

    logger.debug(f"Final dynamic weights: {weights}")

    return weights

def get_weight_explanation(job_text: str, job_skills: List[str] = None) -> Dict[str, Any]:

    job_level, level_confidence = detect_job_level(job_text)
    job_types = detect_job_type(job_text)
    industries = detect_industry(job_text)
    skill_rarity = detect_skill_rarity(job_skills or [])

    weights = calculate_dynamic_weights(job_text, job_skills)

    return {
        'weights': weights,
        'analysis': {
            'job_level': {'level': job_level, 'confidence': level_confidence},
            'job_types': job_types,
            'industries': industries,
            'skill_rarity': skill_rarity
        },
        'reasoning': {
            'level_impact': f"Detected {job_level} level position affects experience and skill weighting",
            'type_impact': f"Job types {[jt[0] for jt in job_types]} influence technical vs management focus",
            'industry_impact': f"Industries {[ind[0] for ind in industries]} affect domain expertise importance",
            'rarity_impact': f"Rare skills detected: {list(skill_rarity.keys())}"
        }
    }

if __name__ == '__main__':

    sample_job = """
    Senior Software Engineer - Machine Learning

    We are looking for a senior software engineer with expertise in machine learning 
    and distributed systems. The role involves leading a team of 5 engineers and 
    building scalable AI platforms for our fintech products.

    Requirements:
    - 7+ years of software development experience
    - Expert in Python, Go, and Rust
    - Experience with TensorFlow, PyTorch
    - Knowledge of blockchain and cryptocurrency
    - Leadership experience required
    """

    skills = ['python', 'go', 'rust', 'tensorflow', 'pytorch', 'blockchain', 'leadership']

    explanation = get_weight_explanation(sample_job, skills)

    print("Dynamic Weights Analysis:")
    print("\nWeights:")
    for weight, value in explanation['weights'].items():
        print(f"{weight}: {value:.3f}")

    print("\nAnalysis:")
    for key, value in explanation['analysis'].items():
        print(f"{key}: {value}")

    print("\nReasoning:")
    for key, reason in explanation['reasoning'].items():
        print(f"{key}: {reason}")