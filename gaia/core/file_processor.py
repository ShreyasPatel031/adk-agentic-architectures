"""
File processing utilities for GAIA dataset.
Handles various file types: PDF, MP3, PNG, JSON, MOV, TXT, XML, XLSX, CSV, DOCX, PPTX, JPG, M4A
"""

import os
import json
import logging
from typing import Dict, Any, Optional, List
from pathlib import Path

logger = logging.getLogger(__name__)

class GAIAFileProcessor:
    """Processes GAIA dataset files and provides content to agents."""
    
    def __init__(self, gaia_dir: str):
        self.gaia_dir = Path(gaia_dir)
        self.file_cache = {}
        
    def get_file_path(self, filename: str) -> Optional[Path]:
        """Get the full path to a file in the GAIA dataset."""
        file_path = self.gaia_dir / filename
        if file_path.exists():
            return file_path
        return None
    
    def get_file_content(self, filename: str) -> Dict[str, Any]:
        """
        Get file content in a format suitable for agent processing.
        Returns metadata about the file and its content.
        """
        file_path = self.get_file_path(filename)
        if not file_path:
            return {
                "status": "error",
                "message": f"File not found: {filename}",
                "filename": filename
            }
        
        # Check cache first
        if filename in self.file_cache:
            return self.file_cache[filename]
        
        try:
            file_info = {
                "status": "success",
                "filename": filename,
                "file_path": str(file_path),
                "file_size": file_path.stat().st_size,
                "file_extension": file_path.suffix.lower()
            }
            
            # Process based on file type
            if file_path.suffix.lower() == '.txt':
                file_info.update(self._process_text_file(file_path))
            elif file_path.suffix.lower() == '.json':
                file_info.update(self._process_json_file(file_path))
            elif file_path.suffix.lower() == '.csv':
                file_info.update(self._process_csv_file(file_path))
            elif file_path.suffix.lower() == '.xml':
                file_info.update(self._process_xml_file(file_path))
            elif file_path.suffix.lower() in ['.pdf']:
                file_info.update(self._process_pdf_file(file_path))
            elif file_path.suffix.lower() in ['.xlsx', '.xls']:
                file_info.update(self._process_excel_file(file_path))
            elif file_path.suffix.lower() in ['.docx', '.doc']:
                file_info.update(self._process_docx_file(file_path))
            elif file_path.suffix.lower() in ['.pptx', '.ppt']:
                file_info.update(self._process_pptx_file(file_path))
            elif file_path.suffix.lower() in ['.png', '.jpg', '.jpeg']:
                file_info.update(self._process_image_file(file_path))
            elif file_path.suffix.lower() in ['.mp3', '.m4a', '.wav']:
                file_info.update(self._process_audio_file(file_path))
            elif file_path.suffix.lower() in ['.mov', '.mp4', '.avi']:
                file_info.update(self._process_video_file(file_path))
            else:
                file_info.update({
                    "content_type": "binary",
                    "message": f"Binary file type {file_path.suffix} - content not extractable",
                    "file_size_mb": round(file_info["file_size"] / (1024 * 1024), 2)
                })
            
            # Cache the result
            self.file_cache[filename] = file_info
            return file_info
            
        except Exception as e:
            logger.exception(f"Error processing file {filename}: {e}")
            return {
                "status": "error",
                "message": f"Error processing file: {str(e)}",
                "filename": filename
            }
    
    def _process_text_file(self, file_path: Path) -> Dict[str, Any]:
        """Process text files."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            return {
                "content_type": "text",
                "content": content,
                "line_count": len(content.splitlines()),
                "char_count": len(content)
            }
        except UnicodeDecodeError:
            # Try with different encoding
            with open(file_path, 'r', encoding='latin-1') as f:
                content = f.read()
            return {
                "content_type": "text",
                "content": content,
                "line_count": len(content.splitlines()),
                "char_count": len(content),
                "encoding": "latin-1"
            }
    
    def _process_json_file(self, file_path: Path) -> Dict[str, Any]:
        """Process JSON files."""
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return {
            "content_type": "json",
            "content": json.dumps(data, indent=2),
            "json_keys": list(data.keys()) if isinstance(data, dict) else None,
            "json_type": type(data).__name__
        }
    
    def _process_csv_file(self, file_path: Path) -> Dict[str, Any]:
        """Process CSV files."""
        try:
            import pandas as pd
            df = pd.read_csv(file_path)
            return {
                "content_type": "csv",
                "content": df.to_string(),
                "shape": df.shape,
                "columns": list(df.columns),
                "dtypes": df.dtypes.to_dict()
            }
        except ImportError:
            # Fallback to basic CSV reading
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            lines = content.splitlines()
            return {
                "content_type": "csv",
                "content": content,
                "line_count": len(lines),
                "header": lines[0] if lines else None
            }
    
    def _process_xml_file(self, file_path: Path) -> Dict[str, Any]:
        """Process XML files."""
        try:
            import xml.etree.ElementTree as ET
            tree = ET.parse(file_path)
            root = tree.getroot()
            return {
                "content_type": "xml",
                "content": ET.tostring(root, encoding='unicode'),
                "root_tag": root.tag,
                "root_attributes": root.attrib
            }
        except Exception as e:
            # Fallback to text processing
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            return {
                "content_type": "xml_text",
                "content": content,
                "error": f"XML parsing failed: {e}"
            }
    
    def _process_pdf_file(self, file_path: Path) -> Dict[str, Any]:
        """Process PDF files."""
        try:
            import PyPDF2
            with open(file_path, 'rb') as f:
                pdf_reader = PyPDF2.PdfReader(f)
                content = ""
                page_count = len(pdf_reader.pages)
                for page_num in range(min(page_count, 10)):  # Limit to first 10 pages
                    page = pdf_reader.pages[page_num]
                    content += page.extract_text() + "\n"
                return {
                    "content_type": "pdf",
                    "content": content.strip(),
                    "page_count": page_count,
                    "extracted_pages": min(page_count, 10)
                }
        except ImportError:
            return {
                "content_type": "pdf",
                "message": "PDF processing requires PyPDF2. Install with: pip install PyPDF2",
                "file_size_mb": round(file_path.stat().st_size / (1024 * 1024), 2)
            }
        except Exception as e:
            return {
                "content_type": "pdf",
                "message": f"PDF processing failed: {e}",
                "file_size_mb": round(file_path.stat().st_size / (1024 * 1024), 2)
            }
    
    def _process_excel_file(self, file_path: Path) -> Dict[str, Any]:
        """Process Excel files GENERICALLY - no hardcoded analysis."""
        try:
            import pandas as pd
            
            # Basic data extraction with pandas
            excel_file = pd.ExcelFile(file_path)
            content = ""
            sheet_info = {}
            
            for sheet_name in excel_file.sheet_names[:3]:  # Limit to first 3 sheets
                df = pd.read_excel(file_path, sheet_name=sheet_name)
                content += f"\n--- Sheet: {sheet_name} ---\n"
                content += df.to_string()
                sheet_info[sheet_name] = {
                    "shape": df.shape,
                    "columns": list(df.columns)
                }
            
            # Check if file appears to have only formatting (no data)
            has_data = any(sheet_info[sheet]['shape'][0] > 0 for sheet in sheet_info)
            file_size = file_path.stat().st_size
            
            # Generic analysis note - no hardcoded color extraction
            analysis_note = ""
            if not has_data and file_size > 1000:
                analysis_note = "\nNOTE: This Excel file appears to contain formatting/colors but no text data. Use CodeAgent for detailed analysis."
            
            return {
                "content_type": "excel",
                "content": (content + analysis_note).strip(),
                "sheets": list(excel_file.sheet_names),
                "sheet_info": sheet_info,
                "file_path": str(file_path),
                "requires_advanced_analysis": not has_data and file_size > 1000,
                "has_formatting": not has_data and file_size > 1000
            }
        except ImportError:
            return {
                "content_type": "excel",
                "message": "Excel processing requires pandas and openpyxl. Install with: pip install pandas openpyxl",
                "file_size_mb": round(file_path.stat().st_size / (1024 * 1024), 2)
            }
        except Exception as e:
            return {
                "content_type": "excel",
                "message": f"Excel processing failed: {e}",
                "file_size_mb": round(file_path.stat().st_size / (1024 * 1024), 2)
            }
    
    def _process_docx_file(self, file_path: Path) -> Dict[str, Any]:
        """Process DOCX files."""
        try:
            from docx import Document
            doc = Document(file_path)
            content = ""
            for paragraph in doc.paragraphs:
                content += paragraph.text + "\n"
            return {
                "content_type": "docx",
                "content": content.strip(),
                "paragraph_count": len(doc.paragraphs)
            }
        except ImportError:
            return {
                "content_type": "docx",
                "message": "DOCX processing requires python-docx. Install with: pip install python-docx",
                "file_size_mb": round(file_path.stat().st_size / (1024 * 1024), 2)
            }
        except Exception as e:
            return {
                "content_type": "docx",
                "message": f"DOCX processing failed: {e}",
                "file_size_mb": round(file_path.stat().st_size / (1024 * 1024), 2)
            }
    
    def _process_pptx_file(self, file_path: Path) -> Dict[str, Any]:
        """Process PPTX files."""
        try:
            from pptx import Presentation
            prs = Presentation(file_path)
            content = ""
            slide_count = 0
            
            for slide in prs.slides[:10]:  # Limit to first 10 slides
                slide_count += 1
                content += f"\n--- Slide {slide_count} ---\n"
                for shape in slide.shapes:
                    if hasattr(shape, "text"):
                        content += shape.text + "\n"
            
            return {
                "content_type": "pptx",
                "content": content.strip(),
                "total_slides": len(prs.slides),
                "extracted_slides": slide_count
            }
        except ImportError:
            return {
                "content_type": "pptx",
                "message": "PPTX processing requires python-pptx. Install with: pip install python-pptx",
                "file_size_mb": round(file_path.stat().st_size / (1024 * 1024), 2)
            }
        except Exception as e:
            return {
                "content_type": "pptx",
                "message": f"PPTX processing failed: {e}",
                "file_size_mb": round(file_path.stat().st_size / (1024 * 1024), 2)
            }
    
    def _process_image_file(self, file_path: Path) -> Dict[str, Any]:
        """Process image files."""
        try:
            from PIL import Image
            with Image.open(file_path) as img:
                return {
                    "content_type": "image",
                    "message": f"Image file: {img.size[0]}x{img.size[1]} pixels, mode: {img.mode}",
                    "width": img.size[0],
                    "height": img.size[1],
                    "mode": img.mode,
                    "format": img.format,
                    "file_size_mb": round(file_path.stat().st_size / (1024 * 1024), 2)
                }
        except ImportError:
            return {
                "content_type": "image",
                "message": "Image processing requires Pillow. Install with: pip install Pillow",
                "file_size_mb": round(file_path.stat().st_size / (1024 * 1024), 2)
            }
        except Exception as e:
            return {
                "content_type": "image",
                "message": f"Image processing failed: {e}",
                "file_size_mb": round(file_path.stat().st_size / (1024 * 1024), 2)
            }
    
    def _process_audio_file(self, file_path: Path) -> Dict[str, Any]:
        """Process audio files."""
        return {
            "content_type": "audio",
            "message": f"Audio file: {file_path.suffix}",
            "file_size_mb": round(file_path.stat().st_size / (1024 * 1024), 2),
            "note": "Audio content cannot be extracted as text. Consider using speech-to-text tools."
        }
    
    def _process_video_file(self, file_path: Path) -> Dict[str, Any]:
        """Process video files."""
        return {
            "content_type": "video",
            "message": f"Video file: {file_path.suffix}",
            "file_size_mb": round(file_path.stat().st_size / (1024 * 1024), 2),
            "note": "Video content cannot be extracted as text. Consider using video analysis tools."
        }
    
    def get_file_list(self) -> List[str]:
        """Get list of all files in the GAIA dataset."""
        files = []
        for file_path in self.gaia_dir.iterdir():
            if file_path.is_file() and file_path.name != "metadata.jsonl" and file_path.name != "answers.jsonl":
                files.append(file_path.name)
        return sorted(files)
    
    def get_files_by_extension(self, extension: str) -> List[str]:
        """Get files filtered by extension."""
        extension = extension.lower()
        if not extension.startswith('.'):
            extension = '.' + extension
        return [f for f in self.get_file_list() if f.lower().endswith(extension)]
