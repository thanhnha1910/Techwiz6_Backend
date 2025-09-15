#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import re
import logging
from typing import List, Dict, Set, Optional
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

import nltk
from nltk.tokenize import word_tokenize, sent_tokenize
from nltk.tag import pos_tag
from nltk.chunk import ne_chunk
from nltk.tree import Tree
from nltk.corpus import stopwords
from nltk.stem import PorterStemmer
from skill_dictionary import skill_dict
from skill_filter import clean_and_filter_skills, extract_skills_with_context, calculate_improved_skill_similarity

try:
    from text_extraction import process_text_with_nlp
except ImportError:
    process_text_with_nlp = None
    print("Warning: text_extraction module not available")

try:
    import ssl
    try:
        _create_unverified_https_context = ssl._create_unverified_context
    except AttributeError:
        pass
    else:
        ssl._create_default_https_context = _create_unverified_https_context
except Exception as e:
    logger.warning(f"SSL configuration failed: {e}")

try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt', quiet=True)

try:
    nltk.data.find('tokenizers/punkt_tab')
except (LookupError, OSError):
    try:
        import ssl
        ssl._create_default_https_context = ssl._create_unverified_context
        nltk.download('punkt_tab', quiet=True)
    except Exception as e:
        logger.warning(f"Failed to download punkt_tab: {e}")
        # Fallback to punkt if punkt_tab fails
        try:
            nltk.download('punkt', quiet=True)
        except Exception as e2:
            logger.warning(f"Failed to download punkt: {e2}")

try:
    nltk.data.find('taggers/averaged_perceptron_tagger')
except LookupError:
    nltk.download('averaged_perceptron_tagger', quiet=True)

try:
    nltk.data.find('chunkers/maxent_ne_chunker')
except LookupError:
    nltk.download('maxent_ne_chunker', quiet=True)

try:
    nltk.data.find('corpora/words')
except LookupError:
    nltk.download('words', quiet=True)

try:
    nltk.data.find('corpora/stopwords')
except LookupError:
    nltk.download('stopwords', quiet=True)

from models import SkillDictionary, ExtractedSkill, JobRequirement

logger = logging.getLogger(__name__)

