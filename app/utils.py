import io
import codecs
import chardet

def ensure_utf8_bytes(raw_bytes: bytes) -> bytes:
    """
    Try to decode bytes and return sanitized utf-8 bytes.
    Use chardet to detect encoding then decode and re-encode as utf-8.
    Replace errors as fallback.
    """
    try:
        raw_bytes.decode('utf-8')
        return raw_bytes
    except UnicodeDecodeError:
        # try to detect
        try:
            detected = chardet.detect(raw_bytes)
            enc = detected.get("encoding") or "utf-8"
            # Handle common encoding issues
            if enc.lower() in ['windows-1252', 'iso-8859-1']:
                text = raw_bytes.decode(enc, errors="replace")
                return text.encode("utf-8")
        except Exception:
            return raw_bytes.decode("utf-8", errors="replace").encode("utf-8")
