"""LinkedIn profile address: check and normalise (FR-1.12, CR-01 rule 7, contract 10.2).

Pure string work. The server NEVER fetches the address.
"""
from __future__ import annotations

import re

LINKEDIN_MESSAGE = "Enter your LinkedIn profile address, for example linkedin.com/in/your-name."

# Used with fullmatch, so nothing may stand before or after. re.ASCII keeps "ignore case" to ASCII letters: without
# it, look-alike letters such as the long s or the Kelvin sign would match "s" and "k".
# The scheme is optional but only https; one optional label before the domain: www or a two-letter country code.
# "/in/" is the only accepted path (no company or school pages); no query, fragment, port, user info or extra path.
_PROFILE = re.compile(
    r"(?i:(?:https://)?(?:(?:www|[a-z]{2})\.)?linkedin\.com)"
    r"/in/"
    r"(?P<handle>[A-Za-z0-9_%\-]{3,100})"
    r"/?",
    re.ASCII,
)


def normalise_linkedin_url(raw: object) -> str | None:
    """The stored form `https://www.linkedin.com/in/<handle>`, or None when `raw` is not a profile address.
    Surrounding spaces and one trailing slash are ignored. The handle keeps its case."""
    if not isinstance(raw, str):
        return None
    match = _PROFILE.fullmatch(raw.strip())
    if match is None:
        return None
    return f"https://www.linkedin.com/in/{match['handle']}"
