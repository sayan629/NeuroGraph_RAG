import hashlib
import io
import re
import unicodedata
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Protocol
from uuid import NAMESPACE_URL, UUID, uuid5

import regex  # type: ignore[import-untyped]
from pypdf import PdfReader
from pypdf.errors import PyPdfError

MAX_EXTRACTED_CHARACTERS = 2_000_000
NORMALIZATION_VERSION = "lf-nfc-v1"


class InvalidDocument(ValueError):
    pass


def stable_id(*parts: object) -> UUID:
    return uuid5(NAMESPACE_URL, "neurograph:" + repr(tuple(map(str, parts))))


def digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def normalize(text: str) -> str:
    return unicodedata.normalize("NFC", text.replace("\r\n", "\n").replace("\r", "\n"))


@dataclass(frozen=True)
class Section:
    text: str
    page: int | None = None
    heading: str | None = None


@dataclass(frozen=True)
class ExtractedDocument:
    filename: str
    media_type: str
    file_digest: str
    sections: tuple[Section, ...]

    @property
    def original_text(self) -> str:
        return "".join(section.text for section in self.sections)

    @property
    def normalized_text(self) -> str:
        return "".join(normalize(section.text) for section in self.sections)


class DocumentProcessor(Protocol):
    def extract(self, data: bytes) -> tuple[Section, ...]: ...


class TextProcessor:
    def __init__(self, markdown: bool = False) -> None:
        self.markdown = markdown

    def extract(self, data: bytes) -> tuple[Section, ...]:
        text = data.decode("utf-8-sig")
        if not self.markdown:
            return (Section(text),)
        sections: list[Section] = []
        lines: list[str] = []
        heading = None
        fence: tuple[str, int] | None = None
        for line in text.splitlines(keepends=True):
            marker = re.match(r"^ {0,3}([~\x60]{3,})([^\r\n]*)", line)
            if marker and len(set(marker[1])) == 1:
                symbol = marker[1][0]
                if fence is None:
                    fence = (symbol, len(marker[1]))
                elif symbol == fence[0] and len(marker[1]) >= fence[1] and not marker[2].strip():
                    fence = None
            elif fence is None and (match := re.match(r"^ {0,3}#{1,6}[ \t]+(.+)", line)):
                if lines:
                    sections.append(Section("".join(lines), heading=heading))
                lines = []
                heading = match[1].strip()
            lines.append(line)
        if lines:
            sections.append(Section("".join(lines), heading=heading))
        return tuple(sections)


class PdfProcessor:
    def extract(self, data: bytes) -> tuple[Section, ...]:
        if not data.startswith(b"%PDF-"):
            raise InvalidDocument("Missing PDF signature")
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise InvalidDocument("Encrypted PDFs are unsupported")
        if len(reader.pages) > 500:
            raise InvalidDocument("PDF exceeds the page limit")
        sections = []
        count = 0
        for number, page in enumerate(reader.pages, 1):
            text = page.extract_text() or ""
            count += len(text)
            if count > MAX_EXTRACTED_CHARACTERS:
                raise InvalidDocument("Extracted text exceeds the character limit")
            sections.append(Section(text, page=number))
        return tuple(sections)


PROCESSORS: dict[str, tuple[str, DocumentProcessor]] = {
    ".txt": ("text/plain", TextProcessor()),
    ".md": ("text/markdown", TextProcessor(markdown=True)),
    ".markdown": ("text/markdown", TextProcessor(markdown=True)),
    ".pdf": ("application/pdf", PdfProcessor()),
}


def extract_document(filename: str, data: bytes, max_bytes: int) -> ExtractedDocument:
    name = PurePosixPath(filename.replace("\\", "/")).name
    suffix = PurePosixPath(name).suffix.lower()
    if len(data) > max_bytes:
        raise InvalidDocument("File exceeds the upload size limit")
    if not name or len(name) > 255 or any(ord(char) < 32 for char in name):
        raise InvalidDocument("Invalid filename")
    if suffix not in PROCESSORS:
        raise InvalidDocument("Only PDF, TXT and Markdown are supported")
    kind, processor = PROCESSORS[suffix]
    try:
        sections = processor.extract(data)
    except (UnicodeError, PyPdfError, ValueError, RecursionError) as exc:
        raise InvalidDocument("Document text extraction failed") from exc
    result = ExtractedDocument(name, kind, hashlib.sha256(data).hexdigest(), sections)
    original = result.original_text
    if len(original) > MAX_EXTRACTED_CHARACTERS:
        raise InvalidDocument("Extracted text exceeds the character limit")
    if not original.strip() or "\0" in original:
        raise InvalidDocument("Document has no valid extracted text")
    try:
        original.encode("utf-8")
    except UnicodeError as exc:
        raise InvalidDocument("Extracted text is invalid Unicode") from exc
    if result.normalized_text != normalize(original):
        raise InvalidDocument("A source-section boundary splits a normalization sequence")
    return result


def mapped_normalization(text: str) -> tuple[str, list[tuple[int, int]]]:
    parts = []
    offsets = []
    for match in regex.finditer(r"\X", text):
        normalized = normalize(match[0])
        parts.append(normalized)
        offsets.extend([match.span()] * len(normalized))
    joined = "".join(parts)
    if joined != normalize(text):
        raise InvalidDocument("Could not preserve normalization boundaries")
    return joined, offsets