def extract_skills_directly_from_text(text: str, db_session: Optional[Session] = None) -> Dict[str, Set[str]]:

    if not text or not text.strip():
        return {
            'programming_languages': set(),
            'frameworks': set(),
            'databases': set(),
            'cloud_platforms': set(),
            'tools': set(),
            'soft_skills': set(),
            'certifications': set(),
            'named_entities': set()
        }

    logger.info("Starting direct skill extraction from text")

    nlp_result = None
    if process_text_with_nlp:
        try:
            nlp_result = process_text_with_nlp(text)
        except Exception as e:
            logger.warning(f"NLP processing failed: {e}")

    skills = {
        'programming_languages': set(),
        'frameworks': set(),
        'databases': set(),
        'cloud_platforms': set(),
        'tools': set(),
        'soft_skills': set(),
        'certifications': set(),
        'named_entities': set()
    }

    if nlp_result and nlp_result.get('named_entities'):
        for entity in nlp_result['named_entities']:
            if entity.get('label') in ['PERSON', 'ORG', 'GPE']:
                skills['named_entities'].add(entity.get('text', '').strip())

    skill_patterns = {
        'programming_languages': [
            r'\b(?:python|java|javascript|typescript|c\+\+|c#|php|ruby|go|rust|swift|kotlin|scala|r|matlab|perl|shell|bash|powershell)\b',
            r'\b(?:html|css|sql|nosql|xml|json|yaml)\b',
            r'\b(?:node\.?js|react\.?js|vue\.?js|angular\.?js)\b'
        ],
        'frameworks': [
            r'\b(?:django|flask|fastapi|spring|express|laravel|rails|asp\.net|\.net|react|vue|angular|bootstrap|tailwind)\b',
            r'\b(?:tensorflow|pytorch|keras|scikit-learn|pandas|numpy|matplotlib|seaborn)\b',
            r'\b(?:jquery|lodash|axios|webpack|babel|gulp|grunt)\b'
        ],
        'databases': [
            r'\b(?:mysql|postgresql|mongodb|redis|elasticsearch|cassandra|oracle|sql\s+server|sqlite|mariadb)\b',
            r'\b(?:dynamodb|cosmosdb|firestore|couchdb|neo4j|influxdb)\b'
        ],
        'cloud_platforms': [
            r'\b(?:aws|amazon\s+web\s+services|azure|google\s+cloud|gcp|heroku|digitalocean|linode)\b',
            r'\b(?:ec2|s3|lambda|rds|cloudfront|kubernetes|docker|terraform|ansible)\b'
        ],
        'tools': [
            r'\b(?:git|github|gitlab|bitbucket|jira|confluence|slack|trello|asana)\b',
            r'\b(?:jenkins|travis|circleci|docker|kubernetes|vagrant|postman|insomnia)\b',
            r'\b(?:visual\s+studio|vscode|intellij|eclipse|sublime|atom|vim|emacs)\b',
            r'\b(?:photoshop|illustrator|figma|sketch|adobe\s+xd|canva)\b'
        ],
        'soft_skills': [
            r'\b(?:leadership|teamwork|communication|problem[\s-]solving|analytical|creative|innovative)\b',
            r'\b(?:project\s+management|time\s+management|critical\s+thinking|adaptability|collaboration)\b',
            r'\b(?:agile|scrum|kanban|waterfall|devops|ci/cd)\b'
        ],
        'certifications': [
            r'\b(?:aws\s+certified|azure\s+certified|google\s+certified|cisco|comptia|pmp|scrum\s+master)\b',
            r'\b(?:cissp|ceh|oscp|cisa|cism|itil|prince2)\b'
        ]
    }

    text_lower = text.lower()
    for category, patterns in skill_patterns.items():
        for pattern in patterns:
            matches = re.finditer(pattern, text_lower, re.IGNORECASE)
            for match in matches:
                skill_text = match.group().strip()
                if len(skill_text) > 1:
                    skills[category].add(skill_text)

    if nlp_result and nlp_result.get('pos_tags'):
        for word, pos in nlp_result['pos_tags']:
            if pos in ['NNP', 'NNPS'] and len(word) > 2:
                word_lower = word.lower()

                if _is_likely_technical_skill(word_lower):
                    skills['tools'].add(word_lower)

    context_skills = extract_skills_with_context(text)
    for skill in context_skills:
        skills['tools'].add(skill)

    all_extracted_skills = set()
    for category_skills in skills.values():
        all_extracted_skills.update(category_skills)

    filtered_skills = clean_and_filter_skills(text, all_extracted_skills)

    for category in skills.keys():
        if category != 'named_entities':
            skills[category] = skills[category].intersection(filtered_skills)

    if db_session:
        try:
            skills = _validate_and_enrich_skills(skills, db_session)
        except Exception as e:
            logger.warning(f"Skill validation failed: {e}")

    total_skills = sum(len(skill_set) for skill_set in skills.values())
    logger.info(f"Extracted {total_skills} skills directly from text")

    return skills

def _is_likely_technical_skill(word: str) -> bool:

    technical_indicators = [
        'js', 'py', 'sql', 'api', 'ui', 'ux', 'ai', 'ml', 'ci', 'cd',
        'sdk', 'ide', 'orm', 'mvc', 'rest', 'soap', 'json', 'xml'
    ]

    if any(indicator in word for indicator in technical_indicators):
        return True

    if re.search(r'\d+|js$|py$|sql$', word):
        return True

    return False

def _validate_and_enrich_skills(skills: Dict[str, Set[str]], db_session: Session) -> Dict[str, Set[str]]:

    try:

        skill_records = db_session.query(SkillDictionary).all()
        skill_dict_lower = {skill.skill_name.lower(): skill for skill in skill_records}

        validated_skills = {
            'programming_languages': set(),
            'frameworks': set(),
            'databases': set(),
            'cloud_platforms': set(),
            'tools': set(),
            'soft_skills': set(),
            'certifications': set(),
            'named_entities': skills['named_entities']
        }

        for category, skill_set in skills.items():
            if category == 'named_entities':
                continue

            for skill in skill_set:
                skill_lower = skill.lower()

                if skill_lower in skill_dict_lower:
                    validated_skills[category].add(skill_dict_lower[skill_lower].skill_name)
                else:

                    found_via_synonym = False
                    for dict_skill in skill_records:
                        if dict_skill.synonyms:
                            try:
                                synonyms = dict_skill.synonyms if isinstance(dict_skill.synonyms, list) else [s.strip() for s in dict_skill.synonyms.split(',')]
                                for synonym in synonyms:
                                    if isinstance(synonym, str) and synonym.lower() == skill_lower:
                                        validated_skills[category].add(dict_skill.skill_name)
                                        found_via_synonym = True
                                        break
                            except Exception:
                                continue
                        if found_via_synonym:
                            break

                    if not found_via_synonym:
                        validated_skills[category].add(skill)

        return validated_skills

    except Exception as e:
        logger.warning(f"Skill validation failed: {e}")
        return skills

