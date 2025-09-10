#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI Resume Ranker - Text Extraction Module

Module này cung cấp chức năng trích xuất văn bản từ các file CV
ở định dạng .docx và .pdf một cách an toàn và đáng tin cậy.

Author: AI Resume Ranker Team
Version: 1.0
"""

import os
from pathlib import Path

# Import thư viện xử lý file
try:
    from docx import Document
except ImportError:
    Document = None

try:
    import PyPDF2
except ImportError:
    PyPDF2 = None


def extract_text_from_file(file_path):
    """
    Trích xuất văn bản từ file CV (.docx hoặc .pdf)
    
    Args:
        file_path (str): Đường dẫn đến file cần trích xuất
        
    Returns:
        str: Nội dung văn bản đã trích xuất nếu thành công
        None: Nếu có lỗi xảy ra trong quá trình xử lý
    """
    
    # Kiểm tra file có tồn tại không
    if not os.path.exists(file_path):
        print(f"Lỗi: File không tồn tại tại đường dẫn '{file_path}'")
        return None
    
    # Lấy phần mở rộng của file
    file_extension = Path(file_path).suffix.lower()
    
    # Kiểm tra định dạng file được hỗ trợ
    if file_extension not in ['.docx', '.pdf']:
        print(f"Lỗi: Định dạng file '{file_extension}' không được hỗ trợ. Chỉ hỗ trợ .docx và .pdf.")
        return None
    
    try:
        # Xử lý file .docx
        if file_extension == '.docx':
            if Document is None:
                print("Lỗi: Thư viện python-docx không khả dụng")
                return None
                
            # Đọc nội dung từ file .docx
            doc = Document(file_path)
            text_content = []
            
            # Trích xuất văn bản từ các đoạn văn
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():  # Bỏ qua các đoạn trống
                    text_content.append(paragraph.text.strip())
            
            # Trích xuất văn bản từ các bảng (nếu có)
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        if cell.text.strip():
                            text_content.append(cell.text.strip())
            
            return '\n'.join(text_content)
        
        # Xử lý file .pdf
        elif file_extension == '.pdf':
            if PyPDF2 is None:
                print("Lỗi: Thư viện PyPDF2 không khả dụng")
                return None
                
            # Đọc nội dung từ file .pdf
            with open(file_path, 'rb') as pdf_file:
                pdf_reader = PyPDF2.PdfReader(pdf_file)
                text_content = []
                
                # Trích xuất văn bản từ tất cả các trang
                for page_num in range(len(pdf_reader.pages)):
                    page = pdf_reader.pages[page_num]
                    page_text = page.extract_text()
                    
                    if page_text.strip():  # Bỏ qua các trang trống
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
    """
    Kiểm tra và làm sạch văn bản đã trích xuất
    
    Args:
        text (str): Văn bản cần kiểm tra
        
    Returns:
        str: Văn bản đã được làm sạch
        None: Nếu văn bản trống hoặc không hợp lệ
    """
    if not text or not text.strip():
        return None
    
    # Loại bỏ các ký tự không cần thiết và chuẩn hóa khoảng trắng
    cleaned_text = ' '.join(text.split())
    
    # Kiểm tra độ dài tối thiểu (CV thường có ít nhất 100 ký tự)
    if len(cleaned_text) < 50:
        print("Cảnh báo: Nội dung trích xuất có vẻ quá ngắn, có thể không phải là CV hợp lệ")
    
    return cleaned_text


if __name__ == '__main__':
    """
    Khối demo và test chức năng trích xuất văn bản
    """
    print("=== DEMO CHỨC NĂNG TRÍCH XUẤT VĂN BẢN ===\n")
    
    # Danh sách các file test (đường dẫn giả định)
    test_files = [
        "sample_resume.docx",      # File .docx giả định
        "sample_report.pdf",       # File .pdf giả định
        "non_existent_file.pdf",   # File không tồn tại
        "unsupported_file.txt",    # File định dạng không hỗ trợ
        "corrupted_file.pdf"       # File bị hỏng giả định
    ]
    
    # Test từng file
    for file_path in test_files:
        print(f"--- Đang xử lý file {file_path} ---")
        
        # Gọi hàm trích xuất
        extracted_text = extract_text_from_file(file_path)
        
        if extracted_text:
            # Kiểm tra và làm sạch văn bản
            cleaned_text = validate_extracted_text(extracted_text)
            
            if cleaned_text:
                # Hiển thị một phần nội dung (tối đa 200 ký tự)
                preview = cleaned_text[:200] + "..." if len(cleaned_text) > 200 else cleaned_text
                print(f"✓ Trích xuất thành công ({len(cleaned_text)} ký tự):")
                print(f"  {preview}")
            else:
                print("⚠ Nội dung trích xuất trống hoặc không hợp lệ")
        else:
            print("✗ Trích xuất thất bại")
        
        print()  # Dòng trống để phân cách
    
    print("=== KẾT THÚC DEMO ===\n")
    
    # Hướng dẫn sử dụng
    print("HƯỚNG DẪN SỬ DỤNG:")
    print("1. Đảm bảo đã cài đặt các thư viện cần thiết:")
    print("   pip install python-docx PyPDF2")
    print("2. Gọi hàm extract_text_from_file(file_path) với đường dẫn file thực tế")
    print("3. Kiểm tra kết quả trả về (None nếu có lỗi, string nếu thành công)")
    print("4. Sử dụng validate_extracted_text() để làm sạch và kiểm tra văn bản")