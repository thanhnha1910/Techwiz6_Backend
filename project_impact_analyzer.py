#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import re
import logging
import numpy as np
from typing import Dict, List, Set, Optional, Tuple, Any
from collections import defaultdict
import nltk
from nltk.tokenize import sent_tokenize, word_tokenize

logger = logging.getLogger(__name__)

IMPACT_INDICATORS = {
    'scale': {
        'high': ['million', 'billion', 'enterprise', 'global', 'international', 'nationwide', 'large-scale'],
        'medium': ['thousand', 'regional', 'multi-team', 'cross-functional', 'department'],
        'low': ['small', 'local', 'team', 'individual', 'personal']
    },
    'metrics': {
        'performance': ['improved', 'increased', 'reduced', 'optimized', 'enhanced', 'accelerated'],
        'numbers': [r'\d+%', r'\d+x', r'\d+\s*times', r'\d+\s*fold'],
        'business': ['revenue', 'cost', 'efficiency', 'productivity', 'roi', 'conversion']
    },
    'leadership': {
        'high': ['led', 'managed', 'directed', 'coordinated', 'supervised', 'mentored'],
        'medium': ['collaborated', 'worked with', 'participated', 'contributed'],
        'low': ['assisted', 'supported', 'helped']
    },
    'complexity': {
        'high': ['architecture', 'design', 'scalable', 'distributed', 'microservices', 'cloud'],
        'medium': ['integration', 'api', 'database', 'frontend', 'backend'],
        'low': ['bug fix', 'maintenance', 'update', 'minor']
    }
}

TECH_DOMAINS = {
    'web_development': ['web', 'website', 'frontend', 'backend', 'fullstack', 'react', 'angular', 'vue'],
    'mobile_development': ['mobile', 'ios', 'android', 'react native', 'flutter', 'app'],
    'data_science': ['data', 'analytics', 'machine learning', 'ai', 'ml', 'deep learning'],
    'cloud_infrastructure': ['aws', 'azure', 'gcp', 'cloud', 'docker', 'kubernetes', 'devops'],
    'enterprise_software': ['erp', 'crm', 'enterprise', 'business', 'workflow', 'automation'],
    'fintech': ['financial', 'banking', 'payment', 'blockchain', 'cryptocurrency', 'trading'],
    'ecommerce': ['ecommerce', 'e-commerce', 'shopping', 'marketplace', 'retail', 'payment'],
    'healthcare': ['healthcare', 'medical', 'hospital', 'patient', 'clinical', 'health'],
    'education': ['education', 'learning', 'student', 'course', 'training', 'academic'],
    'gaming': ['game', 'gaming', 'unity', 'unreal', 'graphics', 'simulation']
}

def extract_projects_from_text(text: str) -> List[Dict[str, Any]]:

    if not text:
        return []

    projects = []
    text_lower = text.lower()

    sections = re.split(r'\n\s*\n|\r\n\s*\r\n', text)

    project_keywords = ['project', 'developed', 'built', 'created', 'implemented', 'designed']

    for section in sections:
        section_lower = section.lower()

        if any(keyword in section_lower for keyword in project_keywords):
            project_info = analyze_project_section(section)
            if project_info['relevance_score'] > 0.3:
                projects.append(project_info)

    projects.sort(key=lambda x: x['total_score'], reverse=True)

    return projects[:10]

def analyze_project_section(section: str) -> Dict[str, Any]:

    section_lower = section.lower()

    lines = section.strip().split('\n')
    title = lines[0].strip() if lines else section[:100]

    scale_score = analyze_project_scale(section_lower)
    impact_score = analyze_project_impact(section_lower)
    leadership_score = analyze_leadership_level(section_lower)
    complexity_score = analyze_technical_complexity(section_lower)
    domain_scores = analyze_domain_relevance(section_lower)

    metrics_score = analyze_metrics_presence(section_lower)

    relevance_score = (
        scale_score * 0.2 +
        impact_score * 0.25 +
        leadership_score * 0.15 +
        complexity_score * 0.2 +
        metrics_score * 0.2
    )

    total_score = (
        relevance_score * 0.6 +
        max(domain_scores.values()) * 0.4 if domain_scores else relevance_score * 0.6
    )

    return {
        'title': title,
        'content': section,
        'scale_score': scale_score,
        'impact_score': impact_score,
        'leadership_score': leadership_score,
        'complexity_score': complexity_score,
        'metrics_score': metrics_score,
        'domain_scores': domain_scores,
        'relevance_score': relevance_score,
        'total_score': min(1.0, total_score),
        'length': len(section)
    }

def analyze_project_scale(text: str) -> float:

    score = 0.0

    for level, keywords in IMPACT_INDICATORS['scale'].items():
        for keyword in keywords:
            if keyword in text:
                if level == 'high':
                    score += 0.8
                elif level == 'medium':
                    score += 0.5
                else:
                    score += 0.2

    team_patterns = [
        r'(\d+)\s*(?:member|person|people|developer|engineer)s?\s*team',
        r'team\s*of\s*(\d+)',
        r'(\d+)\s*(?:member|person|people)\s*team'
    ]

    for pattern in team_patterns:
        matches = re.findall(pattern, text)
        for match in matches:
            team_size = int(match)
            if team_size >= 10:
                score += 0.6
            elif team_size >= 5:
                score += 0.4
            elif team_size >= 3:
                score += 0.2

    return min(1.0, score)

