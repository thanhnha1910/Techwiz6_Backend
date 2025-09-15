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

CERTIFICATIONS = {
    'cloud': {
        'keywords': ['aws', 'azure', 'gcp', 'google cloud', 'cloud practitioner', 'solutions architect', 'devops engineer'],
        'weight': 0.9,
        'domains': ['cloud_infrastructure', 'devops', 'software_development']
    },
    'programming': {
        'keywords': ['oracle certified', 'microsoft certified', 'java', 'python', 'javascript', 'c++', 'golang'],
        'weight': 0.8,
        'domains': ['software_development', 'web_development']
    },
    'data_science': {
        'keywords': ['tensorflow', 'pytorch', 'data scientist', 'machine learning', 'deep learning', 'analytics'],
        'weight': 0.9,
        'domains': ['data_science', 'machine_learning']
    },
    'security': {
        'keywords': ['cissp', 'ceh', 'security+', 'cybersecurity', 'penetration testing', 'ethical hacker'],
        'weight': 0.9,
        'domains': ['cybersecurity', 'information_security']
    },
    'project_management': {
        'keywords': ['pmp', 'scrum master', 'agile', 'prince2', 'project management', 'certified'],
        'weight': 0.7,
        'domains': ['project_management', 'product_management']
    },
    'database': {
        'keywords': ['oracle dba', 'mysql', 'postgresql', 'mongodb', 'database administrator'],
        'weight': 0.8,
        'domains': ['database', 'software_development']
    },
    'networking': {
        'keywords': ['cisco', 'ccna', 'ccnp', 'network+', 'networking', 'infrastructure'],
        'weight': 0.8,
        'domains': ['networking', 'infrastructure']
    }
}

AWARDS = {
    'professional': {
        'keywords': ['employee of the year', 'outstanding performance', 'excellence award', 'recognition'],
        'weight': 0.7
    },
    'technical': {
        'keywords': ['innovation award', 'technical excellence', 'best solution', 'hackathon winner'],
        'weight': 0.8
    },
    'leadership': {
        'keywords': ['leadership award', 'team leader', 'mentor of the year', 'management excellence'],
        'weight': 0.8
    },
    'academic': {
        'keywords': ['dean\'s list', 'magna cum laude', 'summa cum laude', 'academic excellence', 'scholarship'],
        'weight': 0.6
    },
    'industry': {
        'keywords': ['industry recognition', 'conference speaker', 'thought leader', 'expert panel'],
        'weight': 0.9
    }
}

OPEN_SOURCE = {
    'platforms': {
        'keywords': ['github', 'gitlab', 'bitbucket', 'sourceforge', 'open source'],
        'weight': 0.8
    },
    'contributions': {
        'keywords': ['contributor', 'maintainer', 'committer', 'pull request', 'merge request'],
        'weight': 0.9
    },
    'projects': {
        'keywords': ['open source project', 'oss', 'foss', 'apache', 'linux', 'kubernetes'],
        'weight': 0.8
    },
    'metrics': {
        'patterns': [r'\d+\s*(?:stars|forks|commits|contributions)', r'\d+k\s*(?:downloads|users)'],
        'weight': 1.0
    }
}

PUBLICATIONS = {
    'academic': {
        'keywords': ['published', 'journal', 'conference paper', 'research', 'ieee', 'acm'],
        'weight': 0.9
    },
    'technical': {
        'keywords': ['technical blog', 'medium', 'dev.to', 'technical writing', 'documentation'],
        'weight': 0.6
    },
    'books': {
        'keywords': ['author', 'co-author', 'book', 'technical book', 'published book'],
        'weight': 1.0
    },
    'patents': {
        'keywords': ['patent', 'intellectual property', 'invention', 'patent pending'],
        'weight': 1.0
    }
}

COMMUNITY = {
    'speaking': {
        'keywords': ['speaker', 'keynote', 'conference', 'meetup', 'presentation', 'talk'],
        'weight': 0.8
    },
    'teaching': {
        'keywords': ['instructor', 'trainer', 'mentor', 'coach', 'teaching', 'workshop'],
        'weight': 0.7
    },
    'organizing': {
        'keywords': ['organizer', 'event organizer', 'community leader', 'meetup organizer'],
        'weight': 0.8
    },
    'volunteering': {
        'keywords': ['volunteer', 'pro bono', 'community service', 'non-profit'],
        'weight': 0.5
    }
}

def extract_certifications(text: str) -> List[Dict[str, Any]]:

    certifications = []
    text_lower = text.lower()

    for category, info in CERTIFICATIONS.items():
        for keyword in info['keywords']:
            if keyword in text_lower:

                pattern = rf'.{{0,50}}{re.escape(keyword)}.{{0,50}}'
                matches = re.findall(pattern, text, re.IGNORECASE)

                for match in matches:
                    certifications.append({
                        'category': category,
                        'keyword': keyword,
                        'context': match.strip(),
                        'weight': info['weight'],
                        'domains': info['domains']
                    })

    return certifications

def extract_awards(text: str) -> List[Dict[str, Any]]:

    awards = []
    text_lower = text.lower()

    for category, info in AWARDS.items():
        for keyword in info['keywords']:
            if keyword in text_lower:

                pattern = rf'.{{0,50}}{re.escape(keyword)}.{{0,50}}'
                matches = re.findall(pattern, text, re.IGNORECASE)

                for match in matches:
                    awards.append({
                        'category': category,
                        'keyword': keyword,
                        'context': match.strip(),
                        'weight': info['weight']
                    })

    return awards

