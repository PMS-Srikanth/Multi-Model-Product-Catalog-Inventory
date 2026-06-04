from typing import List

try:
    import easyocr
except ImportError:  # pragma: no cover
    easyocr = None

_reader = None

def _get_reader():
    global _reader
    if _reader is None:
        if easyocr is None:
            raise RuntimeError("EasyOCR is not installed")
        _reader = easyocr.Reader(["en"], gpu=False)
    return _reader


def extract_text(image_path: str) -> str:
    reader = _get_reader()
    results: List[str] = reader.readtext(image_path, detail=0)
    return "\n".join(results)
