#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import re
import logging
from typing import List, Dict, Set, Optional, Tuple
from collections import Counter
import nltk
from nltk.corpus import stopwords, names
from nltk.tokenize import word_tokenize, sent_tokenize
from nltk.tag import pos_tag
from nltk.stem import PorterStemmer

logger = logging.getLogger(__name__)

try:
    nltk.data.find('corpora/names')
except LookupError:
    nltk.download('names', quiet=True)

try:
    nltk.data.find('corpora/stopwords')
except LookupError:
    nltk.download('stopwords', quiet=True)

stemmer = PorterStemmer()

SKILL_WHITELIST = {

    'python', 'java', 'javascript', 'typescript', 'c++', 'c#', 'php', 'ruby', 'go', 'rust',
    'swift', 'kotlin', 'scala', 'r', 'matlab', 'perl', 'shell', 'bash', 'powershell',
    'html', 'css', 'sql', 'nosql', 'xml', 'json', 'yaml',

    'django', 'flask', 'fastapi', 'spring', 'express', 'laravel', 'rails', 'asp.net', '.net',
    'react', 'vue', 'angular', 'bootstrap', 'tailwind', 'jquery', 'lodash', 'axios',
    'tensorflow', 'pytorch', 'keras', 'scikit-learn', 'pandas', 'numpy', 'matplotlib', 'seaborn',
    'webpack', 'babel', 'gulp', 'grunt', 'node.js', 'react.js', 'vue.js', 'angular.js',

    'mysql', 'postgresql', 'mongodb', 'redis', 'elasticsearch', 'cassandra', 'oracle',
    'sqlite', 'mariadb', 'dynamodb', 'cosmosdb', 'firestore', 'couchdb', 'neo4j', 'influxdb',

    'aws', 'azure', 'gcp', 'heroku', 'digitalocean', 'linode', 'ec2', 's3', 'lambda',
    'rds', 'cloudfront', 'kubernetes', 'docker', 'terraform', 'ansible', 'jenkins',
    'travis', 'circleci', 'vagrant', 'ci/cd', 'devops',

    'git', 'github', 'gitlab', 'bitbucket', 'jira', 'confluence', 'slack', 'trello', 'asana',
    'postman', 'insomnia', 'visual studio', 'vscode', 'intellij', 'eclipse', 'sublime',
    'atom', 'vim', 'emacs', 'photoshop', 'illustrator', 'figma', 'sketch', 'adobe xd', 'canva',

    'agile', 'scrum', 'kanban', 'waterfall', 'lean', 'six sigma',

    'pmp', 'cissp', 'ceh', 'oscp', 'cisa', 'cism', 'itil', 'prince2', 'comptia',

    'leadership', 'management', 'communication', 'teamwork', 'analytical', 'creative',
    'problem-solving', 'critical thinking', 'project management', 'time management'
}

