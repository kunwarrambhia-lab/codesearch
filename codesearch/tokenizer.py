import re

IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
CAMEL_ACRONYM = re.compile(r"([A-Z]+)([A-Z][a-z])")   # "HTTPServer" -> "HTTP Server"
CAMEL_LOWER_UPPER = re.compile(r"([a-z0-9])([A-Z])")  # "getUser"    -> "get User"


def split_identifier(ident):
    """'getUserName' / 'get_user_name' / 'HTTPServer' -> list of lowercase words."""
    ident = CAMEL_ACRONYM.sub(r"\1 \2", ident)
    ident = CAMEL_LOWER_UPPER.sub(r"\1 \2", ident)
    return [p.lower() for p in re.split(r"[_\s]+", ident) if p]


def tokenize(text):
    """Turn code or a query into searchable tokens.

    For a compound identifier we keep BOTH the whole thing and its parts,
    so 'getUserName' matches a search for 'getusername' and for 'user'.
    """
    tokens = []
    for ident in IDENT.findall(text):
        parts = split_identifier(ident)
        if len(parts) > 1:
            tokens.append(ident.lower())
        tokens.extend(parts)
    return [t for t in tokens if len(t) > 1]