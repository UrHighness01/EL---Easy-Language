# web_scraper.el — A simple web scraper written entirely in EL
# Demonstrates: urllib, argparse, json, sys, re/regex, csv
#
# Fetches a URL and extracts structured data.
# Usage:
#   el web_scraper.el --url https://example.com --output results.json
#   el web_scraper.el --url https://example.com --links-only
#   el web_scraper.el --url https://example.com --format csv

import urllib
import argparse
import json
import sys
import regex

# ---------------------------------------------------------------------------
# HTML parsing helpers (pure EL, no BeautifulSoup needed for basic tasks)
# ---------------------------------------------------------------------------

def extract_between(text, start_tag, end_tag):
    # Find text between two delimiters
    results = []
    pos = 0
    text_len = len(text)
    start_len = len(start_tag)
    end_len = len(end_tag)
    while pos < text_len:
        start_pos = -1
        i = pos
        while i <= text_len - start_len:
            if text[i:i+start_len] == start_tag:
                start_pos = i + start_len
                break
            i = i + 1
        if start_pos < 0:
            break
        end_pos = -1
        j = start_pos
        while j <= text_len - end_len:
            if text[j:j+end_len] == end_tag:
                end_pos = j
                break
            j = j + 1
        if end_pos < 0:
            break
        results = results + [text[start_pos:end_pos]]
        pos = end_pos + end_len
    return results

def strip_tags(html):
    # Remove HTML tags from text
    result = regex.sub("<[^>]+>", "", html)
    return result

def extract_links(html, base_url):
    # Extract href attributes from anchor tags
    links = []
    hrefs = regex.findall("href=[\"']([^\"']+)[\"']", html)
    for href in hrefs:
        if href[0:4] == "http":
            links = links + [href]
        elif href[0] == "/":
            # Absolute path — construct full URL
            parts = urllib.urlparse(base_url)
            scheme = parts["scheme"]
            host = parts["hostname"]
            full = scheme + "://" + host + href
            links = links + [full]
    return links

def extract_title(html):
    titles = extract_between(html, "<title>", "</title>")
    if len(titles) > 0:
        return strip_tags(titles[0]).strip()
    return ""

def extract_headings(html):
    headings = []
    for tag in ["h1", "h2", "h3"]:
        found = extract_between(html, "<" + tag + ">", "</" + tag + ">")
        for h in found:
            headings = headings + [{"level": tag, "text": strip_tags(h).strip()}]
    return headings

def extract_paragraphs(html):
    paras = extract_between(html, "<p>", "</p>")
    result = []
    for p in paras:
        text = strip_tags(p).strip()
        if len(text) > 0:
            result = result + [text]
    return result

def extract_meta_description(html):
    # Look for <meta name="description" content="...">
    metas = regex.findall("content=[\"']([^\"']{10,500})[\"']", html)
    if len(metas) > 0:
        return metas[0]
    return ""

def count_words(text):
    words = text.split(" ")
    count = 0
    for w in words:
        if len(w) > 0:
            count = count + 1
    return count

# ---------------------------------------------------------------------------
# Output formatters
# ---------------------------------------------------------------------------

def output_json(data):
    print(json.dumps(data, indent=2))

def output_links_only(links):
    for link in links:
        print(link)

def output_headings(headings):
    for h in headings:
        indent = "  "
        if h["level"] == "h1":
            indent = ""
        elif h["level"] == "h3":
            indent = "    "
        print(indent + "[" + h["level"].upper() + "] " + h["text"])

def output_text(title, paragraphs):
    print("=== " + title + " ===")
    for p in paragraphs:
        print(p)
        print("")

# ---------------------------------------------------------------------------
# Main scraper logic
# ---------------------------------------------------------------------------

def scrape(url, follow_links, max_links, timeout):
    response = urllib.get(url, timeout=timeout)
    status = response["status"]
    if status != 200:
        print("Error: HTTP " + str(status) + " for " + url)
        return null

    html = response["body"]
    title = extract_title(html)
    links = extract_links(html, url)
    headings = extract_headings(html)
    paragraphs = extract_paragraphs(html)
    description = extract_meta_description(html)

    all_text = title
    for p in paragraphs:
        all_text = all_text + " " + p

    word_count = count_words(all_text)

    result = {
        "url": url,
        "status": status,
        "title": title,
        "description": description,
        "word_count": word_count,
        "link_count": len(links),
        "headings": headings,
        "links": links,
        "paragraphs": paragraphs
    }

    if follow_links and len(links) > 0:
        limit = max_links
        if len(links) < limit:
            limit = len(links)
        sub_results = []
        i = 0
        while i < limit:
            link = links[i]
            sub_resp = urllib.get(link, timeout=timeout)
            if sub_resp["status"] == 200:
                sub_title = extract_title(sub_resp["body"])
                sub_links = extract_links(sub_resp["body"], link)
                sub_results = sub_results + [{
                    "url": link,
                    "title": sub_title,
                    "link_count": len(sub_links)
                }]
            i = i + 1
        result["followed_links"] = sub_results

    return result

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser("scraper", "EL Web Scraper")
    argparse.add_argument(parser, "--url", required=true, help="URL to scrape")
    argparse.add_argument(parser, "--output", help="Output file (default: stdout)")
    argparse.add_argument(parser, "--timeout", type="int", default=30, help="HTTP timeout seconds")
    argparse.add_argument(parser, "--max-links", type="int", default=5, help="Max links to follow")
    argparse.add_flag(parser, "--links-only", help="Print only links")
    argparse.add_flag(parser, "--headings-only", help="Print only headings")
    argparse.add_flag(parser, "--text-only", help="Print only text content")
    argparse.add_flag(parser, "--follow-links", help="Follow and summarize top links")

    args = argparse.parse_args(parser)
    url = argparse.get(args, "url")
    timeout = argparse.get(args, "timeout", 30)
    max_links = argparse.get(args, "max_links", 5)
    follow = argparse.get(args, "follow_links", false)

    result = scrape(url, follow, max_links, timeout)
    if result == null:
        return

    if argparse.get(args, "links_only", false):
        output_links_only(result["links"])
    elif argparse.get(args, "headings_only", false):
        output_headings(result["headings"])
    elif argparse.get(args, "text_only", false):
        output_text(result["title"], result["paragraphs"])
    else:
        output_json(result)

main()
