# EL Port Scanner
# A TCP port scanner written in EL using the socket FFI wrapper
#
# Features:
#   - Scan TCP ports on a target host
#   - Custom port range (start-end)
#   - Service name detection for common ports
#   - Output as table or JSON
#   - Configurable timeout
#
# Usage:
#   el port_scanner.el --host scanme.nmap.org
#   el port_scanner.el --host 192.168.1.1 --start 1 --end 1000
#   el port_scanner.el --host example.com --ports 22,80,443,8080
#   el port_scanner.el --host localhost --timeout 1.0 --output json

import argparse
import socket

def _build_common_ports():
    ports = {}
    ports[20] = "FTP-data"
    ports[21] = "FTP"
    ports[22] = "SSH"
    ports[23] = "Telnet"
    ports[25] = "SMTP"
    ports[53] = "DNS"
    ports[80] = "HTTP"
    ports[110] = "POP3"
    ports[143] = "IMAP"
    ports[443] = "HTTPS"
    ports[465] = "SMTPS"
    ports[587] = "SMTP-sub"
    ports[993] = "IMAPS"
    ports[995] = "POP3S"
    ports[1433] = "MSSQL"
    ports[1521] = "Oracle"
    ports[2049] = "NFS"
    ports[3306] = "MySQL"
    ports[3389] = "RDP"
    ports[5432] = "PostgreSQL"
    ports[5900] = "VNC"
    ports[5901] = "VNC-1"
    ports[6379] = "Redis"
    ports[8080] = "HTTP-alt"
    ports[8443] = "HTTPS-alt"
    ports[9090] = "HTTP-alt2"
    ports[27017] = "MongoDB"
    return ports

_common_ports = _build_common_ports()

def get_service_name(port):
    if port in _common_ports:
        return _common_ports[port]
    return "unknown"

def scan_port(host, port, timeout):
    result = {}
    result["port"] = port
    result["service"] = get_service_name(port)
    result["state"] = "filtered"
    result["banner"] = ""

    try:
        s = socket.socket()
        s.settimeout(timeout)
        s.connect(host, port)
        result["state"] = "open"

        try:
            banner_data = s.recv(1024)
            if banner_data:
                result["banner"] = banner_data
        except e:
            result["banner"] = ""

        s.close()
    except e:
        err = str(e)
        if "refused" in err or "Connection refused" in err:
            result["state"] = "closed"
        elif "timeout" in err or "timed out" in err:
            result["state"] = "filtered"
        else:
            result["state"] = "error"

    return result

def scan_ports_sequential(host, ports, timeout):
    results = []
    i = 0
    while i < len(ports):
        port = ports[i]
        result = scan_port(host, port, timeout)
        if result["state"] == "open":
            results = append(results, result)
            print("  OPEN  " + str(port) + "/tcp  " + result["service"])
        i = i + 1
    return results

def parse_ports(port_str, start, end):
    ports = []
    if port_str and port_str != "":
        parts = split(port_str, ",")
        i = 0
        while i < len(parts):
            p = int(strip(parts[i]))
            ports = append(ports, p)
            i = i + 1
        return ports

    p = start
    while p <= end:
        ports = append(ports, p)
        p = p + 1
    return ports

def _repeat_char(ch, count):
    result = ""
    i = 0
    while i < count:
        result = result + ch
        i = i + 1
    return result

def format_table(results):
    lines = []
    append(lines, "PORT      STATE     SERVICE       BANNER")
    append(lines, _repeat_char("-", 45))
    i = 0
    while i < len(results):
        r = results[i]
        port_str = str(r["port"]) + "/tcp"
        state = r["state"]
        svc = r["service"]
        banner = str(r["banner"])
        if len(banner) > 30:
            banner = banner[0:30] + "..."
        line = port_str + _repeat_char(" ", 10 - len(port_str)) + state + _repeat_char(" ", 10 - len(state)) + svc + _repeat_char(" ", 15 - len(svc)) + banner
        append(lines, line)
        i = i + 1
    return join("\n", lines)

def format_json(results):
    entries = []
    i = 0
    while i < len(results):
        r = results[i]
        entry = "{\"port\":" + str(r["port"]) + ",\"state\":\"" + r["state"] + "\",\"service\":\"" + r["service"] + "\",\"banner\":\"" + r["banner"] + "\"}"
        entries = append(entries, entry)
        i = i + 1
    return "[" + join(",", entries) + "]"

def main():
    parser = argparse.ArgumentParser("port_scanner", "TCP port scanner written in EL")
    argparse.add_argument(parser, "--host", required=true, help="Target hostname or IP")
    argparse.add_argument(parser, "--start", type="int", default=1, help="Starting port (default: 1)")
    argparse.add_argument(parser, "--end", type="int", default=1024, help="Ending port (default: 1024)")
    argparse.add_argument(parser, "--ports", default="", help="Comma-separated port list (overrides start/end)")
    argparse.add_argument(parser, "--timeout", type="float", default=2.0, help="Connection timeout in seconds (default: 2.0)")
    argparse.add_argument(parser, "--output", default="table", help="Output format: table, json")

    args = argparse.parse_args(parser, null)
    host = argparse.get(args, "host")
    start = argparse.get(args, "start")
    end = argparse.get(args, "end")
    port_str = argparse.get(args, "ports")
    timeout = argparse.get(args, "timeout")
    out_format = argparse.get(args, "output")

    print("EL Port Scanner")
    print("Target: " + host)
    print("Timeout: " + str(timeout) + "s")
    print("")

    ports = parse_ports(port_str, start, end)
    total = len(ports)
    print("Scanning " + str(total) + " ports...")
    print("")

    results = scan_ports_sequential(host, ports, timeout)

    print("")
    print("Scan complete. " + str(len(results)) + " open ports found.")

    if out_format == "json":
        print(format_json(results))
    else:
        print("")
        print(format_table(results))

# To scan ports, import port_scanner and call main() or individual functions:
#   import port_scanner
#   port_scanner.main()

