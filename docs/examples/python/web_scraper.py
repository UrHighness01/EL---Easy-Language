"""
Web Scraper Example

Demonstrates using the http.el module for web scraping tasks.
This example shows how to:
- Fetch web pages
- Handle different HTTP status codes
- Extract data from HTML (basic text extraction)
- Save results using fs.el
- Implement retry logic
- Handle timeouts

Usage:
    python web_scraper.py
"""

import time
from el.stdlib.http import http
from el.stdlib.fs import fs


def fetch_page(url, timeout=10, retries=3):
    """
    Fetch a web page with retry logic.

    Args:
        url: URL to fetch
        timeout: Request timeout in seconds
        retries: Number of retry attempts

    Returns:
        Response object or None if all retries failed
    """
    for attempt in range(retries):
        try:
            print(f"  Fetching {url} (attempt {attempt + 1}/{retries})...")

            response = http.get(url,
                timeout=timeout,
                headers={
                    'User-Agent': 'Mozilla/5.0 (EL Web Scraper/1.0)',
                    'Accept': 'text/html,application/xhtml+xml'
                }
            )

            if response.ok:
                print(f"  ✓ Success! Status: {response.status_code}")
                return response
            else:
                print(f"  ✗ Failed with status: {response.status_code}")

                # Don't retry on client errors (4xx)
                if 400 <= response.status_code < 500:
                    return response

        except TimeoutError:
            print(f"  ✗ Timeout on attempt {attempt + 1}")
        except ConnectionError as e:
            print(f"  ✗ Connection error on attempt {attempt + 1}: {e}")
        except Exception as e:
            print(f"  ✗ Error on attempt {attempt + 1}: {e}")

        # Wait before retrying (exponential backoff)
        if attempt < retries - 1:
            wait_time = 2 ** attempt  # 1s, 2s, 4s
            print(f"  Waiting {wait_time}s before retry...")
            time.sleep(wait_time)

    return None


def extract_title(html):
    """
    Extract title from HTML (basic text extraction).

    Note: For real-world scraping, you'd want to use a proper HTML parser
    like BeautifulSoup or lxml. This is a simple demonstration.
    """
    try:
        # Find <title> tag
        start = html.find('<title>')
        if start == -1:
            start = html.find('<title ')

        if start != -1:
            end = html.find('</title>', start)
            if end != -1:
                # Extract content between tags
                title_start = html.find('>', start) + 1
                title = html[title_start:end].strip()
                return title
    except Exception:
        pass

    return "No title found"


def extract_meta_description(html):
    """Extract meta description from HTML."""
    try:
        # Look for meta description tag
        desc_pos = html.lower().find('name="description"')
        if desc_pos == -1:
            desc_pos = html.lower().find("name='description'")

        if desc_pos != -1:
            # Find content attribute
            content_pos = html.lower().find('content=', desc_pos)
            if content_pos != -1:
                # Extract content value
                quote_start = html.find('"', content_pos)
                if quote_start != -1:
                    quote_end = html.find('"', quote_start + 1)
                    if quote_end != -1:
                        return html[quote_start + 1:quote_end]
    except Exception:
        pass

    return "No description found"


def count_links(html):
    """Count number of links in HTML."""
    try:
        return html.lower().count('<a href=')
    except Exception:
        return 0


def scrape_website(url):
    """
    Scrape a website and extract basic information.

    Returns:
        Dictionary with extracted data or None on failure
    """
    print(f"\nScraping: {url}")
    print("-" * 60)

    response = fetch_page(url)

    if not response:
        print("  Failed to fetch page after all retries")
        return None

    if not response.ok:
        print(f"  Page returned error status: {response.status_code}")
        return None

    # Get HTML content
    html = response.text

    # Extract information
    title = extract_title(html)
    description = extract_meta_description(html)
    link_count = count_links(html)
    content_length = len(html)

    # Get headers
    content_type = response.headers.get('Content-Type', 'Unknown')
    server = response.headers.get('Server', 'Unknown')

    return {
        'url': url,
        'title': title,
        'description': description,
        'link_count': link_count,
        'content_length': content_length,
        'content_type': content_type,
        'server': server,
        'status_code': response.status_code
    }


