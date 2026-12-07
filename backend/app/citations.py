# citations.py - checks that every [S1]-style tag in an answer points to a passage that was really retrieved
import re

# matches [S1] and also grouped tags such as [S1, S2]
TAG_GROUP = re.compile(r"\[\s*(S\d+(?:\s*[,;]\s*S\d+)*)\s*\]")


def extract_tags(text: str) -> set:
    tags = set()
    for group in TAG_GROUP.findall(text):
        tags.update(re.findall(r"S\d+", group))
    return tags


def strip_tags(text: str) -> str:
    return re.sub(r"\s*" + TAG_GROUP.pattern, "", text)


def check_citations(text: str, passages: list) -> bool:
    """True only if the answer cites at least one passage and every cited tag was really retrieved."""
    cited = extract_tags(text)
    valid = {p["sid"] for p in passages}
    return len(cited) > 0 and cited.issubset(valid)


def _names(group: str, passages: list) -> str:
    """Source organizations for the tags in a group such as 'S1, S2' (duplicates removed, order kept)."""
    org = {p["sid"]: p["org"] for p in passages}
    names = []
    for sid in re.findall(r"S\d+", group):
        if org.get(sid) and org[sid] not in names:
            names.append(org[sid])
    return " and ".join(names)


_TAG_INNER = r"\[\s*(S\d+(?:\s*[,;]\s*S\d+)*)\s*\]"
_AFTER_WORD = re.compile(r"(?i)\b(according to|per|from|by|based on)\s+" + _TAG_INNER)
_SENTENCE_START = re.compile(r"(^|[.!?]\s+)" + _TAG_INNER + r"(?=\s+(?:also\s+)?[a-z])")


def render_tags(text: str, passages: list) -> str:
    """Display only: where a tag stood in for a source name ('According to [S1],' or '[S2] also recommends')
    write the organization instead; remove every other tag. Does not affect the citation check."""
    def named(m):
        n = _names(m.group(2), passages)
        return f"{m.group(1)} {n}" if n else m.group(1)

    def at_start(m):
        n = _names(m.group(2), passages)
        return f"{m.group(1)}{n}" if n else m.group(1).rstrip()

    text = _AFTER_WORD.sub(named, text)
    text = _SENTENCE_START.sub(at_start, text)
    return strip_tags(text)
