"""
HTTP Client Module for EL Language

Provides HTTP client functionality for web requests:
- All HTTP methods (GET, POST, PUT, DELETE, PATCH, HEAD, OPTIONS)
- Response objects with JSON support
- Session management with persistent headers/cookies
- Request options (headers, params, timeout, auth)
- SSL/TLS support

All functions handle errors gracefully and provide clear error messages.
"""

from typing import Optional, Dict, Any, Union
import urllib.request
import urllib.parse
import urllib.error
import json as json_module
import ssl
from http.client import HTTPResponse as HTTPClientResponse
from io import BytesIO


class Response:
    """HTTP response object with convenient methods."""

    def __init__(self, status_code: int, headers: Dict[str, str], content: bytes, url: str):
        """
        Initialize Response object.

        Args:
            status_code: HTTP status code (200, 404, etc.)
            headers: Response headers as dict
            content: Response body as bytes
            url: Request URL
        """
        self.status_code = status_code
        self.headers = headers
        self.content = content
        self.url = url
        self._text: Optional[str] = None
        self._json: Optional[Any] = None

    @property
    def ok(self) -> bool:
        """True if status code is less than 400."""
        return 200 <= self.status_code < 400

    @property
    def text(self) -> str:
        """Response body as text (decoded from bytes)."""
        if self._text is None:
            # Try to get encoding from headers
            encoding = 'utf-8'
            content_type = self.headers.get('Content-Type', '')
            if 'charset=' in content_type:
                encoding = content_type.split('charset=')[1].split(';')[0].strip()

            try:
                self._text = self.content.decode(encoding)
            except UnicodeDecodeError:
                self._text = self.content.decode('utf-8', errors='replace')

        return self._text

    def json(self) -> Any:
        """
        Parse response body as JSON.

        Returns:
            Parsed JSON data (dict, list, etc.)

        Raises:
            ValueError: If response is not valid JSON
        """
        if self._json is None:
            self._json = json_module.loads(self.text)
        return self._json

    def raise_for_status(self) -> None:
        """
        Raise exception if response status indicates error.

        Raises:
            HTTPError: If status code >= 400
        """
        if not self.ok:
            # Note: HTTPError expects email.message.Message for headers,
            # but accepts dict-like objects. Using type: ignore to suppress warning.
            raise urllib.error.HTTPError(
                self.url,
                self.status_code,
                f"HTTP {self.status_code} Error",
                self.headers,  # type: ignore
                BytesIO(self.content)
            )

    def __repr__(self) -> str:
        return f"<Response [{self.status_code}]>"


class Session:
    """HTTP session for making multiple requests with persistent settings."""

    def __init__(self):
        """Initialize a new session."""
        self.headers: Dict[str, str] = {}
        self.cookies: Dict[str, str] = {}
        self.timeout: Optional[float] = None
        self.verify_ssl: bool = True

    def request(
        self,
        method: str,
        url: str,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        data: Optional[Union[str, bytes, Dict[str, Any]]] = None,
        json: Optional[Any] = None,
        timeout: Optional[float] = None,
        auth: Optional[tuple] = None,
        verify: Optional[bool] = None,
    ) -> Response:
        """
        Make an HTTP request with this session.

        Args:
            method: HTTP method (GET, POST, etc.)
            url: URL to request
            params: URL query parameters
            headers: Request headers (merged with session headers)
            data: Request body (string, bytes, or dict for form data)
            json: JSON data to send (sets Content-Type automatically)
            timeout: Request timeout in seconds
            auth: (username, password) tuple for basic auth
            verify: Verify SSL certificates (overrides session setting)

        Returns:
            Response object
        """
        # Merge session headers with request headers
        merged_headers = dict(self.headers)
        if headers:
            merged_headers.update(headers)

        # Use session timeout if not specified
        if timeout is None:
            timeout = self.timeout

        # Use session SSL verify setting if not specified
        if verify is None:
            verify = self.verify_ssl

        return HTTPModule._request(
            method=method,
            url=url,
            params=params,
            headers=merged_headers,
            data=data,
            json=json,
            timeout=timeout,
            auth=auth,
            verify=verify,
            cookies=self.cookies,
        )

    def get(self, url: str, **kwargs) -> Response:
        """Make a GET request."""
        return self.request('GET', url, **kwargs)

    def post(self, url: str, **kwargs) -> Response:
        """Make a POST request."""
        return self.request('POST', url, **kwargs)

    def put(self, url: str, **kwargs) -> Response:
        """Make a PUT request."""
        return self.request('PUT', url, **kwargs)

    def delete(self, url: str, **kwargs) -> Response:
        """Make a DELETE request."""
        return self.request('DELETE', url, **kwargs)

    def patch(self, url: str, **kwargs) -> Response:
        """Make a PATCH request."""
        return self.request('PATCH', url, **kwargs)

    def head(self, url: str, **kwargs) -> Response:
        """Make a HEAD request."""
        return self.request('HEAD', url, **kwargs)

    def options(self, url: str, **kwargs) -> Response:
        """Make an OPTIONS request."""
        return self.request('OPTIONS', url, **kwargs)

    def close(self) -> None:
        """Close the session (cleanup)."""
        # In urllib, no explicit cleanup needed
        pass

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
        return False