def display_results(data):
    """Display scraping results in a formatted way."""
    if not data:
        return

    print("\n📊 Scraping Results:")
    print("=" * 60)
    print(f"URL: {data['url']}")
    print(f"Status: {data['status_code']}")
    print(f"\nTitle: {data['title']}")
    print(f"Description: {data['description']}")
    print(f"\nStatistics:")
    print(f"  - Links found: {data['link_count']}")
    print(f"  - Content length: {data['content_length']:,} bytes")
    print(f"  - Content type: {data['content_type']}")
    print(f"  - Server: {data['server']}")


def save_results(data, filename='scraping_results.txt'):
    """Save scraping results to a file using fs.el."""
    if not data:
        return

    # Create output directory if it doesn't exist
    output_dir = 'output'
    if not fs.exists(output_dir):
        fs.mkdir(output_dir)

    # Build file path
    filepath = fs.join(output_dir, filename)

    # Format results as text
    content = f"""Web Scraping Results
{'=' * 60}

URL: {data['url']}
Status Code: {data['status_code']}
Title: {data['title']}
Description: {data['description']}

Statistics:
- Links found: {data['link_count']}
- Content length: {data['content_length']:,} bytes
- Content type: {data['content_type']}
- Server: {data['server']}

Scraped at: {time.strftime('%Y-%m-%d %H:%M:%S')}
"""

    # Save to file
    fs.write(filepath, content)
    print(f"\n💾 Results saved to: {filepath}")


def check_website_status(urls):
    """Check the status of multiple websites."""
    print("\n🔍 Website Status Check")
    print("=" * 60)

    results = []

    for url in urls:
        try:
            response = http.head(url, timeout=5, headers={
                'User-Agent': 'EL Status Checker/1.0'
            })

            status = "✓ Online" if response.ok else f"✗ Error ({response.status_code})"
            results.append({
                'url': url,
                'status': status,
                'status_code': response.status_code
            })

            print(f"{status:15} {url}")

        except Exception as e:
            results.append({
                'url': url,
                'status': f"✗ Failed: {str(e)[:30]}",
                'status_code': None
            })
            print(f"✗ Failed      {url}")

    return results


def download_file(url, output_filename=None):
    """Download a file from a URL."""
    if not output_filename:
        output_filename = url.split('/')[-1] or 'download.html'

    print(f"\n📥 Downloading: {url}")

    try:
        response = http.get(url, timeout=30)

        if response.ok:
            # Create output directory
            output_dir = 'downloads'
            if not fs.exists(output_dir):
                fs.mkdir(output_dir)

            filepath = fs.join(output_dir, output_filename)

            # Save content
            fs.write_bytes(filepath, response.content)

            size_kb = len(response.content) / 1024
            print(f"✓ Downloaded {size_kb:.1f} KB to: {filepath}")
            return filepath
        else:
            print(f"✗ Download failed: HTTP {response.status_code}")
            return None

    except Exception as e:
        print(f"✗ Download error: {e}")
        return None


def main():
    """Main entry point."""
    print("=" * 60)
    print("EL Web Scraper Demo")
    print("=" * 60)

    # Example 1: Scrape a single website
    data = scrape_website('https://httpbin.org/html')
    display_results(data)

    if data:
        save_results(data)

    # Example 2: Check status of multiple websites
    websites = [
        'https://httpbin.org',
        'https://example.com',
        'https://github.com',
        'https://www.python.org'
    ]

    check_website_status(websites)

    # Example 3: Download a file
    print("\n" + "=" * 60)
    download_file('https://httpbin.org/html', 'sample.html')

    # Example 4: Make a POST request (to httpbin echo service)
    print("\n" + "=" * 60)
    print("📤 Testing POST request")
    print("-" * 60)

    post_data = {
        'name': 'EL Language',
        'version': '1.0',
        'feature': 'HTTP client'
    }

    response = http.post('https://httpbin.org/post', json=post_data)

    if response.ok:
        result = response.json()
        print("✓ POST request successful!")
        print(f"  Sent data: {post_data}")
        print(f"  Echo response: {result.get('json', {})}")

    print("\n" + "=" * 60)
    print("Done!")


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nAborted by user")
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
