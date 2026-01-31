import importlib
import json
import os
from typing import Dict, List, Optional, Set, Tuple

import utils.logs as logs


CODE_EXTENSIONS: Set[str] = {
    ".py",
    ".pyi",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".java",
    ".kt",
    ".kts",
    ".go",
    ".rs",
    ".c",
    ".h",
    ".hpp",
    ".cpp",
    ".cc",
    ".cs",
    ".rb",
    ".php",
    ".swift",
    ".scala",
    ".lua",
    ".sh",
    ".bash",
    ".zsh",
    ".ps1",
    ".sql",
    ".graphql",
    ".gql",
    ".vue",
    ".svelte",
    ".dart",
    ".r",
    ".m",
    ".mm",
    ".pl",
    ".pm",
    ".t",
}

CONFIG_EXTENSIONS: Set[str] = {
    ".json",
    ".jsonl",
    ".yaml",
    ".yml",
    ".toml",
    ".ini",
    ".cfg",
    ".conf",
    ".config",
    ".settings",
    ".env",
}

TEXT_EXTENSIONS: Set[str] = {
    ".txt",
    ".log",
    ".md",
    ".markdown",
    ".mdx",
    ".rst",
}

OFFICE_EXTENSIONS: Set[str] = {
    ".docx",
    ".pptx",
    ".xlsx",
    ".xls",
}

OTHER_EXTENSIONS: Set[str] = {
    ".pdf",
    ".epub",
    ".ipynb",
    ".csv",
    ".tsv",
}

DEFAULT_REQUIRED_EXTENSIONS: Set[str] = (
    CODE_EXTENSIONS
    | CONFIG_EXTENSIONS
    | TEXT_EXTENSIONS
    | OFFICE_EXTENSIONS
    | OTHER_EXTENSIONS
)

CUSTOM_READER_CONFIG_ENV = "LOCAL_RAG_READER_CONFIG"
CUSTOM_READER_CONFIG_DEFAULT = os.path.join("config", "file_readers.json")


class ExcelReader:
    """Basic Excel reader using pandas for .xlsx/.xls."""

    def __init__(self) -> None:
        try:
            import pandas as _  # noqa: F401
        except Exception as exc:
            raise RuntimeError("pandas is required to read Excel files") from exc

    def load_data(self, file, extra_info=None):
        try:
            import pandas as pd
            from llama_index.core import Document
        except Exception as exc:
            raise RuntimeError("pandas is required to read Excel files") from exc

        docs = []
        xl = pd.ExcelFile(file)
        for sheet_name in xl.sheet_names:
            df = xl.parse(sheet_name)
            text = df.to_csv(index=False)
            metadata = dict(extra_info or {})
            metadata["sheet_name"] = sheet_name
            docs.append(Document(text=text, extra_info=metadata))
        return docs


def _normalize_ext(ext: str) -> Optional[str]:
    if not ext:
        return None
    ext = ext.strip()
    if not ext:
        return None
    if not ext.startswith("."):
        ext = f".{ext}"
    return ext.lower()


def _load_reader_class(class_path: str):
    module_path, class_name = class_path.rsplit(".", 1)
    module = importlib.import_module(module_path)
    return getattr(module, class_name)