SKILL_BLACKLIST = {

    'john', 'jane', 'michael', 'sarah', 'david', 'mary', 'robert', 'jennifer',
    'william', 'elizabeth', 'james', 'patricia', 'richard', 'linda', 'charles', 'barbara',
    'thomas', 'susan', 'christopher', 'jessica', 'daniel', 'margaret', 'matthew', 'dorothy',
    'anthony', 'lisa', 'mark', 'nancy', 'donald', 'karen', 'steven', 'betty', 'paul', 'helen',

    'experience', 'years', 'work', 'company', 'project', 'team', 'client', 'customer',
    'business', 'development', 'application', 'system', 'process', 'service', 'solution',
    'technology', 'software', 'hardware', 'network', 'security', 'data', 'information',
    'analysis', 'design', 'implementation', 'testing', 'deployment', 'maintenance',
    'support', 'training', 'documentation', 'requirements', 'specifications', 'architecture',
    'framework', 'platform', 'environment', 'infrastructure', 'database', 'server',
    'application', 'interface', 'integration', 'optimization', 'performance', 'quality',
    'standard', 'methodology', 'approach', 'strategy', 'planning', 'coordination',
    'collaboration', 'communication', 'presentation', 'report', 'meeting', 'discussion',

    'new york', 'california', 'texas', 'florida', 'illinois', 'pennsylvania', 'ohio',
    'georgia', 'north carolina', 'michigan', 'new jersey', 'virginia', 'washington',
    'arizona', 'massachusetts', 'tennessee', 'indiana', 'missouri', 'maryland', 'wisconsin',
    'colorado', 'minnesota', 'south carolina', 'alabama', 'louisiana', 'kentucky', 'oregon',
    'oklahoma', 'connecticut', 'utah', 'iowa', 'nevada', 'arkansas', 'mississippi', 'kansas',
    'new mexico', 'nebraska', 'west virginia', 'idaho', 'hawaii', 'new hampshire', 'maine',
    'montana', 'rhode island', 'delaware', 'south dakota', 'north dakota', 'alaska', 'vermont',
    'wyoming', 'hanoi', 'ho chi minh', 'da nang', 'hai phong', 'can tho', 'bien hoa', 'hue',
    'nha trang', 'buon ma thuot', 'phan thiet', 'long xuyen', 'thai nguyen', 'thanh hoa',
    'rach gia', 'quy nhon', 'vung tau', 'nam dinh', 'phan rang', 'dong hoi', 'tam ky',

    'microsoft', 'google', 'apple', 'amazon', 'facebook', 'meta', 'netflix', 'tesla',
    'uber', 'airbnb', 'spotify', 'twitter', 'linkedin', 'instagram', 'youtube', 'tiktok',
    'samsung', 'sony', 'intel', 'nvidia', 'amd', 'oracle', 'salesforce', 'adobe', 'ibm',
    'cisco', 'vmware', 'red hat', 'mongodb', 'elastic', 'atlassian', 'slack', 'zoom',

    'january', 'february', 'march', 'april', 'may', 'june', 'july', 'august',
    'september', 'october', 'november', 'december', 'monday', 'tuesday', 'wednesday',
    'thursday', 'friday', 'saturday', 'sunday', 'morning', 'afternoon', 'evening', 'night',
    'today', 'yesterday', 'tomorrow', 'week', 'month', 'year', 'day', 'time', 'hour', 'minute',

    'good', 'great', 'excellent', 'outstanding', 'strong', 'solid', 'deep', 'extensive',
    'comprehensive', 'thorough', 'detailed', 'advanced', 'expert', 'senior', 'junior',
    'entry', 'level', 'professional', 'technical', 'business', 'commercial', 'enterprise',
    'corporate', 'industrial', 'academic', 'research', 'innovative', 'creative', 'strategic',
    'operational', 'tactical', 'practical', 'theoretical', 'conceptual', 'analytical',
    'critical', 'logical', 'systematic', 'methodical', 'organized', 'structured', 'flexible',
    'adaptable', 'scalable', 'reliable', 'efficient', 'effective', 'productive', 'successful'
}

try:
    male_names = set(name.lower() for name in names.words('male.txt'))
    female_names = set(name.lower() for name in names.words('female.txt'))
    SKILL_BLACKLIST.update(male_names)
    SKILL_BLACKLIST.update(female_names)
except:
    logger.warning("Could not load NLTK names corpus")

SKILL_CONTEXT_PATTERNS = [
    r'\b(?:experience|skilled|proficient|expert|familiar)\s+(?:in|with)\s+(\w+)',
    r'\b(?:programming|coding|development)\s+(?:in|with|using)\s+(\w+)',
    r'\b(?:knowledge|understanding)\s+of\s+(\w+)',
    r'\b(?:using|utilized|implemented|developed)\s+(\w+)',
    r'\b(?:technologies|tools|frameworks|languages)\s*:?\s*([\w\s,]+)',
    r'\b(?:skills|competencies)\s*:?\s*([\w\s,]+)',
    r'\b(\w+)\s+(?:programming|development|framework|library|database|platform)',
    r'\b(\w+)\s+(?:certification|certified|certificate)',
]

