"""Download the home page of a website and a few pages it links to, respecting robots.txt."""
import html
import http.client
import re
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser

# A server can also reset the connection or cut a response short; those are OSError
# and HTTPException, not URLError. Any of them only means this one page failed.
NETWORK_ERRORS = (OSError, ValueError, http.client.HTTPException)
USER_AGENT = "quote-checked-extraction"
PAUSE_SECONDS = 1.0
MAX_BYTES = 5_000_000
WANTED = {"contact": ("contact",), "about": ("about",), "services": ("services",)}
NOT_HTML = (".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".pdf", ".zip", ".doc", ".docx")


class SameSiteRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if _host(newurl) != _host(req.full_url):
            raise urllib.error.URLError(f"redirect to another site: {newurl}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


OPENER = urllib.request.build_opener(SameSiteRedirects)


def get(url):
    # An umlaut in the host needs IDNA (xn--...); percent-encoding it gives HTTP 400.
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ("http", "https"):
        raise ValueError(f"not a web address: {url}")
    url = parts._replace(netloc=parts.netloc.encode("idna").decode("ascii")).geturl()
    url = urllib.parse.quote(url, safe=":/?#[]@!$&'()*+,;=%")  # links may contain umlauts
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with OPENER.open(req, timeout=20) as r:
        charset = r.headers.get_content_charset() or "utf-8"
        return r.geturl(), r.read(MAX_BYTES).decode(charset, errors="replace")


def allowed(url):
    parts = urllib.parse.urlparse(url)
    # RobotFileParser.read() sends Python's own User-Agent, and some servers answer it
    # with 403, which the parser takes as "everything forbidden". Fetch it with ours.
    try:
        _, body = get(f"{parts.scheme}://{parts.netloc}/robots.txt")
    except urllib.error.HTTPError as e:
        return e.code < 500  # RFC 9309: a 4xx robots.txt means no restrictions
    rules = urllib.robotparser.RobotFileParser()
    rules.parse(body.splitlines())
    return rules.can_fetch(USER_AGENT, url)


def _host(url):
    # example.com and www.example.com are one site.
    return urllib.parse.urlparse(url).netloc.lower().removeprefix("www.")


def find_link(page, base, words):
    """First link on the same site whose label or path contains one of the words."""
    for href, text in re.findall(r'<a\s[^>]*href="([^"#]+)"[^>]*>(.*?)</a>', page, flags=re.S | re.I):
        url = urllib.parse.urljoin(base, html.unescape(href))
        parts = urllib.parse.urlparse(url)
        if _host(url) != _host(base) or parts.path.lower().endswith(NOT_HTML):
            continue
        label = html.unescape(re.sub(r"<[^>]+>", " ", text)).strip().lower()
        # Not the host: a word in the domain name would match every link.
        if any(w in label + " " + (parts.path + "?" + parts.query).lower() for w in words):
            return url
    return None


def _ssl_failure(e):
    return isinstance(e, ssl.SSLError) or isinstance(getattr(e, "reason", None), ssl.SSLError)


def open_home(website):
    """Fetch the home page. If the https certificate is broken, try www.
    Certificate verification is never disabled."""
    if "://" in website:
        candidates = [website]
    else:
        bare = website.removeprefix("www.")
        candidates = [f"https://{bare}", f"https://www.{bare}"]
    for i, url in enumerate(candidates):
        try:
            if not allowed(url):
                return None, None
            return get(url)
        except (urllib.error.URLError, ssl.SSLError) as e:
            if not _ssl_failure(e) or i == len(candidates) - 1:
                raise


def download(website):
    """Return {page name: HTML}. A linked page that fails or is disallowed is left out."""
    home_url, home = open_home(website)
    if home is None:
        return {}
    found = {"home": home}
    for name, words in WANTED.items():
        url = find_link(home, home_url, words)
        if not url:
            continue
        time.sleep(PAUSE_SECONDS)
        try:
            if allowed(url):
                _, found[name] = get(url)
        except NETWORK_ERRORS:
            continue
    return found
