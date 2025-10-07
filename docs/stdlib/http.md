# HTTP Module Documentation (http.el)

Complete API reference and usage guide for EL's HTTP client module.

## Table of Contents

- [Overview](#overview)
- [Quick Start](#quick-start)
- [Core Classes](#core-classes)
  - [Response](#response-class)
  - [Session](#session-class)
  - [HTTPModule](#httpmodule-class)
- [HTTP Methods](#http-methods)
- [Request Options](#request-options)
- [Examples](#examples)
- [Error Handling](#error-handling)
- [Best Practices](#best-practices)

## Overview

The `http` module provides a simple, user-friendly HTTP client for making web requests. It's built on Python's standard library (`urllib`) and requires no external dependencies.

**Key Features:**
- All standard HTTP methods (GET, POST, PUT, DELETE, PATCH, HEAD, OPTIONS)
- JSON encoding and decoding
- Persistent sessions with headers and cookies
- SSL/TLS support with configurable verification
- Basic authentication
- Timeout handling
- Query parameters and form data
- Clean, Pythonic API similar to popular libraries

## Quick Start

```python
from el.stdlib.http import http

# Simple GET request
response = http.get('https://api.example.com/data')
print(response.status_code)  # 200
print(response.text)         # Response body as text

# POST with JSON
response = http.post('https://api.example.com/users',
    json={'name': 'Alice', 'email': 'alice@example.com'}
)

# Check if successful
if response.ok:
    data = response.json()
    print(f"Created user: {data['id']}")
```

## Core Classes

### Response Class

Represents an HTTP response.

#### Properties

##### `status_code: int`
The HTTP status code (200, 404, 500, etc.)

```python
response = http.get('https://example.com')
print(response.status_code)  # 200
```

##### `headers: Dict[str, str]`
Response headers as a dictionary

```python
content_type = response.headers.get('Content-Type')
server = response.headers.get('Server')
```

##### `content: bytes`
Raw response body as bytes

```python
image_data = response.content
# Save to file
with open('image.png', 'wb') as f:
    f.write(response.content)
```

##### `url: str`
The URL that was requested

```python
print(response.url)  # 'https://example.com/page'
```

##### `ok: bool` (property)
`True` if status code is between 200-399, `False` otherwise

```python
if response.ok:
    print("Success!")
else:
    print(f"Error: {response.status_code}")
```

##### `text: str` (property)
Response body as text (decoded from bytes)

Automatically detects encoding from `Content-Type` header, falls back to UTF-8.

```python
html = response.text
print(html[:100])  # First 100 characters
```

#### Methods

##### `json() -> Any`
Parse response body as JSON

```python
response = http.get('https://api.example.com/users/1')
user = response.json()
print(user['name'])
```

**Raises:** `json.JSONDecodeError` if response is not valid JSON

##### `raise_for_status()`
Raise an exception if the response status is an error (4xx or 5xx)

```python
response = http.get('https://example.com/missing')
try:
    response.raise_for_status()
except urllib.error.HTTPError as e:
    print(f"HTTP error: {e.code}")
```

##### `__repr__() -> str`
String representation of the response

```python
print(response)  # <Response [200]>
```

### Session Class

A session provides persistent settings across multiple requests.

#### Creating a Session

```python
session = http.Session()

# Or using context manager
with http.Session() as session:
    response = session.get('https://example.com')
```

#### Properties

##### `headers: Dict[str, str]`
Persistent headers sent with every request

```python
session = http.Session()
session.headers['Authorization'] = 'Bearer token123'
session.headers['User-Agent'] = 'MyApp/1.0'

# All requests will include these headers
response1 = session.get('https://api.example.com/endpoint1')
response2 = session.get('https://api.example.com/endpoint2')
```

##### `cookies: Dict[str, str]`
Persistent cookies (currently not automatically managed)

```python
session.cookies['session_id'] = 'abc123'
```

##### `timeout: Optional[float]`
Default timeout for all requests in seconds

```python
session.timeout = 30.0
```

##### `verify_ssl: bool`
Whether to verify SSL certificates (default: `True`)

```python
session.verify_ssl = False  # Disable SSL verification (not recommended)
```

#### Methods

All HTTP methods available: `get`, `post`, `put`, `delete`, `patch`, `head`, `options`

See [HTTP Methods](#http-methods) section for details.

##### `request(method, url, **kwargs) -> Response`
Make a request with the given HTTP method

```python
response = session.request('GET', 'https://example.com')
```

### HTTPModule Class

The main module providing static methods for making HTTP requests.

Access via `http` import:

```python
from el.stdlib.http import http

# http.get, http.post, etc.
```

## HTTP Methods

All HTTP methods follow the same pattern:

```python
response = http.METHOD(url, **options)
```

### GET

Retrieve data from a server

```python
# Simple GET
response = http.get('https://api.example.com/users')

# With query parameters
response = http.get('https://api.example.com/search', 
    params={'q': 'python', 'limit': 10}
)
# URL becomes: https://api.example.com/search?q=python&limit=10
```

### POST

Send data to create a resource

```python
# JSON data
response = http.post('https://api.example.com/users',
    json={'name': 'Alice', 'email': 'alice@example.com'}
)

# Form data
response = http.post('https://api.example.com/login',
    data={'username': 'user', 'password': 'pass'}
)
```

### PUT

Update an existing resource

```python
response = http.put('https://api.example.com/users/123',
    json={'name': 'Alice Updated', 'email': 'alice@newmail.com'}
)
```

### PATCH

Partially update a resource

```python
response = http.patch('https://api.example.com/users/123',
    json={'email': 'alice@newmail.com'}  # Only update email
)
```

### DELETE

Remove a resource

```python
response = http.delete('https://api.example.com/users/123')
```

### HEAD

Retrieve headers only (no body)

Useful for checking if a resource exists or getting metadata

```python
response = http.head('https://example.com/large-file.zip')
file_size = response.headers.get('Content-Length')
print(f"File size: {file_size} bytes")
```

### OPTIONS

Check what methods are supported

```python
response = http.options('https://api.example.com/users')
allowed = response.headers.get('Allow')
print(f"Allowed methods: {allowed}")
```

## Request Options

All HTTP methods accept the following keyword arguments:

### `params: Dict[str, str]`
URL query parameters

```python
http.get('https://api.example.com/search', 
    params={'q': 'search term', 'page': '1', 'limit': '20'}
)
# URL: https://api.example.com/search?q=search+term&page=1&limit=20
```

### `headers: Dict[str, str]`
Custom request headers

```python
http.get('https://api.example.com/data',
    headers={
        'User-Agent': 'MyApp/1.0',
        'Accept': 'application/json',
        'Authorization': 'Bearer token123'
    }
)
```

### `data: Union[Dict, str, bytes]`
Request body data

**Dictionary:** URL-encoded form data

```python
http.post('https://api.example.com/login',
    data={'username': 'user', 'password': 'pass'}
)
# Content-Type: application/x-www-form-urlencoded
# Body: username=user&password=pass
```

**String or bytes:** Raw data

```python
http.post('https://api.example.com/upload',
    data='raw string data',
    headers={'Content-Type': 'text/plain'}
)
```

### `json: Any`
JSON data (automatically serialized)

```python
http.post('https://api.example.com/users',
    json={'name': 'Alice', 'age': 30, 'active': True}
)
# Content-Type: application/json (set automatically)
# Body: {"name": "Alice", "age": 30, "active": true}
```

**Note:** Don't use both `data` and `json` in the same request. `json` takes precedence.

### `timeout: float`
Request timeout in seconds

```python
# 5 second timeout
http.get('https://slow-api.example.com', timeout=5.0)
```

**Raises:** `TimeoutError` if request takes longer than timeout

### `auth: Tuple[str, str]`
Basic authentication (username, password)

```python
http.get('https://api.example.com/protected',
    auth=('username', 'password')
)
# Adds header: Authorization: Basic <base64-encoded-credentials>
```

### `verify: bool`
SSL certificate verification (default: `True`)

```python
# Disable SSL verification (not recommended for production!)
http.get('https://self-signed.example.com', verify=False)
```

**Warning:** Disabling SSL verification makes your application vulnerable to man-in-the-middle attacks.

### `cookies: Dict[str, str]`
Cookies to send with request

```python
http.get('https://example.com',
    cookies={'session_id': 'abc123', 'preferences': 'dark_mode'}
)
```

## Examples

### Example 1: REST API Client

```python
from el.stdlib.http import http

class UserAPI:
    def __init__(self, base_url, api_key):
        self.base_url = base_url
        self.session = http.Session()
        self.session.headers['Authorization'] = f'Bearer {api_key}'
        self.session.headers['Accept'] = 'application/json'
    
    def get_user(self, user_id):
        """Get user by ID"""
        response = self.session.get(f'{self.base_url}/users/{user_id}')
        response.raise_for_status()
        return response.json()
    
    def create_user(self, name, email):
        """Create a new user"""
        response = self.session.post(f'{self.base_url}/users',
            json={'name': name, 'email': email}
        )
        response.raise_for_status()
        return response.json()
    
    def update_user(self, user_id, **updates):
        """Update user fields"""
        response = self.session.patch(f'{self.base_url}/users/{user_id}',
            json=updates
        )
        response.raise_for_status()
        return response.json()
    
    def delete_user(self, user_id):
        """Delete a user"""
        response = self.session.delete(f'{self.base_url}/users/{user_id}')
        response.raise_for_status()
        return response.status_code == 204

# Usage
api = UserAPI('https://api.example.com', 'your-api-key')
user = api.get_user(123)
print(f"User: {user['name']}")
```

### Example 2: File Upload

```python
# Read file content
with open('document.pdf', 'rb') as f:
    file_content = f.read()

# Upload
response = http.post('https://api.example.com/upload',
    data=file_content,
    headers={'Content-Type': 'application/pdf'}
)

if response.ok:
    result = response.json()
    print(f"File uploaded: {result['file_id']}")
```

### Example 3: Download File

```python
# Download an image
response = http.get('https://example.com/image.png')

if response.ok:
    # Save to file
    with open('downloaded_image.png', 'wb') as f:
        f.write(response.content)
    print("Image downloaded successfully")
```

### Example 4: Pagination

```python
def fetch_all_pages(base_url):
    """Fetch all pages of results"""
    all_items = []
    page = 1
    
    while True:
        response = http.get(base_url, params={'page': page, 'per_page': 100})
        
        if not response.ok:
            break
        
        data = response.json()
        items = data.get('items', [])
        
        if not items:
            break  # No more items
        
        all_items.extend(items)
        page += 1
        
        # Check if there's a next page
        if not data.get('has_more', False):
            break
    
    return all_items

# Usage
all_users = fetch_all_pages('https://api.example.com/users')
print(f"Fetched {len(all_users)} users total")
```

### Example 5: Retry Logic

```python
import time

def fetch_with_retry(url, max_retries=3):
    """Fetch URL with exponential backoff retry"""
    for attempt in range(max_retries):
        try:
            response = http.get(url, timeout=10)
            
            if response.ok:
                return response
            
            # Don't retry client errors
            if 400 <= response.status_code < 500:
                return response
                
        except (TimeoutError, ConnectionError) as e:
            if attempt == max_retries - 1:
                raise  # Last attempt, re-raise
            
            # Wait before retry (exponential backoff)
            wait_time = 2 ** attempt
            print(f"Attempt {attempt + 1} failed, retrying in {wait_time}s...")
            time.sleep(wait_time)
    
    return None

# Usage
response = fetch_with_retry('https://unreliable-api.example.com/data')
if response and response.ok:
    print("Success!")
```

### Example 6: OAuth-like Authentication

```python
def get_access_token(client_id, client_secret):
    """Get OAuth access token"""
    response = http.post('https://auth.example.com/token',
        data={
            'grant_type': 'client_credentials',
            'client_id': client_id,
            'client_secret': client_secret
        }
    )
    
    if response.ok:
        data = response.json()
        return data['access_token']
    else:
        raise Exception(f"Auth failed: {response.status_code}")

def make_authenticated_request(url, access_token):
    """Make request with bearer token"""
    response = http.get(url,
        headers={'Authorization': f'Bearer {access_token}'}
    )
    return response.json()

# Usage
token = get_access_token('my-client-id', 'my-secret')
data = make_authenticated_request('https://api.example.com/data', token)
```

### Example 7: GraphQL Query

```python
def graphql_query(endpoint, query, variables=None):
    """Execute a GraphQL query"""
    response = http.post(endpoint,
        json={
            'query': query,
            'variables': variables or {}
        },
        headers={'Content-Type': 'application/json'}
    )
    
    if response.ok:
        result = response.json()
        if 'errors' in result:
            raise Exception(f"GraphQL errors: {result['errors']}")
        return result['data']
    else:
        raise Exception(f"HTTP error: {response.status_code}")

# Usage
query = """
query GetUser($id: ID!) {
    user(id: $id) {
        name
        email
        posts {
            title
        }
    }
}
"""

data = graphql_query('https://api.example.com/graphql',
    query=query,
    variables={'id': '123'}
)
print(f"User: {data['user']['name']}")
```

## Error Handling

### HTTP Errors (4xx, 5xx)

HTTP errors don't raise exceptions by default - they return a `Response` object with an error status code.

```python
response = http.get('https://api.example.com/missing')

if response.ok:
    print("Success!")
else:
    print(f"Error: {response.status_code}")
    # Access error details
    error_body = response.text
```

**To raise exceptions on HTTP errors:**

```python
response = http.get('https://api.example.com/missing')
try:
    response.raise_for_status()
except urllib.error.HTTPError as e:
    print(f"HTTP error {e.code}: {e.reason}")
```

### Connection Errors

```python
try:
    response = http.get('https://nonexistent-domain-12345.com')
except ConnectionError as e:
    print(f"Connection failed: {e}")
```

### Timeout Errors

```python
try:
    response = http.get('https://slow-server.com', timeout=5.0)
except TimeoutError:
    print("Request timed out after 5 seconds")
```

### Complete Error Handling Example

```python
from urllib.error import HTTPError

def safe_request(url):
    """Make request with complete error handling"""
    try:
        response = http.get(url, timeout=10)
        
        # Check status
        if response.ok:
            return response.json()
        elif response.status_code == 404:
            print("Resource not found")
            return None
        elif response.status_code == 429:
            print("Rate limit exceeded")
            return None
        else:
            print(f"HTTP error: {response.status_code}")
            return None
            
    except TimeoutError:
        print("Request timed out")
        return None
    except ConnectionError as e:
        print(f"Connection error: {e}")
        return None
    except Exception as e:
        print(f"Unexpected error: {e}")
        return None
```

## Best Practices

### 1. Use Sessions for Multiple Requests

When making multiple requests to the same API, use a `Session` to avoid repeating headers and improve connection pooling:

```python
# ❌ Bad: Repeating headers
for i in range(10):
    http.get(f'https://api.example.com/item/{i}',
        headers={'Authorization': 'Bearer token'}
    )

# ✅ Good: Use session
session = http.Session()
session.headers['Authorization'] = 'Bearer token'

for i in range(10):
    session.get(f'https://api.example.com/item/{i}')
```

### 2. Set Appropriate Timeouts

Always set timeouts to prevent hanging requests:

```python
# ❌ Bad: No timeout (could hang forever)
http.get('https://api.example.com/data')

# ✅ Good: With timeout
http.get('https://api.example.com/data', timeout=10.0)
```

### 3. Handle Errors Gracefully

Don't assume requests will always succeed:

```python
# ❌ Bad: No error handling
response = http.get('https://api.example.com/data')
data = response.json()  # Could fail!

# ✅ Good: Check response
response = http.get('https://api.example.com/data')
if response.ok:
    try:
        data = response.json()
    except json.JSONDecodeError:
        print("Invalid JSON response")
else:
    print(f"Request failed: {response.status_code}")
```

### 4. Use Proper User-Agent Headers

Many APIs require or recommend setting a User-Agent:

```python
http.get('https://api.example.com/data',
    headers={'User-Agent': 'MyApp/1.0 (contact@example.com)'}
)
```

### 5. Respect Rate Limits

Implement backoff strategies for rate-limited APIs:

```python
import time

def api_request_with_rate_limit(url):
    response = http.get(url)
    
    if response.status_code == 429:  # Too Many Requests
        retry_after = int(response.headers.get('Retry-After', 60))
        print(f"Rate limited. Waiting {retry_after}s...")
        time.sleep(retry_after)
        return api_request_with_rate_limit(url)  # Retry
    
    return response
```

### 6. Close Sessions

Use context managers to ensure proper cleanup:

```python
# ✅ Good: Automatic cleanup
with http.Session() as session:
    session.headers['Authorization'] = 'Bearer token'
    response = session.get('https://api.example.com/data')
    # Session automatically closed
```

### 7. Validate SSL Certificates

Only disable SSL verification for testing, never in production:

```python
# ❌ Bad: Disabled in production
http.get('https://api.example.com', verify=False)

# ✅ Good: Only for development/testing
import os
verify_ssl = os.getenv('ENV') != 'development'
http.get('https://api.example.com', verify=verify_ssl)
```

### 8. Use JSON for APIs

For JSON APIs, use the `json` parameter instead of manually encoding:

```python
# ❌ Bad: Manual encoding
import json
data = json.dumps({'name': 'Alice'})
http.post('https://api.example.com/users',
    data=data,
    headers={'Content-Type': 'application/json'}
)

# ✅ Good: Use json parameter
http.post('https://api.example.com/users',
    json={'name': 'Alice'}
)
```

## Comparison with Popular Libraries

### vs. `requests` library

The EL HTTP module API is similar to the popular `requests` library:

```python
# requests library
import requests
response = requests.get('https://api.example.com/data')

# EL http module
from el.stdlib.http import http
response = http.get('https://api.example.com/data')
```

**Key differences:**
- EL uses Python's built-in `urllib` (no external dependencies)
- `requests` has more features (sessions with cookie persistence, file uploads, etc.)
- EL is simpler and lightweight

### Migration from `requests`

Most simple `requests` code works with minimal changes:

```python
# requests
import requests
response = requests.get('https://api.example.com', params={'q': 'search'})
data = response.json()

# EL http
from el.stdlib.http import http
response = http.get('https://api.example.com', params={'q': 'search'})
data = response.json()
```

## Limitations

Current limitations to be aware of:

1. **No automatic cookie management:** Sessions don't automatically store cookies from responses
2. **No file upload helpers:** Must manually encode multipart/form-data
3. **No connection pooling:** Each request creates a new connection
4. **Basic SSL handling:** No client certificates or custom SSL contexts
5. **No streaming:** Large responses are loaded entirely into memory
6. **No async support:** All requests are synchronous

For advanced features, consider using the `requests` or `httpx` libraries.

---

**Last Updated:** 2025-01-06
**Version:** 1.0
**Part of:** EL Standard Library
