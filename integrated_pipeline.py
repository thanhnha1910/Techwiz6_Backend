#!/usr/bin/env python3
"""
Integrated Pipeline for AI Resume Ranking System

This module combines text extraction and NLP processing capabilities
to create a complete pipeline from resume files to processed tokens.

Author: AI Assistant
Date: 2024
"""

import os
import logging
from typing import Dict, List, Optional, Tuple, Any
from pathlib import Path

# Import our custom modules
from text_extraction import extract_text_from_file, validate_extracted_text
from nlp_pipeline import process_nlp_with_spacy, validate_nlp_output, get_nlp_stats

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class IntegratedResumeProcessor:
    """
    Integrated processor that handles the complete pipeline from resume files
    to processed NLP tokens and statistics.
    """
    
    def __init__(self):
        """Initialize the integrated processor."""
        self.supported_formats = ['.pdf', '.docx']
        logger.info("Integrated Resume Processor initialized")
    
    def process_resume_file(self, file_path: str) -> Dict[str, Any]:
        """
        Process a resume file through the complete pipeline.
        
        Args:
            file_path (str): Path to the resume file (.pdf or .docx)
            
        Returns:
            Dict[str, Any]: Complete processing results including:
                - success: bool
                - file_info: dict with file metadata
                - extracted_text: str or None
                - nlp_tokens: list or None
                - nlp_stats: dict or None
                - errors: list of any errors encountered
        """
        result = {
            'success': False,
            'file_info': {},
            'extracted_text': None,
            'nlp_tokens': None,
            'nlp_stats': None,
            'errors': []
        }
        
        try:
            # Validate file path
            if not os.path.exists(file_path):
                error_msg = f"File not found: {file_path}"
                result['errors'].append(error_msg)
                logger.error(error_msg)
                return result
            
            # Get file information
            file_path_obj = Path(file_path)
            result['file_info'] = {
                'filename': file_path_obj.name,
                'extension': file_path_obj.suffix.lower(),
                'size_bytes': os.path.getsize(file_path),
                'absolute_path': os.path.abspath(file_path)
            }
            
            # Check if file format is supported
            if result['file_info']['extension'] not in self.supported_formats:
                error_msg = f"Unsupported file format: {result['file_info']['extension']}"
                result['errors'].append(error_msg)
                logger.error(error_msg)
                return result
            
            # Step 1: Extract text from file
            logger.info(f"Extracting text from {file_path}")
            extracted_text = extract_text_from_file(file_path)
            
            if not extracted_text:
                error_msg = "Failed to extract text from file"
                result['errors'].append(error_msg)
                logger.error(error_msg)
                return result
            
            # Validate extracted text
            validated_text = validate_extracted_text(extracted_text)
            if not validated_text:
                error_msg = "Extracted text is empty or invalid"
                result['errors'].append(error_msg)
                logger.warning(error_msg)
                return result
            
            # Check if text is too short (potential warning)
            if len(validated_text) < 50:
                warning_msg = "Extracted text is very short, may not be a valid CV"
                result['errors'].append(warning_msg)
                logger.warning(warning_msg)
            
            result['extracted_text'] = validated_text
            logger.info(f"Successfully extracted {len(validated_text)} characters")
            
            # Step 2: Process text with NLP pipeline
            logger.info("Processing text with NLP pipeline")
            nlp_tokens = process_nlp_with_spacy(validated_text)
            
            if not nlp_tokens:
                error_msg = "Failed to process text with NLP pipeline"
                result['errors'].append(error_msg)
                logger.error(error_msg)
                return result
            
            # Validate NLP output
            validated_tokens = validate_nlp_output(nlp_tokens)
            if not validated_tokens:
                error_msg = "NLP output validation failed"
                result['errors'].append(error_msg)
                logger.warning(error_msg)
                return result
            result['nlp_tokens'] = validated_tokens
            logger.info(f"Successfully processed {len(validated_tokens)} tokens")
            
            # Step 3: Generate NLP statistics
            logger.info("Generating NLP statistics")
            nlp_stats = get_nlp_stats(validated_tokens)
            result['nlp_stats'] = nlp_stats
            
            # Mark as successful if we got this far
            result['success'] = True
            logger.info("Pipeline processing completed successfully")
            
        except Exception as e:
            error_msg = f"Unexpected error in pipeline: {str(e)}"
            result['errors'].append(error_msg)
            logger.error(error_msg, exc_info=True)
        
        return result
    
    def _extract_text(self, file_path: str, file_extension: str) -> Optional[str]:
        """
        Extract text using the unified extract_text_from_file function.
        
        Args:
            file_path (str): Path to the file
            file_extension (str): File extension (.pdf or .docx)
            
        Returns:
            Optional[str]: Extracted text or None if extraction failed
        """
        try:
            return extract_text_from_file(file_path)
        except Exception as e:
            logger.error(f"Error extracting text from {file_path}: {str(e)}")
            return None
    
    def process_multiple_resumes(self, file_paths: List[str]) -> Dict[str, Dict[str, Any]]:
        """
        Process multiple resume files.
        
        Args:
            file_paths (List[str]): List of file paths to process
            
        Returns:
            Dict[str, Dict[str, Any]]: Results for each file, keyed by filename
        """
        results = {}
        
        logger.info(f"Processing {len(file_paths)} resume files")
        
        for file_path in file_paths:
            filename = os.path.basename(file_path)
            logger.info(f"Processing file: {filename}")
            
            result = self.process_resume_file(file_path)
            results[filename] = result
            
            if result['success']:
                logger.info(f"✓ Successfully processed {filename}")
            else:
                logger.error(f"✗ Failed to process {filename}: {result['errors']}")
        
        return results
    
    def get_processing_summary(self, results: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
        """
        Generate a summary of processing results.
        
        Args:
            results (Dict[str, Dict[str, Any]]): Results from process_multiple_resumes
            
        Returns:
            Dict[str, Any]: Summary statistics
        """
        total_files = len(results)
        successful_files = sum(1 for r in results.values() if r['success'])
        failed_files = total_files - successful_files
        
        total_tokens = 0
        total_text_length = 0
        
        for result in results.values():
            if result['success']:
                if result['nlp_stats']:
                    total_tokens += result['nlp_stats'].get('total_tokens', 0)
                if result['extracted_text']:
                    total_text_length += len(result['extracted_text'])
        
        summary = {
            'total_files': total_files,
            'successful_files': successful_files,
            'failed_files': failed_files,
            'success_rate': (successful_files / total_files * 100) if total_files > 0 else 0,
            'total_tokens_processed': total_tokens,
            'total_text_length': total_text_length,
            'average_tokens_per_file': (total_tokens / successful_files) if successful_files > 0 else 0
        }
        
        return summary


def process_single_resume(file_path: str) -> Dict[str, Any]:
    """
    Convenience function to process a single resume file.
    
    Args:
        file_path (str): Path to the resume file
        
    Returns:
        Dict[str, Any]: Processing results
    """
    processor = IntegratedResumeProcessor()
    return processor.process_resume_file(file_path)


def process_resume_directory(directory_path: str, file_extensions: List[str] = None) -> Dict[str, Dict[str, Any]]:
    """
    Process all resume files in a directory.
    
    Args:
        directory_path (str): Path to directory containing resume files
        file_extensions (List[str], optional): File extensions to process. 
                                             Defaults to ['.pdf', '.docx']
        
    Returns:
        Dict[str, Dict[str, Any]]: Results for each file
    """
    if file_extensions is None:
        file_extensions = ['.pdf', '.docx']
    
    if not os.path.exists(directory_path):
        logger.error(f"Directory not found: {directory_path}")
        return {}
    
    # Find all resume files in directory
    file_paths = []
    for filename in os.listdir(directory_path):
        file_path = os.path.join(directory_path, filename)
        if os.path.isfile(file_path):
            file_ext = os.path.splitext(filename)[1].lower()
            if file_ext in file_extensions:
                file_paths.append(file_path)
    
    logger.info(f"Found {len(file_paths)} resume files in {directory_path}")
    
    processor = IntegratedResumeProcessor()
    return processor.process_multiple_resumes(file_paths)


if __name__ == "__main__":
    # Example usage
    import sys
    
    if len(sys.argv) > 1:
        file_path = sys.argv[1]
        print(f"Processing resume: {file_path}")
        
        result = process_single_resume(file_path)
        
        print("\n=== PROCESSING RESULTS ===")
        print(f"Success: {result['success']}")
        
        if result['success']:
            print(f"File: {result['file_info']['filename']}")
            print(f"Text length: {len(result['extracted_text'])} characters")
            print(f"Tokens: {len(result['nlp_tokens'])} tokens")
            print(f"Stats: {result['nlp_stats']}")
            print(f"\nFirst 10 tokens: {result['nlp_tokens'][:10]}")
        else:
            print(f"Errors: {result['errors']}")
    else:
        print("Usage: python integrated_pipeline.py <resume_file_path>")
        print("Example: python integrated_pipeline.py sample_resume.pdf")