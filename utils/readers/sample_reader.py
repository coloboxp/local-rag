from pathlib import Path
from typing import List, Optional

from llama_index.core import Document
from llama_index.core.readers.base import BaseReader


class SampleNoteReader(BaseReader):
    """Example reader for a custom .note format."""

    def load_data(self, file: Path, extra_info: Optional[dict] = None) -> List[Document]:
        text = Path(file).read_text(encoding="utf-8", errors="ignore")
        metadata = dict(extra_info or {})
        metadata["file_type"] = ".note"
        return [Document(text=text, extra_info=metadata)]