class HTTPModule:
    """HTTP client operations namespace for EL."""

    @staticmethod
    def _request(
        method: str,
        url: str,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        data: Optional[Union[str, bytes, Dict[str, Any]]] = None,
        json: Optional[Any] = None,
        timeout: Optional[float] = None,
        auth: Optional[tuple] = None,
        verify: bool = True,
        cookies: Optional[Dict[str, str]] = None,
    ) -> Response:
        """
        Internal method to make HTTP requests.

        Args:
            method: HTTP method
            url: URL to request
            params: URL query parameters
            headers: Request headers
            data: Request body
            json: JSON data
            timeout: Timeout in seconds
            auth: Basic auth credentials
            verify: Verify SSL certificates
            cookies: Cookies to send

        Returns:
            Response object
        """
        # Build URL with query parameters
        if params:
            query_string = urllib.parse.urlencode(params)
            separator = '&' if '?' in url else '?'
            url = f"{url}{separator}{query_string}"

        # Prepare headers
        req_headers = headers.copy() if headers else {}

        # Prepare request body
        body: Optional[bytes] = None

        if json is not None:
            # JSON data
            body = json_module.dumps(json).encode('utf-8')
            req_headers['Content-Type'] = 'application/json'
        elif data is not None:
            # Form data or raw data
            if isinstance(data, dict):
                # Form-encoded data
                body = urllib.parse.urlencode(data).encode('utf-8')
                req_headers['Content-Type'] = 'application/x-www-form-urlencoded'
            elif isinstance(data, str):
                body = data.encode('utf-8')
            elif isinstance(data, bytes):
                body = data

        # Add cookies
        if cookies:
            cookie_str = '; '.join(f"{k}={v}" for k, v in cookies.items())
            req_headers['Cookie'] = cookie_str

        # Create request
        request = urllib.request.Request(
            url,
            data=body,
            headers=req_headers,
            method=method.upper()
        )

        # Add basic auth
        if auth:
            username, password = auth
            credentials = f"{username}:{password}".encode('utf-8')
            import base64
            b64_credentials = base64.b64encode(credentials).decode('ascii')
            request.add_header('Authorization', f'Basic {b64_credentials}')

        # Configure SSL context
        ssl_context = None
        if not verify:
            ssl_context = ssl.create_default_context()
            ssl_context.check_hostname = False
            ssl_context.verify_mode = ssl.CERT_NONE

        # Make request
        try:
            if ssl_context:
                response = urllib.request.urlopen(request, timeout=timeout, context=ssl_context)
            else:
                response = urllib.request.urlopen(request, timeout=timeout)

            # Read response
            content = response.read()
            status_code = response.status
            headers_dict = dict(response.headers)

            return Response(
                status_code=status_code,
                headers=headers_dict,
                content=content,
                url=url
            )

        except urllib.error.HTTPError as e:
            # HTTP error (4xx, 5xx)
            content = e.read() if hasattr(e, 'read') else b''
            return Response(
                status_code=e.code,
                headers=dict(e.headers) if hasattr(e, 'headers') else {},
                content=content,
                url=url
            )

        except urllib.error.URLError as e:
            # Connection error
            raise ConnectionError(f"Failed to connect to {url}: {e.reason}")

        except TimeoutError:
            raise TimeoutError(f"Request to {url} timed out")

    # ============================================================================
    # HTTP Methods
    # ============================================================================

    @staticmethod
    def get(url: str, **kwargs) -> Response:
        """
        Make a GET request.

        Args:
            url: URL to request
            params: URL query parameters (dict)
            headers: Request headers (dict)
            timeout: Request timeout in seconds (float)
            auth: (username, password) for basic auth
            verify: Verify SSL certificates (bool, default True)

        Returns:
            Response object

        Examples:
            >>> response = http.get('https://api.github.com/users/github')
            >>> print(response.status_code)
            200
            >>> data = response.json()
        """
        return HTTPModule._request('GET', url, **kwargs)

    @staticmethod
    def post(
        url: str,
        data: Optional[Union[str, bytes, Dict[str, Any]]] = None,
        json: Optional[Any] = None,
        **kwargs
    ) -> Response:
        """
        Make a POST request.

        Args:
            url: URL to request
            data: Form data (dict) or raw data (str/bytes)
            json: JSON data (dict, list, etc.)
            params: URL query parameters (dict)
            headers: Request headers (dict)
            timeout: Request timeout in seconds (float)
            auth: (username, password) for basic auth
            verify: Verify SSL certificates (bool, default True)

        Returns:
            Response object

        Examples:
            >>> # Post JSON data
            >>> response = http.post('https://api.example.com/data',
            ...                      json={'key': 'value'})

            >>> # Post form data
            >>> response = http.post('https://api.example.com/form',
            ...                      data={'username': 'user', 'password': 'pass'})
        """
        return HTTPModule._request('POST', url, data=data, json=json, **kwargs)

    @staticmethod
    def put(
        url: str,
        data: Optional[Union[str, bytes, Dict[str, Any]]] = None,
        json: Optional[Any] = None,
        **kwargs
    ) -> Response:
        """Make a PUT request."""
        return HTTPModule._request('PUT', url, data=data, json=json, **kwargs)

    @staticmethod
    def delete(url: str, **kwargs) -> Response:
        """Make a DELETE request."""
        return HTTPModule._request('DELETE', url, **kwargs)

    @staticmethod
    def patch(
        url: str,
        data: Optional[Union[str, bytes, Dict[str, Any]]] = None,
        json: Optional[Any] = None,
        **kwargs
    ) -> Response:
        """Make a PATCH request."""
        return HTTPModule._request('PATCH', url, data=data, json=json, **kwargs)

    @staticmethod
    def head(url: str, **kwargs) -> Response:
        """Make a HEAD request."""
        return HTTPModule._request('HEAD', url, **kwargs)

    @staticmethod
    def options(url: str, **kwargs) -> Response:
        """Make an OPTIONS request."""
        return HTTPModule._request('OPTIONS', url, **kwargs)

    @staticmethod
    def request(method: str, url: str, **kwargs) -> Response:
        """
        Make an HTTP request with custom method.

        Args:
            method: HTTP method (GET, POST, etc.)
            url: URL to request
            **kwargs: Same as get() method

        Returns:
            Response object
        """
        return HTTPModule._request(method, url, **kwargs)

    # ============================================================================
    # Session Management
    # ============================================================================

    @staticmethod
    def Session() -> Session:
        """
        Create a new HTTP session.

        Sessions allow you to persist certain parameters across requests,
        such as headers and cookies.

        Returns:
            Session object

        Examples:
            >>> session = http.Session()
            >>> session.headers['Authorization'] = 'Bearer token123'
            >>> response = session.get('https://api.example.com/data')

            >>> # Using context manager
            >>> with http.Session() as session:
            ...     session.headers['User-Agent'] = 'EL/1.0'
            ...     resp1 = session.get('https://api.example.com/page1')
            ...     resp2 = session.get('https://api.example.com/page2')
        """
        return Session()


# Create singleton instance
http = HTTPModule()
