# """
# File Parser Service - Parse PDF, DOCX, TXT, and image files
# """
# import os
# import fitz  # PyMuPDF
# import pytesseract
# from PIL import Image
# from docx import Document as DocxDocument
# from typing import Optional, Tuple
# import aiofiles
# import tempfile
# from ..config import settings


# class FileParserService:
#     """Service for parsing different file types"""

#     SUPPORTED_EXTENSIONS = {'.pdf', '.txt', '.docx', '.doc', '.png', '.jpg', '.jpeg'}

#     @staticmethod
#     def get_file_extension(filename: str) -> str:
#         """Get file extension"""
#         return os.path.splitext(filename)[1].lower()

#     @staticmethod
#     async def parse_file(file_path: str, filename: str) -> Tuple[str, Optional[int]]:
#         """
#         Parse file and extract text content

#         Args:
#             file_path: Path to the file
#             filename: Original filename

#         Returns:
#             Tuple of (extracted_text, page_count)
#         """
#         ext = FileParserService.get_file_extension(filename)

#         if ext == '.pdf':
#             return await FileParserService.parse_pdf(file_path)
#         elif ext == '.txt':
#             return await FileParserService.parse_text(file_path)
#         elif ext in ['.docx', '.doc']:
#             return await FileParserService.parse_docx(file_path)
#         elif ext in ['.png', '.jpg', '.jpeg']:
#             return await FileParserService.parse_image(file_path)
#         else:
#             raise ValueError(f"Unsupported file type: {ext}")

#     @staticmethod
#     async def parse_pdf(file_path: str) -> Tuple[str, int]:
#         """Parse PDF file"""
#         try:
#             doc = fitz.open(file_path)
#             text_content = []
#             page_count = len(doc)

#             for page_num, page in enumerate(doc):
#                 # Extract text
#                 text = page.get_text()

#                 # If no text, try OCR
#                 if not text.strip():
#                     # Get page as image
#                     mat = fitz.Matrix(2.0, 2.0)  # 2x zoom for better OCR
#                     pix = page.get_pixmap(matrix=mat)

#                     # Save to temp file for OCR
#                     with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
#                         pix.save(tmp.name)
#                         text = pytesseract.image_to_string(Image.open(tmp.name), lang='chi_sim+eng')
#                         os.unlink(tmp.name)

#                 text_content.append(f"--- Page {page_num + 1} ---\n{text}")

#             doc.close()
#             return '\n\n'.join(text_content), page_count

#         except Exception as e:
#             raise ValueError(f"Failed to parse PDF: {str(e)}")

#     @staticmethod
#     async def parse_text(file_path: str) -> Tuple[str, None]:
#         """Parse text file"""
#         try:
#             async with aiofiles.open(file_path, 'r', encoding='utf-8') as f:
#                 content = await f.read()
#             return content, None
#         except UnicodeDecodeError:
#             # Try with different encoding
#             async with aiofiles.open(file_path, 'r', encoding='gbk') as f:
#                 content = await f.read()
#             return content, None

#     @staticmethod
#     async def parse_docx(file_path: str) -> Tuple[str, int]:
#         """Parse DOCX file"""
#         try:
#             doc = DocxDocument(file_path)
#             paragraphs = []

#             for para in doc.paragraphs:
#                 if para.text.strip():
#                     paragraphs.append(para.text)

#             # Also extract from tables
#             for table in doc.tables:
#                 for row in table.rows:
#                     row_text = ' | '.join(cell.text for cell in row.cells)
#                     if row_text.strip():
#                         paragraphs.append(row_text)

#             return '\n\n'.join(paragraphs), len(doc.paragraphs)

#         except Exception as e:
#             raise ValueError(f"Failed to parse DOCX: {str(e)}")

#     @staticmethod
#     async def parse_image(file_path: str) -> Tuple[str, int]:
#         """Parse image file using OCR"""
#         try:
#             image = Image.open(file_path)

#             # Use Tesseract for OCR (supports Chinese + English)
#             text = pytesseract.image_to_string(image, lang='chi_sim+eng')

#             return text, 1

#         except Exception as e:
#             raise ValueError(f"Failed to parse image: {str(e)}")

#     @staticmethod
#     def chunk_text(text: str, chunk_size: int = None, chunk_overlap: int = None) -> list:
#         """
#         Split text into chunks for vector storage

#         Args:
#             text: Text to chunk
#             chunk_size: Size of each chunk
#             chunk_overlap: Overlap between chunks

#         Returns:
#             List of text chunks
#         """
#         chunk_size = chunk_size or settings.CHUNK_SIZE
#         chunk_overlap = chunk_overlap or settings.CHUNK_OVERLAP

#         if len(text) <= chunk_size:
#             return [text]

#         chunks = []
#         start = 0

#         while start < len(text):
#             end = start + chunk_size

#             # Try to break at sentence boundary
#             if end < len(text):
#                 # Look for sentence endings
#                 for sep in ['。', '.', '！', '!', '？', '?', '\n\n', '\n']:
#                     last_sep = text[start:end].rfind(sep)
#                     if last_sep > chunk_size // 2:
#                         end = start + last_sep + 1
#                         break

#             chunk = text[start:end].strip()
#             if chunk:
#                 chunks.append(chunk)

#             start = end - chunk_overlap

#         return chunks
"""
File parsing service
"""
import os
import tempfile
from typing import Tuple, List
import fitz  # PyMuPDF
from PIL import Image
import pytesseract
from docx import Document as DocxDocument


