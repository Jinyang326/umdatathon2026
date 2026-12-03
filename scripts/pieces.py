"""Split ORDERING_DETAILS into the pieces its ORDERING_TOKENS names, and class each business-type piece by punctuation."""
import re
TOK = re.compile(r"<([a-z_]+)(?::([^>]*))?>")
KINDS = ("business", "other_words", "company_keyword", "last_name", "first_name")

def piece_len(name, param):
    if name in ("line_break",):
        return 0
    if name == "country_code":
        return 2
    if name in ("chr", "separator", "stop_word"):
        return len(param or "")
    last = (param or "").split(":")[-1]
    return int(last) if last.isdigit() else None

def klass(text):
    if text.endswith(","): return "trailing comma"
    if "," in text: return "comma"
    if "-" in text: return "hyphen"
    if "&" in text: return "ampersand"
    if "'" in text: return "apostrophe"
    if "." in text: return "dot"
    return "plain"

def pieces(details, tokens):
    d = details.replace("\n", ""); t = tokens.replace("\n", "")
    i = 0; pos = 0; out = []
    for m in TOK.finditer(t):
        lit = t[pos:m.start()]
        if d[i:i + len(lit)].upper() != lit.upper():
            return None
        i += len(lit); pos = m.end()
        n = piece_len(m.group(1), m.group(2))
        if n is None:
            return None
        if m.group(1) in KINDS:
            out.append((m.group(1), n, d[i:i + n]))
        i += n
    if d[i:].upper() != t[pos:].upper():
        return None
    return out
