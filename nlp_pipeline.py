#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import logging
import re
from typing import List, Dict, Any, Optional
import nltk
from nltk.tokenize import word_tokenize
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from nltk.tag import pos_tag

try:
    import ssl
    try:
        _create_unverified_https_context = ssl._create_unverified_context
    except AttributeError:
        pass
    else:
        ssl._create_default_https_context = _create_unverified_https_context

    nltk.download('stopwords', quiet=True)
    nltk.download('punkt', quiet=True)
    nltk.download('wordnet', quiet=True)
    nltk.download('averaged_perceptron_tagger', quiet=True)
    nltk.download('maxent_ne_chunker', quiet=True)
    nltk.download('words', quiet=True)
except Exception as e:
    print(f"Failed to download NLTK data: {e}")
    print("Continuing with basic tokenization...")

lemmatizer = WordNetLemmatizer()
stop_words = set(stopwords.words('english'))

def process_nlp_with_nltk(raw_text: str) -> List[str]:

    if not raw_text or not isinstance(raw_text, str) or not raw_text.strip():
        return []

    try:

        text = raw_text.lower()

        skill_phrases = [
            'business analysis', 'project management', 'requirements analysis', 'gap analysis',
            'user acceptance testing', 'quality assurance', 'software development life cycle',
            'microsoft excel', 'microsoft project', 'microsoft visio', 'microsoft sharepoint',
            'sql server', 'visual studio', 'web development', 'database design',
            'system analysis', 'process improvement', 'stakeholder management'
        ]

        phrase_mapping = {}
        for i, phrase in enumerate(skill_phrases):
            if phrase in text:
                token_key = f"skillphrase{i}"
                phrase_mapping[token_key] = phrase.replace(' ', '_')
                text = text.replace(phrase, token_key)

        try:
            tokens = word_tokenize(text)
        except LookupError:

            tokens = re.findall(r'\b\w+\b', text)

        for i, token in enumerate(tokens):
            if token in phrase_mapping:
                tokens[i] = phrase_mapping[token]

        processed_tokens = []

        try:
            current_stop_words = stop_words - {'system', 'management', 'development', 'analysis', 'testing', 'quality'}
        except NameError:

            current_stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may', 'might', 'must', 'can', 'this', 'that', 'these', 'those'}

        for token in tokens:

            if (token.replace('_', '').replace('+', '').replace('#', '').replace('.', '').isalnum() and len(token) > 1) or '_' in token:

                if token not in current_stop_words or '_' in token or any(char.isdigit() for char in token):

                    try:
                        if '_' not in token:
                            lemmatized = lemmatizer.lemmatize(token)
                        else:
                            lemmatized = token
                    except (NameError, LookupError):

                        lemmatized = token
                    processed_tokens.append(lemmatized)

        return processed_tokens

    except Exception as e:
        print(f"Error processing text with NLTK: {str(e)}")
        return []

def validate_nlp_output(tokens: List[str]) -> Optional[List[str]]:

    if not tokens or not isinstance(tokens, list):
        return None

    cleaned_tokens = list(set([token.strip() for token in tokens if token.strip()]))

    if len(cleaned_tokens) < 5:
        print("Warning: Very few tokens extracted, may not be a valid CV")

    return cleaned_tokens

def get_nlp_stats(tokens: List[str]) -> dict:

    if not tokens:
        return {
            "total_tokens": 0, 
            "avg_length": 0, 
            "unique_tokens": 0,
            "min_length": 0,
            "max_length": 0
        }

    return {
        "total_tokens": len(tokens),
        "unique_tokens": len(set(tokens)),
        "avg_length": sum(len(token) for token in tokens) / len(tokens),
        "min_length": min(len(token) for token in tokens),
        "max_length": max(len(token) for token in tokens)
    }

if __name__ == '__main__':
    """
    NLP Pipeline module - can be imported and used by other modules
    """
    pass
    print("💡 Usage in your code:")
    print("from nlp_pipeline import process_nlp_with_nltk")
    print("tokens = process_nlp_with_nltk(your_cv_text)")
    print("if tokens:")
    print("    # Continue with skill extraction...")
    print("    pass")