# Using Local RAG

## Quick Start

1. Set your Ollama endpoint and model under Settings
2. Upload your documents for processing
3. Once complete, ask questions based on your documents!

## Local Files

Local RAG supports common formats including PDF, Markdown, TXT, CSV/TSV, Word
(.docx), PowerPoint (.pptx), Excel (.xlsx/.xls), source code, and config files
such as JSON, YAML, TOML, and INI. You can also index entire folders like
Downloads, Documents, and Desktop from the Local Files tab.

To add custom file handlers, create `config/file_readers.json` (or set
`LOCAL_RAG_READER_CONFIG`) with a mapping of file extensions to reader classes.

Example:

```json
{
  ".myext": {
    "class": "my_package.readers.MyReader",
    "kwargs": {
      "option": "value"
    }
  }
}
```

Sample reader (included in the repo):

```json
{
  ".note": {
    "class": "utils.readers.sample_reader.SampleNoteReader"
  }
}
```

## Settings

All options within the RAG pipeline are exposed to users after toggling `Settings > Show Advanced Options`.

### Ollama

| Setting           | Description                                                            | Default                       |
|-------------------|------------------------------------------------------------------------|-------------------------------|
| Ollama Endpoint   | The location of your locally hosted Ollama API                         | http://localhost:11434        |
| Model             | Large language model to use what generating chat completions           |                               |
| System Prompt     | Initial system prompt used when initializing the LLM                   | (Please see source code)      |
| Top K             | Number of most similar documents to retrieve in response to a query    | 3                             |
| Chat Mode         | [Llama Index](#) chat mode to utilize during retrievals                | Best                          |

### Embeddings

| Setting           | Description                                                             | Default               |
|-------------------|-------------------------------------------------------------------------|-----------------------|
| Embedding Model   | Embedding model to be used for vectorize your files                     | bge-large-en-v1.5     |
| Chunk Size        | Improves embedding precision by focusing on smaller text portions       | 1024                  |