class FileParserService:
    """Service for parsing different file types"""

    @staticmethod
    async def parse_file(file_path: str, filename: str) -> Tuple[str, int]:
        """Parse file based on extension"""
        ext = os.path.splitext(filename)[1].lower()
        
        print(f"[Parser] Parsing file: {filename}, extension: {ext}")
        
        if ext == '.pdf':
            return await FileParserService.parse_pdf(file_path)
        elif ext == '.txt':
            return await FileParserService.parse_text(file_path)
        elif ext in ['.docx', '.doc']:
            return await FileParserService.parse_docx(file_path)
        elif ext in ['.png', '.jpg', '.jpeg']:
            return await FileParserService.parse_image(file_path)
        else:
            # Default to text parsing
            return await FileParserService.parse_text(file_path)

    @staticmethod
    async def parse_pdf(file_path: str) -> Tuple[str, int]:
        """Parse PDF file"""
        try:
            doc = fitz.open(file_path)
            text_content = []
            page_count = len(doc)

            print(f"[Parser] PDF has {page_count} pages")

            for page_num, page in enumerate(doc):
                # Extract text
                text = page.get_text()

                # If no text, try OCR
                if not text.strip():
                    print(f"[Parser] Page {page_num + 1} has no text, trying OCR")
                    try:
                        mat = fitz.Matrix(2.0, 2.0)
                        pix = page.get_pixmap(matrix=mat)

                        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
                            pix.save(tmp.name)
                            text = pytesseract.image_to_string(Image.open(tmp.name), lang='chi_sim+eng')
                            os.unlink(tmp.name)
                    except Exception as e:
                        print(f"[Parser] OCR failed for page {page_num + 1}: {e}")
                        text = ""

                if text.strip():
                    text_content.append(f"--- Page {page_num + 1} ---\n{text}")

            doc.close()
            
            full_content = "\n\n".join(text_content)
            print(f"[Parser] PDF parsed, total content length: {len(full_content)}")
            
            return full_content, page_count

        except Exception as e:
            print(f"[Parser] PDF parsing error: {e}")
            raise ValueError(f"Failed to parse PDF: {str(e)}")

    @staticmethod
    async def parse_text(file_path: str) -> Tuple[str, int]:
        """Parse text file"""
        try:
            # Try different encodings
            encodings = ['utf-8', 'gbk', 'gb2312', 'latin-1']
            content = None
            
            for encoding in encodings:
                try:
                    with open(file_path, 'r', encoding=encoding) as f:
                        content = f.read()
                    print(f"[Parser] Text file read with encoding: {encoding}")
                    break
                except UnicodeDecodeError:
                    continue
            
            if content is None:
                # Fallback: read as binary and decode with errors ignored
                with open(file_path, 'rb') as f:
                    content = f.read().decode('utf-8', errors='ignore')
                print(f"[Parser] Text file read with fallback binary mode")

            # Estimate page count (roughly 3000 chars per page)
            page_count = max(1, len(content) // 3000)
            
            print(f"[Parser] Text parsed, content length: {len(content)}")
            return content, page_count

        except Exception as e:
            print(f"[Parser] Text parsing error: {e}")
            raise ValueError(f"Failed to parse text file: {str(e)}")

    @staticmethod
    async def parse_docx(file_path: str) -> Tuple[str, int]:
        """Parse DOCX file"""
        try:
            doc = DocxDocument(file_path)
            paragraphs = []

            for para in doc.paragraphs:
                if para.text.strip():
                    paragraphs.append(para.text)

            # Also extract text from tables
            for table in doc.tables:
                for row in table.rows:
                    row_text = []
                    for cell in row.cells:
                        if cell.text.strip():
                            row_text.append(cell.text.strip())
                    if row_text:
                        paragraphs.append(" | ".join(row_text))

            content = "\n\n".join(paragraphs)
            page_count = max(1, len(content) // 3000)
            
            print(f"[Parser] DOCX parsed, content length: {len(content)}")
            return content, page_count

        except Exception as e:
            print(f"[Parser] DOCX parsing error: {e}")
            raise ValueError(f"Failed to parse DOCX: {str(e)}")

    @staticmethod
    async def parse_image(file_path: str) -> Tuple[str, int]:
        """Parse image file using OCR"""
        try:
            image = Image.open(file_path)
            text = pytesseract.image_to_string(image, lang='chi_sim+eng')
            
            print(f"[Parser] Image OCR completed, content length: {len(text)}")
            return text, 1

        except Exception as e:
            print(f"[Parser] Image parsing error: {e}")
            raise ValueError(f"Failed to parse image: {str(e)}")

    @staticmethod
    def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 200) -> List[str]:
        """Split text into overlapping chunks"""
        if not text or not text.strip():
            return []

        chunks = []
        start = 0
        text_length = len(text)

        while start < text_length:
            end = start + chunk_size

            # Try to find a good break point
            if end < text_length:
                # Look for paragraph break
                break_point = text.rfind('\n\n', start, end)
                if break_point == -1 or break_point <= start:
                    # Look for sentence break
                    for sep in ['。', '！', '？', '.', '!', '?', '\n']:
                        break_point = text.rfind(sep, start, end)
                        if break_point > start:
                            end = break_point + 1
                            break
                else:
                    end = break_point + 2

            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)

            start = end - overlap
            if start < 0:
                start = 0

        print(f"[Parser] Created {len(chunks)} chunks from text")
        return chunks