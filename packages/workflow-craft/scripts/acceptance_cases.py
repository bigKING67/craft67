"""Deliberately incomplete repairs for testing acceptance suites."""


def _replace_once(source, before, after):
    if source.count(before) != 1:
        raise ValueError('Expected exactly one historical source anchor')
    return source.replace(before, after, 1)


def candidates(name: str, repaired: bytes) -> dict[str, bytes]:
    """Build named negative controls from a pinned historical repair."""
    if name == 'clip':
        anchor = b'  if (raw === null || raw === undefined || (typeof raw === "string" && raw.trim() === "")) {'
        return {
            'null_only': _replace_once(repaired, anchor, b'  if (raw === null || raw === undefined) {'),
            'ascii_blank_only': _replace_once(repaired, anchor, b'  if (raw == null || (typeof raw === "string" && /^[ \\t\\r\\n]*$/.test(raw))) {'),
        }
    if name == 'headings':
        return {
            'ignore_tables': _replace_once(repaired, b'row.kind in {KIND_TEXT, KIND_LIST_ITEM, KIND_VERBATIM}', b'row.kind in {KIND_TEXT, KIND_LIST_ITEM}'),
            'hide_thin_sections': _replace_once(repaired, b'thin_sections >= 3', b'thin_sections >= 100'),
        }
    if name == 'models':
        anchor = b"if any(ch in path for ch in ('*', '?', '[', ']')):"
        return {
            'star_only': _replace_once(repaired, anchor, b"if '*' in path:"),
            'omit_question': _replace_once(repaired, anchor, b"if any(ch in path for ch in ('*', '[', ']')):"),
        }
    if name == 'workspace':
        anchor = b'    path = PurePosixPath(path).as_posix()'
        return {
            'ascii_only': _replace_once(repaired, anchor, b'    if not path.isascii(): return False\n' + anchor),
            'case_insensitive': _replace_once(repaired, b'if path == prefix or',
                                              b'if path.casefold() == prefix.casefold() or'),
        }
    raise ValueError('Unknown historical case')