def analyze_project_impact(text: str) -> float:

    score = 0.0

    for keyword in IMPACT_INDICATORS['metrics']['performance']:
        if keyword in text:
            score += 0.3

    for pattern in IMPACT_INDICATORS['metrics']['numbers']:
        if re.search(pattern, text):
            score += 0.4

    for keyword in IMPACT_INDICATORS['metrics']['business']:
        if keyword in text:
            score += 0.3

    impact_phrases = [
        'resulted in', 'achieved', 'delivered', 'saved', 'generated',
        'increased by', 'reduced by', 'improved by'
    ]

    for phrase in impact_phrases:
        if phrase in text:
            score += 0.2

    return min(1.0, score)

def analyze_leadership_level(text: str) -> float:

    score = 0.0

    for level, keywords in IMPACT_INDICATORS['leadership'].items():
        for keyword in keywords:
            if keyword in text:
                if level == 'high':
                    score += 0.7
                elif level == 'medium':
                    score += 0.4
                else:
                    score += 0.1

    return min(1.0, score)

def analyze_technical_complexity(text: str) -> float:

    score = 0.0

    for level, keywords in IMPACT_INDICATORS['complexity'].items():
        for keyword in keywords:
            if keyword in text:
                if level == 'high':
                    score += 0.6
                elif level == 'medium':
                    score += 0.4
                else:
                    score += 0.1

    return min(1.0, score)

def analyze_domain_relevance(text: str) -> Dict[str, float]:

    domain_scores = {}

    for domain, keywords in TECH_DOMAINS.items():
        score = 0.0
        for keyword in keywords:
            if keyword in text:
                score += text.count(keyword) * 0.2

        if score > 0:
            domain_scores[domain] = min(1.0, score)

    return domain_scores

def analyze_metrics_presence(text: str) -> float:

    score = 0.0

    metric_patterns = [
        r'\d+%\s*(?:increase|decrease|improvement|reduction)',
        r'\d+x\s*(?:faster|slower|better|improvement)',
        r'\$\d+(?:k|m|b)?\s*(?:saved|generated|revenue)',
        r'\d+\s*(?:users|customers|clients|downloads)',
        r'\d+\s*(?:hours|days|weeks|months)\s*(?:saved|reduced)'
    ]

    for pattern in metric_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            score += 0.3

    return min(1.0, score)

def calculate_project_impact_score(resume_text: str, job_description: str = None) -> Dict[str, Any]:

    if not resume_text:
        return {
            'overall_score': 0.0,
            'projects': [],
            'total_projects': 0,
            'avg_project_score': 0.0,
            'domain_alignment': 0.0
        }

    projects = extract_projects_from_text(resume_text)

    if not projects:
        return {
            'overall_score': 0.0,
            'projects': [],
            'total_projects': 0,
            'avg_project_score': 0.0,
            'domain_alignment': 0.0
        }

    total_score = sum(project['total_score'] for project in projects)
    avg_project_score = total_score / len(projects)

    domain_alignment = 0.0
    if job_description:
        job_domains = analyze_domain_relevance(job_description.lower())
        if job_domains:

            best_alignment = 0.0
            for project in projects:
                for domain, job_score in job_domains.items():
                    if domain in project['domain_scores']:
                        alignment = min(job_score, project['domain_scores'][domain])
                        best_alignment = max(best_alignment, alignment)
            domain_alignment = best_alignment

    project_count_factor = min(1.0, len(projects) / 5)
    quality_factor = avg_project_score
    alignment_factor = domain_alignment if job_description else 0.5

    overall_score = (
        project_count_factor * 0.3 +
        quality_factor * 0.5 +
        alignment_factor * 0.2
    )

    return {
        'overall_score': min(1.0, overall_score),
        'projects': projects,
        'total_projects': len(projects),
        'avg_project_score': avg_project_score,
        'domain_alignment': domain_alignment,
        'project_count_factor': project_count_factor,
        'quality_factor': quality_factor,
        'alignment_factor': alignment_factor
    }

if __name__ == '__main__':

    sample_resume = """
    Led development of e-commerce platform serving 100k+ users
    - Designed scalable microservices architecture using Node.js and React
    - Improved page load time by 40% and increased conversion rate by 25%
    - Managed team of 8 developers across frontend and backend
    - Integrated payment systems and implemented security measures

    Built machine learning recommendation system
    - Developed ML models using Python and TensorFlow
    - Achieved 85% accuracy in product recommendations
    - Increased user engagement by 30%
    - Collaborated with data science team of 5 members
    """

    result = calculate_project_impact_score(sample_resume)

    print("Project Impact Analysis:")
    for key, value in result.items():
        if key != 'projects':
            print(f"{key}: {value}")

    print("\nDetailed Projects:")
    for i, project in enumerate(result['projects']):
        print(f"\nProject {i+1}: {project['title'][:50]}...")
        print(f"  Total Score: {project['total_score']:.3f}")
        print(f"  Scale: {project['scale_score']:.3f}")
        print(f"  Impact: {project['impact_score']:.3f}")
        print(f"  Leadership: {project['leadership_score']:.3f}")
        print(f"  Complexity: {project['complexity_score']:.3f}")