def _load_custom_readers() -> Tuple[Dict[str, object], Set[str]]:
    file_extractor: Dict[str, object] = {}
    required_exts: Set[str] = set()
    config_path = os.environ.get(CUSTOM_READER_CONFIG_ENV, CUSTOM_READER_CONFIG_DEFAULT)
    if not os.path.exists(config_path):
        return file_extractor, required_exts

    try:
        with open(config_path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except Exception as exc:
        logs.log.warning(f"Failed to load custom reader config {config_path}: {exc}")
        return file_extractor, required_exts

    if not isinstance(data, dict):
        logs.log.warning(
            f"Custom reader config {config_path} must be a JSON object"
        )
        return file_extractor, required_exts

    for ext, spec in data.items():
        normalized = _normalize_ext(ext)
        if not normalized:
            continue

        class_path = None
        kwargs = {}
        if isinstance(spec, str):
            class_path = spec
        elif isinstance(spec, dict):
            class_path = spec.get("class")
            kwargs = spec.get("kwargs", {}) or {}

        if not class_path:
            logs.log.warning(
                f"Custom reader for {normalized} missing class path; skipping"
            )
            continue

        try:
            reader_cls = _load_reader_class(class_path)
            reader = reader_cls(**kwargs)
            file_extractor[normalized] = reader
            required_exts.add(normalized)
        except Exception as exc:
            logs.log.warning(
                f"Failed to load custom reader {class_path} for {normalized}: {exc}"
            )

    return file_extractor, required_exts


def get_reader_config() -> Tuple[Dict[str, object], List[str], List[str]]:
    """
    Returns (file_extractor, required_exts, warnings)
    for SimpleDirectoryReader.
    """
    file_extractor: Dict[str, object] = {}
    required_exts: Set[str] = set()
    warnings: List[str] = []

    flat_reader = None
    markdown_reader = None
    docx_reader = None
    pptx_reader = None
    pdf_reader = None
    epub_reader = None
    ipynb_reader = None
    csv_reader = None

    try:
        from llama_index.readers.file import (
            FlatReader,
            MarkdownReader,
            DocxReader,
            PptxReader,
            PDFReader,
            EpubReader,
            IPYNBReader,
            PandasCSVReader,
        )

        flat_reader = FlatReader()
        markdown_reader = MarkdownReader()
        docx_reader = DocxReader()
        pptx_reader = PptxReader()
        pdf_reader = PDFReader()
        epub_reader = EpubReader()
        ipynb_reader = IPYNBReader()
        csv_reader = PandasCSVReader()
    except Exception as exc:
        warnings.append(f"File readers unavailable: {exc}")

    excel_reader = None
    try:
        excel_reader = ExcelReader()
    except Exception as exc:
        warnings.append(f"Excel reader unavailable: {exc}")

    # Plain text/code/config files
    if flat_reader is not None:
        for ext in CODE_EXTENSIONS | CONFIG_EXTENSIONS | TEXT_EXTENSIONS:
            file_extractor[ext] = flat_reader
            required_exts.add(ext)
    else:
        warnings.append("FlatReader missing; text/code/config files may be skipped")

    # Markdown
    if markdown_reader is not None:
        for ext in {".md", ".markdown", ".mdx"}:
            file_extractor[ext] = markdown_reader
            required_exts.add(ext)

    # Office formats
    if docx_reader is not None:
        file_extractor[".docx"] = docx_reader
        required_exts.add(".docx")
    if pptx_reader is not None:
        file_extractor[".pptx"] = pptx_reader
        required_exts.add(".pptx")
    if excel_reader is not None:
        for ext in {".xlsx", ".xls"}:
            file_extractor[ext] = excel_reader
            required_exts.add(ext)

    # Common document formats
    if pdf_reader is not None:
        file_extractor[".pdf"] = pdf_reader
        required_exts.add(".pdf")
    if epub_reader is not None:
        file_extractor[".epub"] = epub_reader
        required_exts.add(".epub")
    if ipynb_reader is not None:
        file_extractor[".ipynb"] = ipynb_reader
        required_exts.add(".ipynb")

    # Structured text
    if csv_reader is not None:
        for ext in {".csv", ".tsv"}:
            file_extractor[ext] = csv_reader
            required_exts.add(ext)
    elif flat_reader is not None:
        for ext in {".csv", ".tsv"}:
            file_extractor[ext] = flat_reader
            required_exts.add(ext)

    # Custom readers override defaults
    custom_extractors, custom_exts = _load_custom_readers()
    file_extractor.update(custom_extractors)
    required_exts.update(custom_exts)

    return file_extractor, sorted(required_exts), warnings


def get_upload_extensions() -> List[str]:
    _, required_exts, _ = get_reader_config()
    if not required_exts:
        required_exts = DEFAULT_REQUIRED_EXTENSIONS
    return sorted({ext.lstrip(".") for ext in required_exts})