NON_SKILL_CONTEXT_PATTERNS = [
    r'\b(?:mr|mrs|ms|dr|prof|professor)\s+(\w+)',
    r'\b(\w+)\s+(?:university|college|school|institute)',
    r'\b(\w+)\s+(?:company|corporation|inc|ltd|llc)',
    r'\b(?:located|based|situated)\s+(?:in|at)\s+(\w+)',
    r'\b(?:born|graduated|studied)\s+(?:in|at)\s+(\w+)',
    r'\b(\w+)\s+(?:street|avenue|road|boulevard|drive)',
]

def clean_and_filter_skills(text: str, extracted_skills: Set[str]) -> Set[str]:

    if not extracted_skills:
        return set()

    logger.info(f"Filtering {len(extracted_skills)} extracted skills")

    whitelisted_skills = set()
    for skill in extracted_skills:
        skill_lower = skill.lower().strip()
        if skill_lower in SKILL_WHITELIST:
            whitelisted_skills.add(skill_lower)

    filtered_skills = set()
    for skill in whitelisted_skills:
        skill_lower = skill.lower().strip()
        if skill_lower not in SKILL_BLACKLIST:
            filtered_skills.add(skill_lower)

    context_validated_skills = _validate_skills_by_context(text, filtered_skills)

    final_skills = _remove_likely_names_and_non_technical(context_validated_skills, text)

    logger.info(f"Filtered skills: {len(extracted_skills)} -> {len(final_skills)}")
    logger.debug(f"Final skills: {final_skills}")

    return final_skills

def _validate_skills_by_context(text: str, skills: Set[str]) -> Set[str]:

    validated_skills = set()
    text_lower = text.lower()

    for skill in skills:
        skill_lower = skill.lower()

        found_in_positive_context = False
        for pattern in SKILL_CONTEXT_PATTERNS:
            matches = re.finditer(pattern, text_lower, re.IGNORECASE)
            for match in matches:
                if skill_lower in match.group().lower():
                    found_in_positive_context = True
                    break
            if found_in_positive_context:
                break

        found_in_negative_context = False
        for pattern in NON_SKILL_CONTEXT_PATTERNS:
            matches = re.finditer(pattern, text_lower, re.IGNORECASE)
            for match in matches:
                if skill_lower in match.group().lower():
                    found_in_negative_context = True
                    break
            if found_in_negative_context:
                break

        if found_in_positive_context and not found_in_negative_context:
            validated_skills.add(skill_lower)
        elif not found_in_negative_context and skill_lower in SKILL_WHITELIST:

            validated_skills.add(skill_lower)

    return validated_skills

def _remove_likely_names_and_non_technical(skills: Set[str], text: str) -> Set[str]:

    filtered_skills = set()

    for skill in skills:
        skill_lower = skill.lower().strip()

        if skill_lower in SKILL_BLACKLIST:
            continue

        if skill.istitle() and len(skill.split()) == 1 and not _is_technical_term(skill_lower):
            continue

        if len(skill_lower) < 2 or len(skill_lower) > 30:
            continue

        if skill_lower.isdigit():
            continue

        filtered_skills.add(skill_lower)

    return filtered_skills

def _is_technical_term(term: str) -> bool:

    technical_indicators = [
        'js', 'py', 'sql', 'api', 'ui', 'ux', 'ai', 'ml', 'ci', 'cd',
        'sdk', 'ide', 'orm', 'mvc', 'rest', 'soap', 'json', 'xml',
        'html', 'css', 'http', 'https', 'tcp', 'udp', 'ip', 'dns',
        'ssl', 'tls', 'ssh', 'ftp', 'smtp', 'pop', 'imap'
    ]

    term_lower = term.lower()

    if any(indicator in term_lower for indicator in technical_indicators):
        return True

    if re.search(r'\d+|js$|py$|sql$|\.\w+$', term_lower):
        return True

    if term_lower in SKILL_WHITELIST:
        return True

    return False

