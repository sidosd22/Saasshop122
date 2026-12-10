"""
Text sanitizing helpers shared by validation, the Arabic text pipeline and PDFs.
"""

# Unicode bidirectional isolate (U+2066-U+2069) and embedding/override
# (U+202A-U+202E) controls. They are invisible formatting marks that often
# arrive through copy-paste from other applications. The python-bidi library
# cannot process isolates and fails with "LRI not allowed here", so they are
# removed before any bidi processing and at data entry.
BIDI_CONTROL_CHARS = (
    "\u202a\u202b\u202c\u202d\u202e"
    "\u2066\u2067\u2068\u2069"
)
_BIDI_CONTROL_TABLE = {ord(ch): None for ch in BIDI_CONTROL_CHARS}


def strip_bidi_controls(text):
    """Return ``text`` without bidi isolate/embedding controls (non-strings pass through)."""
    if not isinstance(text, str):
        return text
    return text.translate(_BIDI_CONTROL_TABLE)
