from llm_text_reader.speech import read_text_file
from llm_text_reader.txt_reader import TextFileReaderNode, main

__all__ = ["TextFileReaderNode", "main", "read_text_file"]

if __name__ == "__main__":
    raise SystemExit(main())