def extract_skills_with_context(text: str) -> Set[str]:

    if not text or not text.strip():
        return set()

    skills = set()
    text_lower = text.lower()

    for pattern in SKILL_CONTEXT_PATTERNS:
        matches = re.finditer(pattern, text_lower, re.IGNORECASE)
        for match in matches:

            skill_text = match.group(1) if match.groups() else match.group()

            potential_skills = re.split(r'[,;\n\r\t]+', skill_text)

            for skill in potential_skills:
                skill = skill.strip().lower()
                if skill and len(skill) > 1:
                    skills.add(skill)

    return clean_and_filter_skills(text, skills)

def calculate_improved_skill_similarity(resume_skills: Set[str], job_skills: Set[str]) -> float:

    if not job_skills:
        return 0.5

    if not resume_skills:
        return 0.0

    clean_resume_skills = set(skill.lower().strip() for skill in resume_skills)
    clean_job_skills = set(skill.lower().strip() for skill in job_skills)

    exact_matches = clean_resume_skills.intersection(clean_job_skills)
    exact_score = len(exact_matches) / len(clean_job_skills) if clean_job_skills else 0

    remaining_job_skills = clean_job_skills - exact_matches
    remaining_resume_skills = clean_resume_skills - exact_matches

    fuzzy_matches = 0
    matched_resume_skills = set(exact_matches)

    for job_skill in remaining_job_skills:
        for resume_skill in remaining_resume_skills:
            if _calculate_fuzzy_similarity(job_skill, resume_skill) > 0.8:
                fuzzy_matches += 1
                matched_resume_skills.add(resume_skill)
                break

    fuzzy_score = fuzzy_matches / len(clean_job_skills) if clean_job_skills else 0

    base_score = exact_score + (fuzzy_score * 0.7)

    total_matched_skills = len(matched_resume_skills)
    total_job_skills = len(clean_job_skills)

    if total_matched_skills >= total_job_skills:

        extra_skills = len(clean_resume_skills) - total_matched_skills
        if extra_skills > 0:

            skill_bonus = min(0.5, extra_skills * 0.1)
            base_score += skill_bonus

        if base_score >= 1.0:
            base_score += 0.2

    return min(1.0, base_score)

def _calculate_fuzzy_similarity(skill1: str, skill2: str) -> float:

    if skill1 == skill2:
        return 1.0

    if skill1 in skill2 or skill2 in skill1:
        return 0.9

    if len(skill1) > 3 and len(skill2) > 3:
        if skill1[:3] == skill2[:3] or skill1[-3:] == skill2[-3:]:
            return 0.8

    max_len = max(len(skill1), len(skill2))
    if max_len == 0:
        return 1.0

    common_chars = sum(1 for c in skill1 if c in skill2)
    similarity = common_chars / max_len

    return similarity

def get_skill_improvement_suggestions(resume_skills: Set[str], job_skills: Set[str]) -> Dict[str, List[str]]:

    clean_resume_skills = set(skill.lower().strip() for skill in resume_skills)
    clean_job_skills = set(skill.lower().strip() for skill in job_skills)

    missing_skills = clean_job_skills - clean_resume_skills
    matched_skills = clean_job_skills.intersection(clean_resume_skills)
    extra_skills = clean_resume_skills - clean_job_skills

    return {
        'missing_skills': list(missing_skills),
        'matched_skills': list(matched_skills),
        'extra_skills': list(extra_skills),
        'match_percentage': len(matched_skills) / len(clean_job_skills) * 100 if clean_job_skills else 0
    }