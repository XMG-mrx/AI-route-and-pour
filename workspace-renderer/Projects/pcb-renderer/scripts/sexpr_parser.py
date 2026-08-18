"""
Minimal S-expression parser for KiCad .kicad_pcb files (v6+ / v10 format).
Returns nested Python lists. Tokens are strings.
"""
import re


def parse_sexpr(text: str) -> list:
    """Parse a KiCad S-expression string into nested lists."""
    tokens = _tokenize(text)
    result, _ = _parse_tokens(tokens, 0)
    return result


def _tokenize(text: str) -> list[str]:
    """Split sexpr text into tokens: (, ), strings, atoms."""
    token_re = re.compile(
        r"""
        \s+                      |  # whitespace (skip)
        "(?:[^"\\]|\\.)*"        |  # quoted string
        [^\s()"]+                |  # bare atom
        \(                       |  # open paren
        \)                          # close paren
        """,
        re.VERBOSE | re.DOTALL,
    )
    tokens = []
    for m in token_re.finditer(text):
        t = m.group()
        if t.isspace():
            continue
        if t.startswith('"'):
            # Unescape
            tokens.append(t[1:-1].replace('\\"', '"').replace("\\\\", "\\"))
        elif t == "(":
            tokens.append("(")
        elif t == ")":
            tokens.append(")")
        else:
            tokens.append(t)
    return tokens


def _parse_tokens(tokens: list[str], pos: int) -> tuple[list, int]:
    """Recursively parse tokens starting at pos (which should be '(')."""
    if pos >= len(tokens) or tokens[pos] != "(":
        raise ValueError(f"Expected '(' at position {pos}, got {tokens[pos] if pos < len(tokens) else 'EOF'}")
    pos += 1  # skip '('
    node = []
    while pos < len(tokens) and tokens[pos] != ")":
        if tokens[pos] == "(":
            child, pos = _parse_tokens(tokens, pos)
            node.append(child)
        else:
            node.append(tokens[pos])
            pos += 1
    if pos >= len(tokens):
        raise ValueError("Unexpected end of tokens, missing ')'")
    pos += 1  # skip ')'
    return node, pos


def find_all(tree: list, tag: str) -> list[list]:
    """Find all sub-lists whose first element is `tag`."""
    results = []
    if isinstance(tree, list):
        if tree and tree[0] == tag:
            results.append(tree)
        for item in tree:
            results.extend(find_all(item, tag))
    return results


def get_value(node: list, tag: str, default=None):
    """Get the value of a (tag value) pair inside a node."""
    for item in node:
        if isinstance(item, list) and item and item[0] == tag:
            return item[1] if len(item) > 1 else None
    return default


def get_all_values(node: list, tag: str) -> list:
    """Get all values of (tag value) pairs inside a node."""
    results = []
    for item in node:
        if isinstance(item, list) and item and item[0] == tag:
            if len(item) > 1:
                results.append(item[1])
    return results
