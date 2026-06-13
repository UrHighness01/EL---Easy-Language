# http_server.el — A simple HTTP server written entirely in EL
# Demonstrates: socket, json, os, sys, argparse, regex
#
# Usage:
#   el http_server.el --port 8080 --host 0.0.0.0
#   el http_server.el --port 8080 --static ./public

import socket
import json
import os
import sys
import argparse
import regex

# ---------------------------------------------------------------------------
# HTTP parsing helpers
# ---------------------------------------------------------------------------

def parse_request_line(line):
    parts = line.split(" ")
    if len(parts) < 2:
        return {"method": "GET", "path": "/", "version": "HTTP/1.1"}
    method = parts[0]
    path = parts[1]
    version = "HTTP/1.1"
    if len(parts) > 2:
        version = parts[2]
    return {"method": method, "path": path, "version": version}

def parse_headers(lines):
    headers = {}
    for line in lines:
        if ":" in line:
            idx = line.find(":")
            key = line[0:idx].strip().lower()
            value = line[idx+1:].strip()
            headers[key] = value
    return headers

def parse_http_request(raw):
    # Split headers from body
    header_end = raw.find("\r\n\r\n")
    if header_end < 0:
        header_end = raw.find("\n\n")
        if header_end < 0:
            return null
        header_part = raw[0:header_end]
        body = raw[header_end+2:]
    else:
        header_part = raw[0:header_end]
        body = raw[header_end+4:]

    header_lines = header_part.split("\r\n")
    if len(header_lines) == 0:
        header_lines = header_part.split("\n")

    request_line = parse_request_line(header_lines[0])
    headers = parse_headers(header_lines[1:])

    return {
        "method": request_line["method"],
        "path": request_line["path"],
        "version": request_line["version"],
        "headers": headers,
        "body": body
    }

def parse_query_string(path):
    # Split path into path and query string
    if "?" not in path:
        return {"path": path, "params": {}}
    idx = path.find("?")
    clean_path = path[0:idx]
    qs = path[idx+1:]
    params = {}
    pairs = qs.split("&")
    for pair in pairs:
        if "=" in pair:
            eq_idx = pair.find("=")
            k = pair[0:eq_idx]
            v = pair[eq_idx+1:]
            params[k] = v
        else:
            params[pair] = ""
    return {"path": clean_path, "params": params}

# ---------------------------------------------------------------------------
# HTTP response builders
# ---------------------------------------------------------------------------

def response_200(body, content_type):
    headers = "HTTP/1.1 200 OK\r\n"
    headers = headers + "Content-Type: " + content_type + "\r\n"
    headers = headers + "Content-Length: " + str(len(body)) + "\r\n"
    headers = headers + "Connection: close\r\n"
    headers = headers + "\r\n"
    return headers + body

def response_404(path):
    body = "<h1>404 Not Found</h1><p>Path not found: " + path + "</p>"
    headers = "HTTP/1.1 404 Not Found\r\n"
    headers = headers + "Content-Type: text/html\r\n"
    headers = headers + "Content-Length: " + str(len(body)) + "\r\n"
    headers = headers + "Connection: close\r\n"
    headers = headers + "\r\n"
    return headers + body

def response_405(method):
    body = "<h1>405 Method Not Allowed</h1><p>Method: " + method + "</p>"
    headers = "HTTP/1.1 405 Method Not Allowed\r\n"
    headers = headers + "Content-Type: text/html\r\n"
    headers = headers + "Content-Length: " + str(len(body)) + "\r\n"
    headers = headers + "Connection: close\r\n"
    headers = headers + "\r\n"
    return headers + body

def response_json(data, status):
    body = json.dumps(data)
    headers = status + "\r\n"
    headers = headers + "Content-Type: application/json\r\n"
    headers = headers + "Content-Length: " + str(len(body)) + "\r\n"
    headers = headers + "Connection: close\r\n"
    headers = headers + "\r\n"
    return headers + body

# ---------------------------------------------------------------------------
# Built-in route handlers
# ---------------------------------------------------------------------------

def handle_health(request):
    return response_json({"status": "ok", "message": "EL HTTP server running"}, "HTTP/1.1 200 OK")

