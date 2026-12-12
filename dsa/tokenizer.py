"""
Multi-File Codebase Normalization & Tokenization.

Strips single-line and multi-line comments, normalizes whitespace, and
canonicalizes user-defined identifiers (variable/function names) into
positional placeholders (VAR_1, VAR_2, ...) while preserving language
keywords, literals, and structural operators.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List


KEYWORDS = frozenset({
    # Python
    "False", "None", "True", "and", "as", "assert", "async", "await",
    "break", "class", "continue", "def", "del", "elif", "else", "except",
    "finally", "for", "from", "global", "if", "import", "in", "is",
    "lambda", "nonlocal", "not", "or", "pass", "raise", "return", "try",
    "while", "with", "yield", "print", "len", "range", "self",
    # C / C++ / Java
    "auto", "bool", "case", "char", "const", "default", "do", "double",
    "enum", "extern", "float", "goto", "int", "long", "namespace", "new",
    "nullptr", "private", "protected", "public", "register", "short",
    "signed", "sizeof", "static", "struct", "switch", "template", "this",
    "throw", "typedef", "typename", "union", "unsigned", "using", "virtual",
    "void", "volatile", "include", "std", "cout", "cin", "endl", "vector",
    "string", "main", "printf", "scanf", "System", "out", "println",
})

# Matches string literals, identifiers/numbers, or multi-char/single-char operators
_TOKEN_RE = re.compile(
    r'"(?:\\.|[^"\\])*"'
    r"|'(?:\\.|[^'\\])*'"
    r"|==|!=|<=|>=|&&|\|\||->|::|\+\+|--"
    r"|[A-Za-z_][A-Za-z0-9_]*"
    r"|\d+(?:\.\d+)?"
    r"|[^\s]"
)


@dataclass
class NormalizedCode:
    """Holds normalized tokens, canonical text, and line-level token mappings."""
    tokens: List[str]
    normalized_text: str
    normalized_lines: List[str]
    original_lines: List[str]
    identifier_map: Dict[str, str]


def strip_comments(source: str) -> str:
    """Remove C/C++/Java (//, /* */) and Python (#) comments while preserving strings."""
    result: List[str] = []
    i = 0
    n = len(source)
    in_string: str | None = None

    while i < n:
        ch = source[i]

        if in_string is not None:
            result.append(ch)
            if ch == "\\" and i + 1 < n:
                result.append(source[i + 1])
                i += 2
                continue
            if ch == in_string:
                in_string = None
            i += 1
            continue

        if ch in ('"', "'"):
            in_string = ch
            result.append(ch)
            i += 1
        elif ch == "#":
            # Python-style single-line comment
            while i < n and source[i] != "\n":
                i += 1
        elif ch == "/" and i + 1 < n and source[i + 1] == "/":
            # C/C++/Java single-line comment
            i += 2
            while i < n and source[i] != "\n":
                i += 1
        elif ch == "/" and i + 1 < n and source[i + 1] == "*":
            # C/C++/Java block comment; preserve newlines for line alignment
            i += 2
            while i + 1 < n and not (source[i] == "*" and source[i + 1] == "/"):
                if source[i] == "\n":
                    result.append("\n")
                i += 1
            i += 2
        else:
            result.append(ch)
            i += 1

    return "".join(result)


def normalize_source(source: str, canonicalize_vars: bool = True) -> NormalizedCode:
    """
    Strip comments/whitespace and normalize identifiers into canonical tokens.

    Using positional placeholders (VAR_1, VAR_2, ...) ensures that renaming
    variables across a copied submission produces the exact same token stream.
    """
    original_lines = source.splitlines()
    comment_free = strip_comments(source)

    identifier_map: Dict[str, str] = {}
    full_identifier_map: Dict[str, str] = {}
    var_counter = 1
    all_tokens: List[str] = []
    normalized_lines: List[str] = []
    brace_depth = 0

    for raw_line in comment_free.splitlines():
        stripped = raw_line.lstrip()
        is_top_level_py_def = (len(raw_line) == len(stripped)) and stripped.startswith(("def ", "class "))
        is_top_level_c_func = (brace_depth == 0) and ("(" in stripped) and not stripped.startswith("#")
        if is_top_level_py_def or is_top_level_c_func:
            identifier_map.clear()
            var_counter = 1

        line_tokens: List[str] = []
        for tok in _TOKEN_RE.findall(raw_line):
            if tok == "{":
                brace_depth += 1
            elif tok == "}":
                brace_depth = max(0, brace_depth - 1)

            if tok.startswith(('"', "'")):
                norm_tok = "STR_LIT"
            elif tok[0].isdigit():
                norm_tok = "NUM_LIT"
            elif tok[0].isalpha() or tok[0] == "_":
                if tok in KEYWORDS or not canonicalize_vars:
                    norm_tok = tok
                else:
                    if tok not in identifier_map:
                        placeholder = f"VAR_{var_counter}"
                        identifier_map[tok] = placeholder
                        full_identifier_map[tok] = placeholder
                        var_counter += 1
                    norm_tok = identifier_map[tok]
            else:
                norm_tok = tok

            line_tokens.append(norm_tok)
            all_tokens.append(norm_tok)

        if line_tokens:
            normalized_lines.append(" ".join(line_tokens))

    return NormalizedCode(
        tokens=all_tokens,
        normalized_text=" ".join(all_tokens),
        normalized_lines=normalized_lines,
        original_lines=original_lines,
        identifier_map=full_identifier_map,
    )
