#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
from pathlib import Path
from typing import Dict, List, Tuple, Optional

try:
    from docx import Document
except ImportError:
    Document = None

try:
    import PyPDF2
except ImportError:
    PyPDF2 = None

try:
    import nltk
    from nltk.tokenize import word_tokenize, sent_tokenize
    from nltk.corpus import stopwords
    from nltk.stem import PorterStemmer
    from nltk.tag import pos_tag
    from nltk.chunk import ne_chunk
    from nltk.tree import Tree
    import ssl

    try:
        _create_unverified_https_context = ssl._create_unverified_context
    except AttributeError:
        pass
    else:
        ssl._create_default_https_context = _create_unverified_https_context
except ImportError:
    nltk = None
    print("Warning: NLTK not available, NLP processing will be limited")

def extract_text_from_file(file_path):

    if not os.path.exists(file_path):
        print(f"Lỗi: File không tồn tại tại đường dẫn '{file_path}'")
        return None

    file_extension = Path(file_path).suffix.lower()

    if file_extension not in ['.docx', '.pdf']:
        print(f"Lỗi: Định dạng file '{file_extension}' không được hỗ trợ. Chỉ hỗ trợ .docx và .pdf.")
        return None

    try:

        if file_extension == '.docx':
            if Document is None:
                print("Lỗi: Thư viện python-docx không khả dụng")
                return None

            doc = Document(file_path)
            text_content = []

            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text_content.append(paragraph.text.strip())

            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        if cell.text.strip():
                            text_content.append(cell.text.strip())

            return '\n'.join(text_content)

        elif file_extension == '.pdf':
            if PyPDF2 is None:
                print("Lỗi: Thư viện PyPDF2 không khả dụng")
                return None

            with open(file_path, 'rb') as pdf_file:
                pdf_reader = PyPDF2.PdfReader(pdf_file)
                text_content = []

                for page_num in range(len(pdf_reader.pages)):
                    page = pdf_reader.pages[page_num]
                    page_text = page.extract_text()

                    if page_text.strip():
                        text_content.append(page_text.strip())

                return '\n'.join(text_content)

    except FileNotFoundError:
        print(f"Lỗi: File không tồn tại tại đường dẫn '{file_path}'")
        return None

    except PyPDF2.errors.PdfReadError:
        print("Lỗi: File PDF có thể bị hỏng hoặc được mã hóa")
        return None

    except Exception as e:
        print(f"Lỗi: File có thể bị hỏng hoặc không thể đọc được. Chi tiết: {str(e)}")
        return None

def validate_extracted_text(text):

    if not text or not text.strip():
        return None

    cleaned_text = ' '.join(text.split())

    if len(cleaned_text) < 50:
        print("Cảnh báo: Nội dung trích xuất có vẻ quá ngắn, có thể không phải là CV hợp lệ")

    return cleaned_text

def process_text_with_nlp(text: str) -> Dict[str, any]:

    if not text or not text.strip():
        return {
            'tokens': [],
            'filtered_tokens': [],
            'stemmed_tokens': [],
            'pos_tags': [],
            'named_entities': [],
            'sentences': []
        }

    if nltk is None:
        print("Warning: NLTK not available, returning basic tokenization")

        basic_tokens = text.lower().split()
        return {
            'tokens': basic_tokens,
            'filtered_tokens': basic_tokens,
            'stemmed_tokens': basic_tokens,
            'pos_tags': [],
            'named_entities': [],
            'sentences': [text]
        }

    try:

        sentences = sent_tokenize(text)

        tokens = word_tokenize(text.lower())

        try:
            stop_words = set(stopwords.words('english'))
        except LookupError:

            stop_words = set(['the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should'])

        filtered_tokens = [token for token in tokens if token.isalnum() and token not in stop_words and len(token) > 2]

        stemmer = PorterStemmer()
        stemmed_tokens = [stemmer.stem(token) for token in filtered_tokens]

        original_tokens = word_tokenize(text)
        pos_tags = pos_tag(original_tokens)

        named_entities = []
        try:
            tree = ne_chunk(pos_tags)
            for subtree in tree:
                if isinstance(subtree, Tree):
                    entity_name = ' '.join([token for token, pos in subtree.leaves()])
                    entity_label = subtree.label()
                    named_entities.append({
                        'text': entity_name,
                        'label': entity_label
                    })
        except Exception as e:
            print(f"Warning: NER processing failed: {e}")

        return {
            'tokens': tokens,
            'filtered_tokens': filtered_tokens,
            'stemmed_tokens': stemmed_tokens,
            'pos_tags': pos_tags,
            'named_entities': named_entities,
            'sentences': sentences
        }

    except Exception as e:
        print(f"Error in NLP processing: {e}")

        basic_tokens = text.lower().split()
        return {
            'tokens': basic_tokens,
            'filtered_tokens': basic_tokens,
            'stemmed_tokens': basic_tokens,
            'pos_tags': [],
            'named_entities': [],
            'sentences': [text]
        }

if __name__ == '__main__':
    """
    Text Extraction module - can be imported and used by other modules
    """

    sample_text = "John Doe is a Python developer with experience in Django, React, and AWS. He has a Bachelor's degree in Computer Science."
    result = process_text_with_nlp(sample_text)
    print("NLP Processing Test:")
    print(f"Tokens: {result['tokens'][:10]}...")
    print(f"Filtered tokens: {result['filtered_tokens'][:10]}...")
    print(f"Named entities: {result['named_entities']}")