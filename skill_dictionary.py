#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
import logging
from typing import Dict, List, Set

logger = logging.getLogger(__name__)

class SkillDictionary:

    def __init__(self):
        self.skills_db = self._load_default_skills()

    def _load_default_skills(self) -> Dict:

        return {
            'programming_languages': {
                'Python': {'synonyms': ['python', 'py'], 'weight': 1.0},
                'Java': {'synonyms': ['java'], 'weight': 1.0},
                'JavaScript': {'synonyms': ['javascript', 'js', 'node.js', 'nodejs'], 'weight': 1.0},
                'C++': {'synonyms': ['c++', 'cpp', 'c plus plus'], 'weight': 1.0},
                'C#': {'synonyms': ['c#', 'csharp', 'c sharp'], 'weight': 1.0},
                'PHP': {'synonyms': ['php'], 'weight': 1.0},
                'Ruby': {'synonyms': ['ruby'], 'weight': 1.0},
                'Go': {'synonyms': ['go', 'golang'], 'weight': 1.0},
                'Rust': {'synonyms': ['rust'], 'weight': 1.0},
                'Swift': {'synonyms': ['swift'], 'weight': 1.0},
                'Kotlin': {'synonyms': ['kotlin'], 'weight': 1.0}
            },
            'frameworks': {
                'React': {'synonyms': ['react', 'reactjs', 'react.js'], 'weight': 1.0},
                'Angular': {'synonyms': ['angular', 'angularjs'], 'weight': 1.0},
                'Vue': {'synonyms': ['vue', 'vuejs', 'vue.js'], 'weight': 1.0},
                'Django': {'synonyms': ['django'], 'weight': 1.0},
                'Flask': {'synonyms': ['flask'], 'weight': 1.0},
                'Spring': {'synonyms': ['spring', 'spring boot', 'springboot'], 'weight': 1.0},
                'Laravel': {'synonyms': ['laravel'], 'weight': 1.0},
                'Express': {'synonyms': ['express', 'expressjs', 'express.js'], 'weight': 1.0}
            },
            'databases': {
                'MySQL': {'synonyms': ['mysql'], 'weight': 1.0},
                'PostgreSQL': {'synonyms': ['postgresql', 'postgres'], 'weight': 1.0},
                'MongoDB': {'synonyms': ['mongodb', 'mongo'], 'weight': 1.0},
                'Redis': {'synonyms': ['redis'], 'weight': 1.0},
                'Oracle': {'synonyms': ['oracle', 'oracle db'], 'weight': 1.0},
                'SQL Server': {'synonyms': ['sql server', 'mssql', 'microsoft sql server'], 'weight': 1.0}
            },
            'project_management': {
                'PMP': {'synonyms': ['pmp', 'project management professional'], 'weight': 1.2},
                'Project Management': {'synonyms': ['project management', 'pm', 'project manager'], 'weight': 1.1},
                'Agile': {'synonyms': ['agile', 'agile methodology'], 'weight': 1.1},
                'Scrum': {'synonyms': ['scrum', 'scrum methodology'], 'weight': 1.1},
                'Kanban': {'synonyms': ['kanban'], 'weight': 1.0},
                'Microsoft Project': {'synonyms': ['ms project', 'microsoft project', 'ms proj'], 'weight': 1.0},
                'Smartsheet': {'synonyms': ['smartsheet'], 'weight': 1.0},
                'JIRA': {'synonyms': ['jira', 'atlassian jira'], 'weight': 1.0},
                'Confluence': {'synonyms': ['confluence'], 'weight': 0.8},
                'Trello': {'synonyms': ['trello'], 'weight': 0.8},
                'Asana': {'synonyms': ['asana'], 'weight': 0.8},
                'Waterfall': {'synonyms': ['waterfall', 'waterfall methodology'], 'weight': 0.9},
                'PRINCE2': {'synonyms': ['prince2', 'prince 2'], 'weight': 1.1},
                'Six Sigma': {'synonyms': ['six sigma', '6 sigma'], 'weight': 1.0},
                'SDLC': {'synonyms': ['sdlc', 'software development life cycle', 'system development life cycle'], 'weight': 1.0}
            },
            'business_analysis': {
                'Business Analysis': {'synonyms': ['business analysis', 'ba', 'business analyst'], 'weight': 1.1},
                'Requirements Gathering': {'synonyms': ['requirements gathering', 'requirement analysis', 'requirements analysis'], 'weight': 1.0},
                'Requirements Analysis': {'synonyms': ['requirements analysis', 'requirement gathering', 'business requirements'], 'weight': 1.0},
                'Gap Analysis': {'synonyms': ['gap analysis', 'gap assessment', 'current state analysis'], 'weight': 1.0},
                'Stakeholder Management': {'synonyms': ['stakeholder management', 'stakeholder engagement'], 'weight': 1.0},
                'Risk Management': {'synonyms': ['risk management', 'risk assessment', 'risk analysis'], 'weight': 1.0},
                'Process Improvement': {'synonyms': ['process improvement', 'process optimization', 'business process improvement'], 'weight': 1.0},
                'UAT': {'synonyms': ['uat', 'user acceptance testing', 'user acceptance test'], 'weight': 1.0},
                'QA': {'synonyms': ['qa', 'quality assurance', 'quality control'], 'weight': 1.0},
                'Testing': {'synonyms': ['testing', 'test execution', 'software testing'], 'weight': 1.0}
            },
            'certifications': {
                'PMI': {'synonyms': ['pmi', 'project management institute'], 'weight': 1.1},
                'Certified ScrumMaster': {'synonyms': ['csm', 'certified scrummaster', 'certified scrum master'], 'weight': 1.1},
                'Professional Scrum Master': {'synonyms': ['psm', 'professional scrum master'], 'weight': 1.1},
                'AWS Certified': {'synonyms': ['aws certified', 'amazon web services certified'], 'weight': 1.0},
                'Azure Certified': {'synonyms': ['azure certified', 'microsoft azure certified'], 'weight': 1.0}
            },
            'cloud_platforms': {
                'AWS': {'synonyms': ['aws', 'amazon web services'], 'weight': 1.0},
                'Azure': {'synonyms': ['azure', 'microsoft azure'], 'weight': 1.0},
                'Google Cloud': {'synonyms': ['gcp', 'google cloud platform', 'google cloud'], 'weight': 1.0},
                'Docker': {'synonyms': ['docker'], 'weight': 1.0},
                'Kubernetes': {'synonyms': ['kubernetes', 'k8s'], 'weight': 1.0}
            },
            'office_tools': {
                'Excel': {'synonyms': ['excel', 'microsoft excel', 'ms excel', 'spreadsheet'], 'weight': 1.0},
                'Visio': {'synonyms': ['visio', 'microsoft visio', 'ms visio'], 'weight': 1.0},
                'SharePoint': {'synonyms': ['sharepoint', 'microsoft sharepoint', 'ms sharepoint'], 'weight': 1.0},
                'PowerPoint': {'synonyms': ['powerpoint', 'microsoft powerpoint', 'ms powerpoint', 'ppt'], 'weight': 0.8},
                'Word': {'synonyms': ['word', 'microsoft word', 'ms word'], 'weight': 0.8},
                'Outlook': {'synonyms': ['outlook', 'microsoft outlook', 'ms outlook'], 'weight': 0.7}
            }
        }

    def get_all_skills(self) -> Set[str]:

        all_skills = set()
        for category in self.skills_db.values():
            for skill_name in category.keys():
                all_skills.add(skill_name)
        return all_skills

    def get_skills_by_category(self, category: str) -> Set[str]:

        if category in self.skills_db:
            return set(self.skills_db[category].keys())
        return set()

    def find_skill_by_synonym(self, text: str) -> str:

        text_lower = text.lower().strip()

        for category in self.skills_db.values():
            for skill_name, skill_data in category.items():
                synonyms = skill_data.get('synonyms', [])
                if text_lower in [s.lower() for s in synonyms]:
                    return skill_name

        return text

    def get_skill_weight(self, skill_name: str) -> float:

        for category in self.skills_db.values():
            if skill_name in category:
                return category[skill_name].get('weight', 1.0)
        return 1.0

    def add_skill(self, category: str, skill_name: str, synonyms: List[str], weight: float = 1.0):

        if category not in self.skills_db:
            self.skills_db[category] = {}

        self.skills_db[category][skill_name] = {
            'synonyms': synonyms,
            'weight': weight
        }

        logger.info(f"Added skill: {skill_name} to category: {category}")

    def export_to_json(self, file_path: str):

        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(self.skills_db, f, ensure_ascii=False, indent=2)
            logger.info(f"Exported skill dictionary to: {file_path}")
        except Exception as e:
            logger.error(f"Error exporting skill dictionary: {e}")

    def load_from_json(self, file_path: str):

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                self.skills_db = json.load(f)
            logger.info(f"Loaded skill dictionary from: {file_path}")
        except Exception as e:
            logger.error(f"Error loading skill dictionary: {e}")

            self.skills_db = self._load_default_skills()

skill_dict = SkillDictionary()