def extract_skills_from_cv(tokens: List[str], db_session: Session, original_text: str = None) -> Set[SkillDictionary]:

    logger.info("Starting hybrid skill extraction from CV")

    extracted_skills = set()

    if original_text:
        logger.info("Phase 1: Direct skill extraction from original text")
        try:

            nlp_result = None
            if process_text_with_nlp:
                nlp_result = process_text_with_nlp(original_text)
                logger.info(f"NLP processing completed: {len(nlp_result.get('tokens', []))} tokens")

            direct_skills_dict = extract_skills_directly_from_text(original_text, db_session)

            for category, skills in direct_skills_dict.items():
                for skill_name in skills:

                    existing_skill = db_session.query(SkillDictionary).filter(
                        SkillDictionary.skill_name.ilike(f"%{skill_name}%")
                    ).first()

                    if existing_skill:
                        extracted_skills.add(existing_skill)
                    else:

                        temp_skill = SkillDictionary(
                            skill_name=skill_name,
                            weight=1.0
                        )
                        extracted_skills.add(temp_skill)

            logger.info(f"Direct extraction found {len(extracted_skills)} skills")

        except Exception as e:
            logger.error(f"Direct extraction failed: {e}")

    logger.info("Phase 2: Dictionary-based skill extraction from tokens")
    try:

        all_skills = db_session.query(SkillDictionary).all()
        skill_names = {skill.skill_name.lower(): skill for skill in all_skills}

        for token in tokens:
            token_lower = token.lower()

            if token_lower in skill_names:
                extracted_skills.add(skill_names[token_lower])
                continue

            for skill in all_skills:
                if skill.synonyms:
                    synonyms = [s.strip().lower() for s in skill.synonyms.split(',')]
                    if token_lower in synonyms:
                        extracted_skills.add(skill)
                        break

            for skill_name, skill_obj in skill_names.items():
                if token_lower in skill_name or skill_name in token_lower:
                    if len(token_lower) > 2:
                        extracted_skills.add(skill_obj)
                        break

        logger.info(f"Dictionary-based extraction found additional skills")

    except Exception as e:
        logger.error(f"Dictionary-based extraction failed: {e}")

    logger.info(f"Total extracted skills: {len(extracted_skills)}")
    return extracted_skills

def extract_requirements_from_jd(raw_jd_text: str) -> Dict[str, Set[str]]:

    try:
        logger.info("Starting requirement extraction from Job Description")

        if not raw_jd_text or not raw_jd_text.strip():
            logger.warning("Empty or invalid job description text")
            return {'SKILL': set(), 'EXPERIENCE': set(), 'DEGREE': set()}

        requirements = {
            'SKILL': set(),
            'EXPERIENCE': set(), 
            'DEGREE': set()
        }

        try:

            tokens = word_tokenize(raw_jd_text)
            pos_tags = pos_tag(tokens)

            tree = ne_chunk(pos_tags)

            for subtree in tree:
                if isinstance(subtree, Tree):
                    entity_name = ' '.join([token for token, pos in subtree.leaves()])
                    entity_label = subtree.label()

                    if entity_label in ['ORGANIZATION', 'GPE']:

                        if _is_likely_skill(entity_name):
                            requirements['SKILL'].add(entity_name)
                            logger.debug(f"Found skill via NER: {entity_name}")

        except Exception as e:
            logger.warning(f"NLTK NER failed: {str(e)}, falling back to rule-based only")

        requirements = _extract_requirements_rule_based(raw_jd_text, requirements)

        requirements = _clean_requirements(requirements)

        total_found = sum(len(reqs) for reqs in requirements.values())
        logger.info(f"Successfully extracted {total_found} requirements from JD")
        logger.info(f"Skills: {len(requirements['SKILL'])}, Experience: {len(requirements['EXPERIENCE'])}, Degrees: {len(requirements['DEGREE'])}")

        return requirements

    except Exception as e:
        logger.error(f"Error during requirement extraction: {str(e)}")
        raise

