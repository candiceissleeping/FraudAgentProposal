"""Split an SEC staff comment letter into its numbered comments.

Staff comments are numbered 1, 2, 3, ... in order. A letter also quotes headings from the filing, and a note heading
such as "12. Income Taxes, page 81" starts with a number too, so numbered lines are accepted only in sequence and
only when they are not such a heading.
"""
import re

NUMBERED = re.compile(r"^\s*(\d{1,2})\.(?:\s+(\S.*))?$")  # the text may start on the next line
HEADING = re.compile(r",\s*pages?\s+[\dA-Za-z-]+\s*$")  # "12. Income Taxes, page 81"
CLOSING = re.compile(r"(?i)we remind you|in closing|please contact|you may contact")


def split_comments(text):
    """The letter's numbered comments, in order, each as one string."""
    comments, cur = [], None
    for line in text.split("\n"):
        m = NUMBERED.match(line)
        if m and not HEADING.search(line):
            n = int(m.group(1))
            if n == len(comments) + 1:
                comments.append([(m.group(2) or "").strip()])
                cur = comments[-1]
                continue
            if n == len(comments) and len(comments[-1]) == 1 and not re.search(r"[.?:]$", comments[-1][0]):
                comments[-1] = [(m.group(2) or "").strip()]  # the earlier line with this number was a one-line heading
                cur = comments[-1]
                continue
        if cur is not None:
            if CLOSING.search(line):
                break
            if line.strip():
                cur.append(line.strip())
    return [" ".join(c).strip() for c in comments]


def count_comments(text):
    return len(split_comments(text))
