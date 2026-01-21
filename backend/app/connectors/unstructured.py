"""
Connector for unstructured data (PDFs, documents, audio, video, images)
"""

import logging
import os
import hashlib
from pathlib import Path
from typing import Dict, List, Any, Optional, Iterator
from dataclasses import dataclass
from enum import Enum

from .base import BaseConnector
from ..models.schemas import (
    DataSource,
    TableSchema,
    ColumnSchema,
    Relationship,
    DataType,
    FileType,
    DocumentAnalysis
)

logger = logging.getLogger(__name__)


class ContentType(str, Enum):
    TEXT = "text"
    IMAGE = "image"
    AUDIO = "audio"
    VIDEO = "video"
    MIXED = "mixed"


@dataclass
class ExtractedContent:
    """Content extracted from unstructured file"""
    file_path: str
    file_type: FileType
    content_hash: str
    text: str = ""
    metadata: Dict[str, Any] = None
    entities: Dict[str, List[str]] = None
    language: str = "en"
    page_count: int = 1
    word_count: int = 0

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
        if self.entities is None:
            self.entities = {}


class UnstructuredConnector(BaseConnector):
    """
    Connector for processing unstructured documents.
    Supports: PDF, DOCX, DOC, PPTX, PPT, images, audio, video
    """

    SUPPORTED_EXTENSIONS = {
        '.pdf': FileType.PDF,
        '.docx': FileType.DOCX,
        '.doc': FileType.DOC,
        '.pptx': FileType.PPTX,
        '.ppt': FileType.PPT,
        '.txt': FileType.CSV,  # Plain text
        '.md': FileType.CSV,   # Markdown
        '.png': FileType.IMAGE,
        '.jpg': FileType.IMAGE,
        '.jpeg': FileType.IMAGE,
        '.gif': FileType.IMAGE,
        '.bmp': FileType.IMAGE,
        '.mp3': FileType.AUDIO,
        '.wav': FileType.AUDIO,
        '.m4a': FileType.AUDIO,
        '.flac': FileType.AUDIO,
        '.mp4': FileType.VIDEO,
        '.avi': FileType.VIDEO,
        '.mov': FileType.VIDEO,
        '.mkv': FileType.VIDEO,
    }

    def __init__(self, source: DataSource):
        super().__init__(source)
        self._file_path = source.file_path or ""
        self._files: List[Path] = []
        self._extracted_content: Dict[str, ExtractedContent] = {}

    def connect(self) -> bool:
        """Scan directory or verify file exists"""
        path = Path(self._file_path)

        if path.is_file():
            if self._is_supported(path):
                self._files = [path]
            else:
                raise ValueError(f"Unsupported file type: {path.suffix}")
        elif path.is_dir():
            self._files = [
                f for f in path.rglob("*")
                if f.is_file() and self._is_supported(f)
            ]
        else:
            raise FileNotFoundError(f"Path not found: {self._file_path}")

        self._is_connected = True
        logger.info(f"Connected to unstructured source: {len(self._files)} files found")
        return True

    def disconnect(self) -> bool:
        """Clear extracted content"""
        self._extracted_content.clear()
        self._is_connected = False
        return True

    def test_connection(self) -> bool:
        """Test if path is accessible"""
        return os.path.exists(self._file_path)

    def _is_supported(self, path: Path) -> bool:
        """Check if file type is supported"""
        return path.suffix.lower() in self.SUPPORTED_EXTENSIONS

    def _get_file_type(self, path: Path) -> FileType:
        """Get FileType for a path"""
        return self.SUPPORTED_EXTENSIONS.get(path.suffix.lower(), FileType.CSV)

    def _compute_hash(self, file_path: Path) -> str:
        """Compute file hash"""
        hasher = hashlib.sha256()
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(8192), b''):
                hasher.update(chunk)
        return hasher.hexdigest()[:16]

    def get_tables(self) -> List[str]:
        """Return list of files as 'tables'"""
        return [str(f.name) for f in self._files]

    def get_table_schema(self, table_name: str) -> TableSchema:
        """Get schema for a document (metadata structure)"""
        # For unstructured data, schema represents extracted content structure
        columns = [
            ColumnSchema(name="file_path", data_type=DataType.STRING),
            ColumnSchema(name="file_type", data_type=DataType.STRING),
            ColumnSchema(name="content_hash", data_type=DataType.STRING),
            ColumnSchema(name="text_content", data_type=DataType.TEXT),
            ColumnSchema(name="language", data_type=DataType.STRING),
            ColumnSchema(name="page_count", data_type=DataType.INTEGER),
            ColumnSchema(name="word_count", data_type=DataType.INTEGER),
            ColumnSchema(name="entities_json", data_type=DataType.JSON),
            ColumnSchema(name="metadata_json", data_type=DataType.JSON),
        ]

        return TableSchema(
            name=table_name,
            columns=columns,
            row_count=1  # Each file is one "row"
        )

    def get_relationships(self) -> List[Relationship]:
        """Unstructured files don't have explicit relationships"""
        return []

    def get_row_count(self, table_name: str) -> int:
        """Each file is one row"""
        return 1

    def extract_content(self, file_path: Path) -> ExtractedContent:
        """Extract content from a file"""
        file_type = self._get_file_type(file_path)
        content_hash = self._compute_hash(file_path)

        # Check cache
        if content_hash in self._extracted_content:
            return self._extracted_content[content_hash]

        # Extract based on file type
        if file_type == FileType.PDF:
            content = self._extract_pdf(file_path)
        elif file_type in [FileType.DOCX, FileType.DOC]:
            content = self._extract_word(file_path)
        elif file_type in [FileType.PPTX, FileType.PPT]:
            content = self._extract_powerpoint(file_path)
        elif file_type == FileType.IMAGE:
            content = self._extract_image(file_path)
        elif file_type == FileType.AUDIO:
            content = self._extract_audio(file_path)
        elif file_type == FileType.VIDEO:
            content = self._extract_video(file_path)
        else:
            content = self._extract_text(file_path)

        content.file_path = str(file_path)
        content.file_type = file_type
        content.content_hash = content_hash
        content.word_count = len(content.text.split()) if content.text else 0

        # Cache result
        self._extracted_content[content_hash] = content
        return content

    def _extract_pdf(self, file_path: Path) -> ExtractedContent:
        """Extract text from PDF"""
        try:
            import PyPDF2

            text_parts = []
            page_count = 0

            with open(file_path, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                page_count = len(reader.pages)

                for page in reader.pages:
                    text = page.extract_text()
                    if text:
                        text_parts.append(text)

            return ExtractedContent(
                file_path=str(file_path),
                file_type=FileType.PDF,
                content_hash="",
                text="\n\n".join(text_parts),
                page_count=page_count,
                metadata={"pdf_version": str(reader.metadata) if reader.metadata else ""}
            )
        except ImportError:
            logger.warning("PyPDF2 not installed, PDF extraction limited")
            return ExtractedContent(
                file_path=str(file_path),
                file_type=FileType.PDF,
                content_hash="",
                text="[PDF extraction requires PyPDF2]"
            )

    def _extract_word(self, file_path: Path) -> ExtractedContent:
        """Extract text from Word documents"""
        try:
            from docx import Document

            doc = Document(file_path)
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]

            return ExtractedContent(
                file_path=str(file_path),
                file_type=FileType.DOCX,
                content_hash="",
                text="\n\n".join(paragraphs),
                page_count=1,
                metadata={"paragraph_count": len(paragraphs)}
            )
        except ImportError:
            logger.warning("python-docx not installed, Word extraction limited")
            return ExtractedContent(
                file_path=str(file_path),
                file_type=FileType.DOCX,
                content_hash="",
                text="[Word extraction requires python-docx]"
            )

    def _extract_powerpoint(self, file_path: Path) -> ExtractedContent:
        """Extract text from PowerPoint"""
        try:
            from pptx import Presentation

            prs = Presentation(file_path)
            text_parts = []

            for slide in prs.slides:
                slide_text = []
                for shape in slide.shapes:
                    if hasattr(shape, "text") and shape.text:
                        slide_text.append(shape.text)
                if slide_text:
                    text_parts.append("\n".join(slide_text))

            return ExtractedContent(
                file_path=str(file_path),
                file_type=FileType.PPTX,
                content_hash="",
                text="\n\n---\n\n".join(text_parts),
                page_count=len(prs.slides),
                metadata={"slide_count": len(prs.slides)}
            )
        except ImportError:
            logger.warning("python-pptx not installed, PowerPoint extraction limited")
            return ExtractedContent(
                file_path=str(file_path),
                file_type=FileType.PPTX,
                content_hash="",
                text="[PowerPoint extraction requires python-pptx]"
            )

    def _extract_image(self, file_path: Path) -> ExtractedContent:
        """Extract metadata and optionally OCR from images"""
        try:
            from PIL import Image

            with Image.open(file_path) as img:
                metadata = {
                    "format": img.format,
                    "mode": img.mode,
                    "size": img.size,
                    "info": {k: str(v) for k, v in img.info.items() if isinstance(v, (str, int, float))}
                }

            # OCR would go here if pytesseract is available
            text = f"[Image: {file_path.name}, {metadata['size'][0]}x{metadata['size'][1]}]"

            return ExtractedContent(
                file_path=str(file_path),
                file_type=FileType.IMAGE,
                content_hash="",
                text=text,
                metadata=metadata
            )
        except ImportError:
            return ExtractedContent(
                file_path=str(file_path),
                file_type=FileType.IMAGE,
                content_hash="",
                text=f"[Image: {file_path.name}]"
            )

    def _extract_audio(self, file_path: Path) -> ExtractedContent:
        """Extract metadata from audio files"""
        try:
            import mutagen

            audio = mutagen.File(file_path)
            metadata = {}

            if audio:
                metadata = {
                    "length": audio.info.length if hasattr(audio.info, 'length') else 0,
                    "bitrate": audio.info.bitrate if hasattr(audio.info, 'bitrate') else 0,
                    "sample_rate": audio.info.sample_rate if hasattr(audio.info, 'sample_rate') else 0,
                }
                # Get tags
                if audio.tags:
                    metadata["tags"] = {str(k): str(v) for k, v in audio.tags.items()}

            return ExtractedContent(
                file_path=str(file_path),
                file_type=FileType.AUDIO,
                content_hash="",
                text=f"[Audio: {file_path.name}, {metadata.get('length', 0):.1f}s]",
                metadata=metadata
            )
        except ImportError:
            return ExtractedContent(
                file_path=str(file_path),
                file_type=FileType.AUDIO,
                content_hash="",
                text=f"[Audio: {file_path.name}]"
            )

    def _extract_video(self, file_path: Path) -> ExtractedContent:
        """Extract metadata from video files"""
        try:
            import cv2

            cap = cv2.VideoCapture(str(file_path))

            metadata = {
                "frame_count": int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
                "fps": cap.get(cv2.CAP_PROP_FPS),
                "width": int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
                "height": int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
            }

            if metadata["fps"] > 0:
                metadata["duration"] = metadata["frame_count"] / metadata["fps"]

            cap.release()

            return ExtractedContent(
                file_path=str(file_path),
                file_type=FileType.VIDEO,
                content_hash="",
                text=f"[Video: {file_path.name}, {metadata.get('duration', 0):.1f}s]",
                metadata=metadata
            )
        except ImportError:
            return ExtractedContent(
                file_path=str(file_path),
                file_type=FileType.VIDEO,
                content_hash="",
                text=f"[Video: {file_path.name}]"
            )

    def _extract_text(self, file_path: Path) -> ExtractedContent:
        """Extract from plain text files"""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
                text = f.read()

            return ExtractedContent(
                file_path=str(file_path),
                file_type=FileType.CSV,
                content_hash="",
                text=text
            )
        except Exception as e:
            return ExtractedContent(
                file_path=str(file_path),
                file_type=FileType.CSV,
                content_hash="",
                text=f"[Error reading file: {str(e)}]"
            )

    def read_data(
        self,
        table_name: str,
        columns: Optional[List[str]] = None,
        limit: Optional[int] = None,
        offset: int = 0
    ) -> Iterator[Dict[str, Any]]:
        """Read extracted content as data"""
        for file_path in self._files[offset:offset + limit if limit else None]:
            if table_name and file_path.name != table_name:
                continue

            content = self.extract_content(file_path)

            row = {
                "file_path": content.file_path,
                "file_type": content.file_type.value,
                "content_hash": content.content_hash,
                "text_content": content.text,
                "language": content.language,
                "page_count": content.page_count,
                "word_count": content.word_count,
                "entities_json": content.entities,
                "metadata_json": content.metadata,
            }

            if columns:
                row = {k: v for k, v in row.items() if k in columns}

            yield row

    def sample_data(self, table_name: str, sample_size: int = 1000) -> List[Dict[str, Any]]:
        """Get sample data"""
        return list(self.read_data(table_name, limit=sample_size))

    def analyze_documents(self) -> List[DocumentAnalysis]:
        """Analyze all documents and return analysis results"""
        analyses = []

        for file_path in self._files:
            content = self.extract_content(file_path)

            analysis = DocumentAnalysis(
                file_path=str(file_path),
                file_type=content.file_type,
                content_hash=content.content_hash,
                text_extracted=len(content.text) > 0,
                text_length=len(content.text),
                language=content.language,
                entities_detected=content.entities,
                pii_detected=[],  # Will be populated by PII detector
                metadata=content.metadata
            )
            analyses.append(analysis)

        return analyses