def _is_likely_skill(text: str) -> bool:

    skill_keywords = {
        'python', 'java', 'javascript', 'sql', 'html', 'css', 'react', 'angular', 'vue',
        'node', 'express', 'django', 'flask', 'spring', 'hibernate', 'mongodb', 'mysql',
        'postgresql', 'redis', 'docker', 'kubernetes', 'aws', 'azure', 'gcp', 'git',
        'machine learning', 'deep learning', 'ai', 'data science', 'analytics',
        'tensorflow', 'pytorch', 'scikit-learn', 'pandas', 'numpy', 'matplotlib'
    }

    text_lower = text.lower()

    if text_lower in skill_keywords:
        return True

    for keyword in skill_keywords:
        if keyword in text_lower or text_lower in keyword:
            return True

    tech_patterns = [
        r'\b\w+\.js\b',
        r'\b\w+py\b',
        r'\b\w+sql\b',
    ]

    for pattern in tech_patterns:
        if re.search(pattern, text_lower):
            return True

    return False

def _extract_requirements_rule_based(text: str, requirements: Dict[str, Set[str]]) -> Dict[str, Set[str]]:

    text_lower = text.lower()

    experience_patterns = [
        r'(\d+)\+?\s*years?\s*of\s*experience',
        r'(\d+)\+?\s*years?\s*experience',
        r'minimum\s*(\d+)\s*years?',
        r'at\s*least\s*(\d+)\s*years?',
        r'(\d+)\+?\s*yrs?\s*exp',
    ]

    for pattern in experience_patterns:
        matches = re.finditer(pattern, text_lower)
        for match in matches:
            years = match.group(1)
            exp_text = f"{years} years"
            requirements['EXPERIENCE'].add(exp_text)
            logger.debug(f"Found experience requirement: {exp_text}")

    degree_patterns = [
        r'bachelor[\'\'s]*\s*degree',
        r'master[\'\'s]*\s*degree', 
        r'phd|ph\.d',
        r'doctorate',
        r'bs|ba\s*degree',
        r'ms|ma\s*degree',
        r'undergraduate\s*degree',
        r'graduate\s*degree'
    ]

    for pattern in degree_patterns:
        matches = re.finditer(pattern, text_lower)
        for match in matches:
            degree_text = match.group(0).title()
            requirements['DEGREE'].add(degree_text)
            logger.debug(f"Found degree requirement: {degree_text}")

    skill_patterns = [
        r'\b(python|java|javascript|js|html|css|sql|php|c\+\+|c#|ruby|go|rust|swift)\b',
        r'\b(react|angular|vue|node|express|django|flask|spring|laravel)\b',
        r'\b(aws|azure|gcp|docker|kubernetes|git|jenkins|ci/cd)\b',
        r'\b(mysql|postgresql|mongodb|redis|elasticsearch)\b',
        r'\b(machine\s*learning|deep\s*learning|data\s*science|ai|analytics)\b'
    ]

    project_management_patterns = [
        r'\b(pmp|project\s*management\s*professional)\b',
        r'\b(agile|scrum|kanban|lean)\b',
        r'\b(ms\s*project|microsoft\s*project|smartsheet)\b',
        r'\b(jira|confluence|trello|asana)\b',
        r'\b(waterfall|prince2|six\s*sigma)\b',
        r'\b(risk\s*management|stakeholder\s*management)\b',
        r'\b(business\s*analysis|requirements\s*gathering)\b',
        r'\b(pmi|certified\s*scrummaster|csm|psm)\b'
    ]

    for pattern in skill_patterns:
        matches = re.finditer(pattern, text_lower)
        for match in matches:
            skill_text = match.group(0).strip()

            skill_text = _normalize_skill_name(skill_text)
            requirements['SKILL'].add(skill_text)
            logger.debug(f"Found skill via rule-based: {skill_text}")

    for pattern in project_management_patterns:
        matches = re.finditer(pattern, text_lower)
        for match in matches:
            skill_text = match.group(0).strip()

            skill_text = _normalize_skill_name(skill_text)
            requirements['SKILL'].add(skill_text)
            logger.debug(f"Found PM skill via rule-based: {skill_text}")

    _extract_skills_from_dictionary(text_lower, requirements)

    return requirements

