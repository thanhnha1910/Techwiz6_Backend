#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI Resume Ranker - NLP Pipeline Module

Module này cung cấp chức năng xử lý ngôn ngữ tự nhiên (NLP) để tiền xử lý
văn bản CV đã được trích xuất, chuyển đổi thành các token đã được chuẩn hóa.

Author: AI Resume Ranker Team
Version: 1.0
"""

import spacy
from typing import List, Optional

# Load spaCy model globally for performance
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    print("Error: spaCy model 'en_core_web_sm' not found.")
    print("Please install it using: python -m spacy download en_core_web_sm")
    nlp = None


def process_nlp_with_spacy(raw_text: str) -> List[str]:
    """
    Xử lý văn bản thô từ CV bằng spaCy để tạo ra danh sách các token đã được chuẩn hóa.
    
    Quy trình xử lý:
    1. Tokenization - Tách văn bản thành các token
    2. Stopword removal - Loại bỏ các từ dừng
    3. Punctuation removal - Loại bỏ dấu câu
    4. Alphabetic filtering - Chỉ giữ lại các token chứa chữ cái
    5. Lemmatization - Chuyển về dạng nguyên thể và lowercase
    
    Args:
        raw_text (str): Văn bản thô đã được trích xuất từ CV
        
    Returns:
        List[str]: Danh sách các token đã được xử lý và chuẩn hóa
                  Trả về danh sách rỗng nếu input không hợp lệ hoặc có lỗi
    """
    
    # Kiểm tra input hợp lệ
    if not raw_text or not isinstance(raw_text, str) or not raw_text.strip():
        return []
    
    # Kiểm tra spaCy model đã được load
    if nlp is None:
        print("Error: spaCy model not available")
        return []
    
    try:
        # Xử lý văn bản với spaCy
        doc = nlp(raw_text)
        
        # Lọc và xử lý tokens theo yêu cầu
        processed_tokens = [
            token.lemma_.lower()  # Lemmatization và lowercase
            for token in doc
            if not token.is_stop      # Loại bỏ stopwords
            and not token.is_punct    # Loại bỏ punctuation
            and token.is_alpha        # Chỉ giữ tokens chứa chữ cái
            and len(token.lemma_.strip()) > 1  # Loại bỏ tokens quá ngắn
        ]
        
        return processed_tokens
        
    except Exception as e:
        print(f"Error processing text with spaCy: {str(e)}")
        return []


def validate_nlp_output(tokens: List[str]) -> Optional[List[str]]:
    """
    Kiểm tra và làm sạch kết quả đầu ra từ NLP processing.
    
    Args:
        tokens (List[str]): Danh sách tokens cần kiểm tra
        
    Returns:
        Optional[List[str]]: Danh sách tokens đã được validate,
                            None nếu không hợp lệ
    """
    if not tokens or not isinstance(tokens, list):
        return None
    
    # Loại bỏ các token trống và duplicate
    cleaned_tokens = list(set([token.strip() for token in tokens if token.strip()]))
    
    # Kiểm tra số lượng tokens tối thiểu (CV thường có ít nhất 10 từ khóa)
    if len(cleaned_tokens) < 5:
        print("Warning: Very few tokens extracted, may not be a valid CV")
    
    return cleaned_tokens


def get_nlp_stats(tokens: List[str]) -> dict:
    """
    Tính toán thống kê về kết quả NLP processing.
    
    Args:
        tokens (List[str]): Danh sách tokens đã được xử lý
        
    Returns:
        dict: Thống kê bao gồm số lượng tokens, độ dài trung bình, etc.
    """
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
    Demo và test chức năng NLP processing
    """
    print("=== AI RESUME RANKER - NLP PIPELINE DEMO ===")
    print()
    
    # Sample CV text thực tế
    sample_cv_text = """
    Highly skilled Data Scientist with over 5 years of experience in Python, 
    machine learning, and running data analysis projects. Proficient in 
    scikit-learn, pandas, numpy, and deep learning frameworks like TensorFlow 
    and PyTorch. Strong background in statistical analysis, data visualization 
    using matplotlib and seaborn. Experience with SQL databases, cloud platforms 
    (AWS, Azure), and version control systems (Git). Excellent communication 
    skills and ability to work in agile development environments.
    """
    
    print("📄 Sample CV Text:")
    print(f"'{sample_cv_text.strip()}'")
    print()
    
    # Xử lý NLP
    print("🔄 Processing with spaCy NLP Pipeline...")
    processed_tokens = process_nlp_with_spacy(sample_cv_text)
    
    if processed_tokens:
        # Validate kết quả
        validated_tokens = validate_nlp_output(processed_tokens)
        
        if validated_tokens:
            print("✅ NLP Processing successful!")
            print()
            print("🎯 Processed Tokens:")
            print(f"{validated_tokens}")
            print()
            
            # Thống kê
            stats = get_nlp_stats(validated_tokens)
            print("📊 Statistics:")
            print(f"  Total tokens: {stats['total_tokens']}")
            print(f"  Unique tokens: {stats['unique_tokens']}")
            print(f"  Average length: {stats['avg_length']:.1f} characters")
            print(f"  Length range: {stats['min_length']}-{stats['max_length']} characters")
            print()
            
            # So sánh trước và sau
            original_words = sample_cv_text.split()
            print("🔍 Comparison:")
            print(f"  Original words: {len(original_words)}")
            print(f"  Processed tokens: {stats['total_tokens']}")
            print(f"  Reduction: {((len(original_words) - stats['total_tokens']) / len(original_words) * 100):.1f}%")
            
        else:
            print("⚠️ Validation failed")
    else:
        print("❌ NLP Processing failed")
    
    print()
    print("=== DEMO COMPLETED ===")
    print()
    print("💡 Usage in your code:")
    print("from nlp_pipeline import process_nlp_with_spacy")
    print("tokens = process_nlp_with_spacy(your_cv_text)")
    print("if tokens:")
    print("    # Continue with skill extraction...")
    print("    pass")