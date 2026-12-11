"""Published GitHub Pages address, shared by the 2D and 3D builds for the absolute og:url / og:image
link-preview tags. Override with the SITE_URL environment variable; an empty value leaves those tags out."""
import os

SITE_URL = "https://maxhdodson.github.io/nwa-retail-access/"


def site_url() -> str:
    """The site root with a trailing slash, or "" when SITE_URL is set to empty."""
    site = os.environ.get("SITE_URL", SITE_URL).strip()
    return site.rstrip("/") + "/" if site else ""
