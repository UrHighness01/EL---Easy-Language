"""urllib FFI wrapper for EL — HTTP requests and URL utilities."""
import urllib.request as _request
import urllib.parse as _parse
import urllib.error as _error
import json as _json


def get(url, headers=None, timeout=30):
    """Fetch a URL with GET. Returns dict with status, body, headers."""
    req = _request.Request(url, headers=headers or {})
    try:
        with _request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            return {
                "status": resp.status,
                "body": body,
                "headers": dict(resp.headers),
                "url": resp.url,
            }
    except _error.HTTPError as e:
        return {
            "status": e.code,
            "body": e.read().decode("utf-8", errors="replace"),
            "headers": dict(e.headers),
            "url": url,
        }


def post(url, data=None, json=None, headers=None, timeout=30):
    """POST to URL. Pass data as dict or json as dict."""
    h = {"Content-Type": "application/x-www-form-urlencoded"}
    if json is not None:
        payload = _json.dumps(json).encode()
        h["Content-Type"] = "application/json"
    elif data is not None:
        if isinstance(data, dict):
            payload = _parse.urlencode(data).encode()
        else:
            payload = data.encode() if isinstance(data, str) else data
    else:
        payload = b""
    if headers:
        h.update(headers)
    req = _request.Request(url, data=payload, headers=h, method="POST")
    try:
        with _request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            return {"status": resp.status, "body": body, "headers": dict(resp.headers)}
    except _error.HTTPError as e:
        return {"status": e.code, "body": e.read().decode("utf-8", errors="replace"), "headers": {}}


def urlencode(params):
    """Encode a dict to a query string."""
    return _parse.urlencode(params)


def urldecode(query):
    """Decode a query string to a dict."""
    return dict(_parse.parse_qsl(query))


def quote(s, safe="/"):
    """Percent-encode a string."""
    return _parse.quote(s, safe=safe)


def unquote(s):
    """Decode percent-encoded string."""
    return _parse.unquote(s)


def urlparse(url):
    """Parse a URL into components dict."""
    p = _parse.urlparse(url)
    return {
        "scheme": p.scheme,
        "netloc": p.netloc,
        "path": p.path,
        "query": p.query,
        "fragment": p.fragment,
        "username": p.username,
        "password": p.password,
        "hostname": p.hostname,
        "port": p.port,
    }


def urljoin(base, url):
    """Join a base URL and a relative URL."""
    return _parse.urljoin(base, url)
