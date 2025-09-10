#!/usr/bin/env python3
"""
Test script for AI Resume Ranker API endpoints
Usage: python3 test_api.py
"""

import requests
import json
import os
from pathlib import Path

# API base URL
BASE_URL = "http://127.0.0.1:5001"

def test_health_check():
    """Test health check endpoint"""
    print("\n=== Testing Health Check ===")
    try:
        response = requests.get(f"{BASE_URL}/health")
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.json()}")
        return response.status_code == 200
    except Exception as e:
        print(f"Error: {e}")
        return False

def test_login():
    """Test login endpoint"""
    print("\n=== Testing Login ===")
    try:
        # Test valid login
        login_data = {
            "username": "recruiter1",
            "password": "password123",
            "role": "recruiter"
        }
        response = requests.post(f"{BASE_URL}/api/login", json=login_data)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.json()}")
        
        # Test invalid login
        invalid_data = {
            "username": "invalid",
            "password": "wrong",
            "role": "recruiter"
        }
        response = requests.post(f"{BASE_URL}/api/login", json=invalid_data)
        print(f"Invalid login - Status Code: {response.status_code}")
        print(f"Invalid login - Response: {response.json()}")
        
        return True
    except Exception as e:
        print(f"Error: {e}")
        return False

def test_text_extraction():
    """Test text extraction endpoint"""
    print("\n=== Testing Text Extraction ===")
    try:
        # Create a simple test DOCX file using python-docx
        try:
            from docx import Document
            test_file_path = "/tmp/test_resume.docx"
            doc = Document()
            doc.add_paragraph("John Doe")
            doc.add_paragraph("Software Engineer")
            doc.add_paragraph("Experience: 5 years in Python development")
            doc.save(test_file_path)
            
            with open(test_file_path, 'rb') as f:
                files = {'file': ('test_resume.docx', f, 'application/vnd.openxmlformats-officedocument.wordprocessingml.document')}
                response = requests.post(f"{BASE_URL}/api/extract-text", files=files)
            
            print(f"Status Code: {response.status_code}")
            print(f"Response: {response.json()}")
            
            # Clean up
            os.remove(test_file_path)
            return response.status_code == 200
        except ImportError:
            print("Warning: python-docx not available, skipping text extraction test")
            return True
    except Exception as e:
        print(f"Error: {e}")
        return False

def test_nlp_processing():
    """Test NLP processing endpoint"""
    print("\n=== Testing NLP Processing ===")
    try:
        nlp_data = {
            "text": "John Doe is a Software Engineer with 5 years of experience in Python development. He has worked with Django, Flask, and machine learning libraries."
        }
        response = requests.post(f"{BASE_URL}/api/nlp-process", json=nlp_data)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        return response.status_code == 200
    except Exception as e:
        print(f"Error: {e}")
        return False

def test_integrated_processing():
    """Test integrated processing endpoint"""
    print("\n=== Testing Integrated Processing ===")
    try:
        # Create a simple test DOCX file using python-docx
        try:
            from docx import Document
            test_file_path = "/tmp/test_resume_integrated.docx"
            doc = Document()
            doc.add_paragraph("Jane Smith")
            doc.add_paragraph("Data Scientist")
            doc.add_paragraph("Skills: Python, Machine Learning, TensorFlow, Pandas")
            doc.add_paragraph("Experience: 3 years in AI/ML")
            doc.save(test_file_path)
            
            with open(test_file_path, 'rb') as f:
                files = {'file': ('test_resume_integrated.docx', f, 'application/vnd.openxmlformats-officedocument.wordprocessingml.document')}
                response = requests.post(f"{BASE_URL}/api/process-resume", files=files)
            
            print(f"Status Code: {response.status_code}")
            print(f"Response: {json.dumps(response.json(), indent=2)}")
            
            # Clean up
            os.remove(test_file_path)
            return response.status_code == 200
        except ImportError:
            print("Warning: python-docx not available, skipping integrated processing test")
            return True
    except Exception as e:
        print(f"Error: {e}")
        return False

def main():
    """Run all tests"""
    print("AI Resume Ranker API Test Suite")
    print("=" * 40)
    
    tests = [
        ("Health Check", test_health_check),
        ("Login", test_login),
        ("Text Extraction", test_text_extraction),
        ("NLP Processing", test_nlp_processing),
        ("Integrated Processing", test_integrated_processing)
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, "PASS" if result else "FAIL"))
        except Exception as e:
            print(f"\nError in {test_name}: {e}")
            results.append((test_name, "ERROR"))
    
    print("\n" + "=" * 40)
    print("TEST RESULTS:")
    for test_name, status in results:
        print(f"{test_name}: {status}")
    
    passed = sum(1 for _, status in results if status == "PASS")
    total = len(results)
    print(f"\nPassed: {passed}/{total}")

if __name__ == "__main__":
    main()