def handle_echo(request):
    data = {
        "method": request["method"],
        "path": request["path"],
        "headers": request["headers"],
        "body": request["body"]
    }
    return response_json(data, "HTTP/1.1 200 OK")

def handle_home(request):
    html = "<!DOCTYPE html><html><body>"
    html = html + "<h1>EL HTTP Server</h1>"
    html = html + "<p>A simple web server written entirely in EL.</p>"
    html = html + "<ul>"
    html = html + "<li><a href='/health'>/health</a> — Health check</li>"
    html = html + "<li><a href='/echo'>/echo</a> — Echo request details</li>"
    html = html + "<li><a href='/api/greet?name=World'>/api/greet</a> — Greeting API</li>"
    html = html + "</ul></body></html>"
    return response_200(html, "text/html")

def handle_greet(request):
    parsed = parse_query_string(request["path"])
    name = parsed["params"].get("name", "World")
    return response_json({"greeting": "Hello, " + name + "!", "from": "EL"}, "HTTP/1.1 200 OK")

def handle_static(request, static_dir):
    path = request["path"]
    if path == "/" or path == "":
        path = "/index.html"
    # Safety: prevent path traversal
    if ".." in path:
        return response_404(path)
    file_path = static_dir + path
    if not os.path_exists(file_path):
        return response_404(path)
    content = open(file_path).read()
    # Guess content type from extension
    ct = "text/plain"
    if path.endswith(".html"):
        ct = "text/html"
    elif path.endswith(".css"):
        ct = "text/css"
    elif path.endswith(".js"):
        ct = "application/javascript"
    elif path.endswith(".json"):
        ct = "application/json"
    elif path.endswith(".png"):
        ct = "image/png"
    elif path.endswith(".jpg") or path.endswith(".jpeg"):
        ct = "image/jpeg"
    return response_200(content, ct)

# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------

def route(request, static_dir):
    path = request["path"]
    parsed = parse_query_string(path)
    clean_path = parsed["path"]

    if clean_path == "/" or clean_path == "":
        return handle_home(request)
    elif clean_path == "/health":
        return handle_health(request)
    elif clean_path == "/echo":
        return handle_echo(request)
    elif clean_path == "/api/greet":
        return handle_greet(request)
    elif static_dir != null:
        return handle_static(request, static_dir)
    else:
        return response_404(clean_path)

# ---------------------------------------------------------------------------
# Server loop
# ---------------------------------------------------------------------------

def serve(host, port, static_dir, max_requests):
    sock = socket.socket()
    socket.setsockopt(sock, socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    socket.bind(sock, host, port)
    socket.listen(sock, 10)
    print("EL HTTP server listening on http://" + host + ":" + str(port))
    if static_dir != null:
        print("Serving static files from: " + static_dir)

    request_count = 0
    while max_requests == 0 or request_count < max_requests:
        conn_addr = socket.accept(sock)
        conn = conn_addr[0]
        addr = conn_addr[1]
        try:
            raw = socket.recv(conn, 8192)
            if len(raw) == 0:
                socket.close(conn)
                continue
            request = parse_http_request(raw)
            if request == null:
                socket.close(conn)
                continue
            client_ip = str(addr)
            print(request["method"] + " " + request["path"] + " from " + client_ip)
            response = route(request, static_dir)
            socket.sendall(conn, response)
        except:
            pass
        finally:
            socket.close(conn)
        request_count = request_count + 1

    socket.close(sock)

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser("httpserver", "EL Simple HTTP Server")
    argparse.add_argument(parser, "--host", default="127.0.0.1", help="Bind address")
    argparse.add_argument(parser, "--port", type="int", default=8080, help="Port to listen on")
    argparse.add_argument(parser, "--static", help="Directory to serve static files from")
    argparse.add_argument(parser, "--max-requests", type="int", default=0, help="Quit after N requests (0=forever)")

    args = argparse.parse_args(parser)
    host = argparse.get(args, "host", "127.0.0.1")
    port = argparse.get(args, "port", 8080)
    static_dir = argparse.get(args, "static")
    max_req = argparse.get(args, "max_requests", 0)

    serve(host, port, static_dir, max_req)

main()