def extract_open_source_contributions(text: str) -> List[Dict[str, Any]]:

    contributions = []
    text_lower = text.lower()

    for category, info in OPEN_SOURCE.items():
        if category == 'metrics':

            for pattern in info['patterns']:
                matches = re.findall(pattern, text, re.IGNORECASE)
                for match in matches:
                    contributions.append({
                        'category': 'metrics',
                        'metric': match,
                        'weight': info['weight']
                    })
        else:
            for keyword in info['keywords']:
                if keyword in text_lower:

                    pattern = rf'.{{0,50}}{re.escape(keyword)}.{{0,50}}'
                    matches = re.findall(pattern, text, re.IGNORECASE)

                    for match in matches:
                        contributions.append({
                            'category': category,
                            'keyword': keyword,
                            'context': match.strip(),
                            'weight': info['weight']
                        })

    return contributions

def extract_publications(text: str) -> List[Dict[str, Any]]:

    publications = []
    text_lower = text.lower()

    for category, info in PUBLICATIONS.items():
        for keyword in info['keywords']:
            if keyword in text_lower:

                pattern = rf'.{{0,50}}{re.escape(keyword)}.{{0,50}}'
                matches = re.findall(pattern, text, re.IGNORECASE)

                for match in matches:
                    publications.append({
                        'category': category,
                        'keyword': keyword,
                        'context': match.strip(),
                        'weight': info['weight']
                    })

    return publications

def extract_community_involvement(text: str) -> List[Dict[str, Any]]:

    activities = []
    text_lower = text.lower()

    for category, info in COMMUNITY.items():
        for keyword in info['keywords']:
            if keyword in text_lower:

                pattern = rf'.{{0,50}}{re.escape(keyword)}.{{0,50}}'
                matches = re.findall(pattern, text, re.IGNORECASE)

                for match in matches:
                    activities.append({
                        'category': category,
                        'keyword': keyword,
                        'context': match.strip(),
                        'weight': info['weight']
                    })

    return activities

def calculate_domain_alignment(talent_items: List[Dict[str, Any]], job_domain: str = None) -> float:

    if not talent_items or not job_domain:
        return 0.5

    alignment_score = 0.0
    total_weight = 0.0

    for item in talent_items:
        if 'domains' in item and job_domain in item['domains']:
            alignment_score += item['weight']
        total_weight += item['weight']

    if total_weight == 0:
        return 0.5

    return min(1.0, alignment_score / total_weight)

def calculate_talent_extra_score(resume_text: str, job_domain: str = None) -> Dict[str, Any]:

    if not resume_text:
        return {
            'overall_score': 0.0,
            'certifications': [],
            'awards': [],
            'open_source': [],
            'publications': [],
            'community': [],
            'category_scores': {},
            'domain_alignment': 0.0
        }

    certifications = extract_certifications(resume_text)
    awards = extract_awards(resume_text)
    open_source = extract_open_source_contributions(resume_text)
    publications = extract_publications(resume_text)
    community = extract_community_involvement(resume_text)

    category_scores = {
        'certifications': sum(cert['weight'] for cert in certifications) / max(1, len(certifications)) if certifications else 0.0,
        'awards': sum(award['weight'] for award in awards) / max(1, len(awards)) if awards else 0.0,
        'open_source': sum(contrib['weight'] for contrib in open_source) / max(1, len(open_source)) if open_source else 0.0,
        'publications': sum(pub['weight'] for pub in publications) / max(1, len(publications)) if publications else 0.0,
        'community': sum(activity['weight'] for activity in community) / max(1, len(community)) if community else 0.0
    }

    all_items = certifications + awards + open_source + publications + community
    domain_alignment = calculate_domain_alignment(all_items, job_domain)

    overall_score = (
        category_scores['certifications'] * 0.35 +
        category_scores['awards'] * 0.20 +
        category_scores['open_source'] * 0.25 +
        category_scores['publications'] * 0.15 +
        category_scores['community'] * 0.05
    )

    if domain_alignment > 0.7:
        overall_score *= 1.2
    elif domain_alignment < 0.3:
        overall_score *= 0.8

    overall_score = min(1.0, overall_score)

    return {
        'overall_score': overall_score,
        'certifications': certifications,
        'awards': awards,
        'open_source': open_source,
        'publications': publications,
        'community': community,
        'category_scores': category_scores,
        'domain_alignment': domain_alignment,
        'total_items': len(all_items)
    }

if __name__ == '__main__':

    sample_resume = """
    Certifications:
    - AWS Solutions Architect Professional
    - Certified Kubernetes Administrator (CKA)
    - Oracle Certified Java Developer

    Awards:
    - Employee of the Year 2023
    - Innovation Award for ML Platform
    - Technical Excellence Recognition

    Open Source:
    - Contributor to Kubernetes project (50+ commits)
    - Maintainer of popular Python library (2k+ stars on GitHub)
    - Active in Apache Spark community

    Publications:
    - "Scalable ML Architectures" - IEEE Conference 2023
    - Technical blog with 10k+ monthly readers
    - Co-author of "Cloud Native Development" book

    Speaking:
    - Keynote speaker at DevOps Summit 2023
    - Regular speaker at local tech meetups
    - Workshop instructor for cloud technologies
    """

    result = calculate_talent_extra_score(sample_resume, 'cloud_infrastructure')

    print("Talent Extra Analysis:")
    for key, value in result.items():
        if key not in ['certifications', 'awards', 'open_source', 'publications', 'community']:
            print(f"{key}: {value}")

    print("\nCategory Breakdown:")
    for category, score in result['category_scores'].items():
        print(f"{category}: {score:.3f}")