def _extract_skills_from_dictionary(text: str, requirements: Dict[str, Set[str]]):

    for category_name, category_skills in skill_dict.skills_db.items():
        for skill_name, skill_data in category_skills.items():
            synonyms = skill_data.get('synonyms', [])

            for synonym in synonyms:

                if ' ' in synonym:

                    pattern = r'\b' + re.escape(synonym).replace('\\ ', '\\s*') + r'\b'
                else:

                    pattern = r'\b' + re.escape(synonym) + r'\b'

                if re.search(pattern, text, re.IGNORECASE):
                    requirements['SKILL'].add(skill_name)
                    logger.debug(f"Found skill via dictionary: {skill_name} (matched: {synonym})")
                    break

def _normalize_skill_name(skill: str) -> str:

    skill_mapping = {
        'js': 'JavaScript',
        'javascript': 'JavaScript',
        'python': 'Python',
        'java': 'Java',
        'html': 'HTML',
        'css': 'CSS',
        'sql': 'SQL',
        'php': 'PHP',
        'c++': 'C++',
        'c#': 'C#',
        'react': 'React',
        'angular': 'Angular',
        'vue': 'Vue.js',
        'node': 'Node.js',
        'aws': 'AWS',
        'azure': 'Azure',
        'gcp': 'Google Cloud Platform',
        'machine learning': 'Machine Learning',
        'deep learning': 'Deep Learning',
        'data science': 'Data Science',
        'pmp': 'PMP',
        'project management professional': 'Project Management Professional',
        'agile': 'Agile',
        'scrum': 'Scrum',
        'kanban': 'Kanban',
        'ms project': 'Microsoft Project',
        'microsoft project': 'Microsoft Project',
        'jira': 'JIRA',
        'confluence': 'Confluence',
        'waterfall': 'Waterfall',
        'prince2': 'PRINCE2',
        'six sigma': 'Six Sigma',
        'business analysis': 'Business Analysis',
        'requirements gathering': 'Requirements Gathering',
        'pmi': 'PMI',
        'certified scrummaster': 'Certified ScrumMaster',
        'csm': 'Certified ScrumMaster',
        'psm': 'Professional Scrum Master'
    }

    skill_lower = skill.lower().strip()
    return skill_mapping.get(skill_lower, skill.title())

def _clean_requirements(requirements: Dict[str, Set[str]]) -> Dict[str, Set[str]]:

    cleaned = {}

    for category, items in requirements.items():
        cleaned_items = set()

        for item in items:

            cleaned_item = item.strip()
            if cleaned_item and len(cleaned_item) > 1:
                cleaned_items.add(cleaned_item)

        cleaned[category] = cleaned_items

    return cleaned

def get_skill_extraction_stats(tokens: List[str], db_session: Session) -> Dict[str, int]:

    try:
        total_skills_in_db = db_session.query(SkillDictionary).count()
        found_skills = extract_skills_from_cv(tokens, db_session)

        return {
            'total_tokens': len(tokens),
            'total_skills_in_dictionary': total_skills_in_db,
            'skills_found': len(found_skills),
            'extraction_rate': len(found_skills) / total_skills_in_db if total_skills_in_db > 0 else 0
        }
    except Exception as e:
        logger.error(f"Error getting extraction stats: {str(e)}")
        return {}

def get_jd_extraction_stats(jd_text: str) -> Dict[str, int]:

    try:
        requirements = extract_requirements_from_jd(jd_text)

        return {
            'text_length': len(jd_text),
            'total_requirements': sum(len(reqs) for reqs in requirements.values()),
            'skills_found': len(requirements.get('SKILL', set())),
            'experience_found': len(requirements.get('EXPERIENCE', set())),
            'degrees_found': len(requirements.get('DEGREE', set()))
        }
    except Exception as e:
        logger.error(f"Error getting JD extraction stats: {str(e)}")
        return {}