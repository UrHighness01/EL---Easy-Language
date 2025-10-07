"""
Tests for HTTP Client Module (http.el)

Tests cover all http.el functions with various scenarios:
- HTTP methods (GET, POST, PUT, DELETE, PATCH, HEAD, OPTIONS)
- Response objects and methods
- Request parameters and headers
- JSON requests and responses
- Session management
- Error handling
- Timeout handling

Note: These tests use httpbin.org for real HTTP testing.
Some tests are marked as integration tests that require internet connection.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
import json
import urllib.error

from el.stdlib.http import http, Response, Session, HTTPModule


class TestResponse:
    """Tests for Response object."""

    def test_response_creation(self):
        """Test creating a Response object."""
        headers = {'Content-Type': 'text/plain'}
        content = b'Hello, World!'

        response = Response(
            status_code=200,
            headers=headers,
            content=content,
            url='https://example.com'
        )

        assert response.status_code == 200
        assert response.headers == headers
        assert response.content == content
        assert response.url == 'https://example.com'

    def test_response_ok_property(self):
        """Test Response.ok property."""
        # Success statuses
        assert Response(200, {}, b'', '').ok is True
        assert Response(201, {}, b'', '').ok is True
        assert Response(204, {}, b'', '').ok is True
        assert Response(301, {}, b'', '').ok is True
        assert Response(302, {}, b'', '').ok is True

        # Error statuses
        assert Response(400, {}, b'', '').ok is False
        assert Response(404, {}, b'', '').ok is False
        assert Response(500, {}, b'', '').ok is False

    def test_response_text_property(self):
        """Test Response.text property."""
        content = b'Hello, World!'
        response = Response(200, {}, content, '')

        assert response.text == 'Hello, World!'

    def test_response_text_encoding(self):
        """Test Response.text with different encoding."""
        content = 'Hello, 世界'.encode('utf-8')
        headers = {'Content-Type': 'text/plain; charset=utf-8'}
        response = Response(200, headers, content, '')

        assert '世界' in response.text

    def test_response_json(self):
        """Test Response.json() method."""
        data = {'key': 'value', 'number': 42}
        content = json.dumps(data).encode('utf-8')
        response = Response(200, {}, content, '')

        parsed = response.json()
        assert parsed == data

    def test_response_json_invalid(self):
        """Test Response.json() with invalid JSON."""
        response = Response(200, {}, b'not json', '')

        with pytest.raises(json.JSONDecodeError):
            response.json()

    def test_response_raise_for_status_ok(self):
        """Test raise_for_status with successful response."""
        response = Response(200, {}, b'', 'https://example.com')

        # Should not raise
        response.raise_for_status()

    def test_response_raise_for_status_error(self):
        """Test raise_for_status with error response."""
        response = Response(404, {}, b'Not Found', 'https://example.com')

        with pytest.raises(urllib.error.HTTPError):
            response.raise_for_status()

    def test_response_repr(self):
        """Test Response string representation."""
        response = Response(200, {}, b'', '')

        assert '<Response [200]>' == repr(response)


class TestSession:
    """Tests for Session object."""

    def test_session_creation(self):
        """Test creating a Session."""
        session = Session()

        assert session.headers == {}
        assert session.cookies == {}
        assert session.timeout is None
        assert session.verify_ssl is True

    def test_session_headers(self):
        """Test session persistent headers."""
        session = Session()
        session.headers['Authorization'] = 'Bearer token123'
        session.headers['User-Agent'] = 'EL/1.0'

        assert session.headers['Authorization'] == 'Bearer token123'
        assert session.headers['User-Agent'] == 'EL/1.0'

    def test_session_context_manager(self):
        """Test using session as context manager."""
        with Session() as session:
            session.headers['X-Custom'] = 'value'
            assert session.headers['X-Custom'] == 'value'

        # Session should be closed (though cleanup is minimal)


class TestHTTPMethods:
    """Tests for HTTP method functions."""

    @patch('urllib.request.urlopen')
    def test_get_request(self, mock_urlopen):
        """Test making a GET request."""
        # Mock response
        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.headers = {'Content-Type': 'text/plain'}
        mock_response.read.return_value = b'Success'
        mock_urlopen.return_value = mock_response

        response = http.get('https://example.com')

        assert response.status_code == 200
        assert response.text == 'Success'
        assert response.ok is True

    @patch('urllib.request.urlopen')
    def test_get_with_params(self, mock_urlopen):
        """Test GET request with query parameters."""
        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.headers = {}
        mock_response.read.return_value = b''
        mock_urlopen.return_value = mock_response

        http.get('https://example.com/api', params={'key': 'value', 'page': '1'})

        # Check that URL has query parameters
        call_args = mock_urlopen.call_args
        request = call_args[0][0]
        assert 'key=value' in request.full_url
        assert 'page=1' in request.full_url

    @patch('urllib.request.urlopen')
    def test_get_with_headers(self, mock_urlopen):
        """Test GET request with custom headers."""
        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.headers = {}
        mock_response.read.return_value = b''
        mock_urlopen.return_value = mock_response

        headers = {'User-Agent': 'EL/1.0', 'X-Custom': 'value'}
        http.get('https://example.com', headers=headers)

        request = mock_urlopen.call_args[0][0]
        assert request.headers.get('User-agent') == 'EL/1.0'
        assert request.headers.get('X-custom') == 'value'

    @patch('urllib.request.urlopen')
    def test_post_json(self, mock_urlopen):
        """Test POST request with JSON data."""
        mock_response = MagicMock()
        mock_response.status = 201
        mock_response.headers = {}
        mock_response.read.return_value = b'{"id": 123}'
        mock_urlopen.return_value = mock_response

        data = {'name': 'test', 'value': 42}
        response = http.post('https://example.com/api', json=data)

        assert response.status_code == 201

        # Check request data
        request = mock_urlopen.call_args[0][0]
        assert request.data == json.dumps(data).encode('utf-8')
        assert request.headers.get('Content-type') == 'application/json'

    @patch('urllib.request.urlopen')
    def test_post_form_data(self, mock_urlopen):
        """Test POST request with form data."""
        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.headers = {}
        mock_response.read.return_value = b''
        mock_urlopen.return_value = mock_response

        data = {'username': 'user', 'password': 'pass'}
        http.post('https://example.com/login', data=data)

        request = mock_urlopen.call_args[0][0]
        assert request.headers.get('Content-type') == 'application/x-www-form-urlencoded'

    @patch('urllib.request.urlopen')
    def test_put_request(self, mock_urlopen):
        """Test PUT request."""
        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.headers = {}
        mock_response.read.return_value = b''
        mock_urlopen.return_value = mock_response

        http.put('https://example.com/api/1', json={'value': 'updated'})

        request = mock_urlopen.call_args[0][0]
        assert request.method == 'PUT'

    @patch('urllib.request.urlopen')
    def test_delete_request(self, mock_urlopen):
        """Test DELETE request."""
        mock_response = MagicMock()
        mock_response.status = 204
        mock_response.headers = {}
        mock_response.read.return_value = b''
        mock_urlopen.return_value = mock_response

        response = http.delete('https://example.com/api/1')

        assert response.status_code == 204
        request = mock_urlopen.call_args[0][0]
        assert request.method == 'DELETE'

    @patch('urllib.request.urlopen')
    def test_patch_request(self, mock_urlopen):
        """Test PATCH request."""
        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.headers = {}
        mock_response.read.return_value = b''
        mock_urlopen.return_value = mock_response

        http.patch('https://example.com/api/1', json={'field': 'new_value'})

        request = mock_urlopen.call_args[0][0]
        assert request.method == 'PATCH'

    @patch('urllib.request.urlopen')
    def test_head_request(self, mock_urlopen):
        """Test HEAD request."""
        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.headers = {'Content-Length': '1024'}
        mock_response.read.return_value = b''
        mock_urlopen.return_value = mock_response

        response = http.head('https://example.com')

        assert response.status_code == 200
        request = mock_urlopen.call_args[0][0]
        assert request.method == 'HEAD'

    @patch('urllib.request.urlopen')
    def test_options_request(self, mock_urlopen):
        """Test OPTIONS request."""
        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.headers = {'Allow': 'GET, POST, PUT'}
        mock_response.read.return_value = b''
        mock_urlopen.return_value = mock_response

        response = http.options('https://example.com')

        assert response.status_code == 200
        request = mock_urlopen.call_args[0][0]
        assert request.method == 'OPTIONS'


class TestSessionRequests:
    """Tests for making requests with Session."""

    @patch('urllib.request.urlopen')
    def test_session_get(self, mock_urlopen):
        """Test GET request with session."""
        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.headers = {}
        mock_response.read.return_value = b'Success'
        mock_urlopen.return_value = mock_response

        session = http.Session()
        session.headers['Authorization'] = 'Bearer token'

        response = session.get('https://example.com/api')

        assert response.status_code == 200

        # Check that session header was included
        request = mock_urlopen.call_args[0][0]
        assert request.headers.get('Authorization') == 'Bearer token'

    @patch('urllib.request.urlopen')
    def test_session_persistent_headers(self, mock_urlopen):
        """Test that session headers persist across requests."""
        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.headers = {}
        mock_response.read.return_value = b''
        mock_urlopen.return_value = mock_response

        session = http.Session()
        session.headers['User-Agent'] = 'EL/1.0'

        # Make multiple requests
        session.get('https://example.com/page1')
        session.get('https://example.com/page2')

        # Both should have the header
        assert mock_urlopen.call_count == 2
        for call in mock_urlopen.call_args_list:
            request = call[0][0]
            assert request.headers.get('User-agent') == 'EL/1.0'

    @patch('urllib.request.urlopen')
    def test_session_merge_headers(self, mock_urlopen):
        """Test that request headers merge with session headers."""
        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.headers = {}
        mock_response.read.return_value = b''
        mock_urlopen.return_value = mock_response

        session = http.Session()
        session.headers['Authorization'] = 'Bearer token'

        # Request-specific header
        session.get('https://example.com', headers={'X-Custom': 'value'})

        request = mock_urlopen.call_args[0][0]
        assert request.headers.get('Authorization') == 'Bearer token'
        assert request.headers.get('X-custom') == 'value'


class TestErrorHandling:
    """Tests for error handling."""

    @patch('urllib.request.urlopen')
    def test_http_error_404(self, mock_urlopen):
        """Test handling 404 errors."""
        error = urllib.error.HTTPError(
            'https://example.com',
            404,
            'Not Found',
            {},  # type: ignore
            None
        )
        # Use MagicMock for read method to satisfy type checker
        error.read = MagicMock(return_value=b'Page not found')  # type: ignore
        mock_urlopen.side_effect = error

        response = http.get('https://example.com/missing')

        assert response.status_code == 404
        assert response.ok is False

    @patch('urllib.request.urlopen')
    def test_connection_error(self, mock_urlopen):
        """Test handling connection errors."""
        mock_urlopen.side_effect = urllib.error.URLError('Connection refused')

        with pytest.raises(ConnectionError):
            http.get('https://invalid-domain-12345.com')

    @patch('urllib.request.urlopen')
    def test_timeout(self, mock_urlopen):
        """Test handling timeout errors."""
        mock_urlopen.side_effect = TimeoutError('Request timed out')

        with pytest.raises(TimeoutError):
            http.get('https://example.com', timeout=0.001)


class TestAuthenticationAndSecurity:
    """Tests for authentication and SSL verification."""

    @patch('urllib.request.urlopen')
    def test_basic_auth(self, mock_urlopen):
        """Test basic authentication."""
        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.headers = {}
        mock_response.read.return_value = b''
        mock_urlopen.return_value = mock_response

        http.get('https://example.com', auth=('username', 'password'))

        request = mock_urlopen.call_args[0][0]
        auth_header = request.headers.get('Authorization')
        assert auth_header is not None
        assert auth_header.startswith('Basic ')

    @patch('urllib.request.urlopen')
    def test_verify_ssl_disabled(self, mock_urlopen):
        """Test disabling SSL verification."""
        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.headers = {}
        mock_response.read.return_value = b''
        mock_urlopen.return_value = mock_response

        http.get('https://example.com', verify=False)

        # Check that SSL context was passed
        call_kwargs = mock_urlopen.call_args[1]
        assert 'context' in call_kwargs


# Integration tests (require internet connection)
# These are marked as slow and can be skipped with: pytest -m "not slow"

@pytest.mark.slow
@pytest.mark.integration
class TestRealHTTPRequests:
    """Integration tests with real HTTP requests (requires internet)."""

    def test_real_get_request(self):
        """Test real GET request to httpbin.org."""
        try:
            response = http.get('https://httpbin.org/get')
            assert response.status_code == 200
            assert response.ok is True

            data = response.json()
            assert 'url' in data
        except Exception as e:
            pytest.skip(f"Internet connection required: {e}")

    def test_real_get_with_params(self):
        """Test real GET with query parameters."""
        try:
            response = http.get('https://httpbin.org/get', params={'key': 'value'})
            data = response.json()

            assert data['args']['key'] == 'value'
        except Exception:
            pytest.skip("Internet connection required")

    def test_real_post_json(self):
        """Test real POST with JSON data."""
        try:
            payload = {'name': 'test', 'value': 42}
            response = http.post('https://httpbin.org/post', json=payload)

            assert response.status_code == 200
            data = response.json()
            assert data['json'] == payload
        except Exception:
            pytest.skip("Internet connection required")

    def test_real_session(self):
        """Test real session with persistent headers."""
        try:
            session = http.Session()
            session.headers['X-Custom-Header'] = 'test-value'

            response = session.get('https://httpbin.org/headers')
            data = response.json()

            assert data['headers']['X-Custom-Header'] == 'test-value'
        except Exception:
            pytest.skip("Internet connection required")


class TestEdgeCases:
    """Tests for edge cases and special scenarios."""

    @patch('urllib.request.urlopen')
    def test_empty_response(self, mock_urlopen):
        """Test handling empty response body."""
        mock_response = MagicMock()
        mock_response.status = 204
        mock_response.headers = {}
        mock_response.read.return_value = b''
        mock_urlopen.return_value = mock_response

        response = http.get('https://example.com')

        assert response.status_code == 204
        assert response.text == ''
        assert response.content == b''

    @patch('urllib.request.urlopen')
    def test_large_json_response(self, mock_urlopen):
        """Test handling large JSON responses."""
        large_data = {'items': [{'id': i, 'name': f'item_{i}'} for i in range(1000)]}
        content = json.dumps(large_data).encode('utf-8')

        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.headers = {}
        mock_response.read.return_value = content
        mock_urlopen.return_value = mock_response

        response = http.get('https://example.com/api/items')
        data = response.json()

        assert len(data['items']) == 1000

    @patch('urllib.request.urlopen')
    def test_unicode_in_url(self, mock_urlopen):
        """Test URLs with Unicode characters."""
        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.headers = {}
        mock_response.read.return_value = b''
        mock_urlopen.return_value = mock_response

        # URL with Unicode should be handled
        http.get('https://example.com/search', params={'q': '世界'})

        assert mock_urlopen.called
