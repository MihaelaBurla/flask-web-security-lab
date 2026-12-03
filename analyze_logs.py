import re
from pathlib import Path
import argparse
import time


LOG_FILE = Path("logs/app.log")


def show_client_errors():
    if not LOG_FILE.exists():
        print(f"Log file not found: {LOG_FILE}")
        return

    last_request = None

    request_pattern = re.compile(
        r"IP=(\S+).*?Method=(\S+).*?URL=(\S+)"
    )

    response_pattern = re.compile(
        r"Method=(\S+).*?URL=(\S+).*?Status=(4\d{2})"
    )

    with LOG_FILE.open("r", encoding="utf-8", errors="replace") as file:
        for line in file:
            if "Incoming request" in line:
                match = request_pattern.search(line)

                if match:
                    ip, method, url = match.groups()
                    last_request = (ip, method, url)

            elif "Outgoing response" in line:
                match = response_pattern.search(line)

                if match:
                    method, url, status = match.groups()

                    if status.startswith("4") and last_request:
                        ip, request_method, request_url = last_request

                        if request_method == method and request_url == url:
                            print(
                                f"IP: {ip} | URL: {url} | Status: {status}"
                            )

                    last_request = None


def show_url_statistics():
    if not LOG_FILE.exists():
        print(f"Log file not found: {LOG_FILE}")
        return

    statistics = {}

    response_pattern = re.compile(
        r"URL=(\S+).*?Status=(\d{3})"
    )

    with LOG_FILE.open("r", encoding="utf-8", errors="replace") as file:
        for line in file:
            if "Outgoing response" not in line:
                continue

            match = response_pattern.search(line)

            if match:
                url, status = match.groups()
                key = (url, status)
                statistics[key] = statistics.get(key, 0) + 1

    print("\nURL Statistics:")

    if not statistics:
        print("No responses found in the log.")
        return

    for (url, status), count in sorted(statistics.items()):
        print(
            f"URL: {url} | Requests: {count} | Status code: {status}"
        )


def follow_errors():
    if not LOG_FILE.exists():
        print(f"Log file not found: {LOG_FILE}")
        return

    print("Following the log in real time. Press Ctrl+C to stop.")

    with LOG_FILE.open("r", encoding="utf-8", errors="replace") as file:
        file.seek(0, 2)

        last_request = None

        request_pattern = re.compile(
            r"IP=(\S+).*?Method=(\S+).*?URL=(\S+)"
        )

        response_pattern = re.compile(
            r"Method=(\S+).*?URL=(\S+).*?Status=(4\d{2})"
        )

        try:
            while True:
                line = file.readline()

                if not line:
                    time.sleep(0.5)
                    continue

                if "Incoming request" in line:
                    match = request_pattern.search(line)

                    if match:
                        last_request = match.groups()

                elif "Outgoing response" in line:
                    match = response_pattern.search(line)

                    if match and last_request:
                        method, url, status = match.groups()
                        ip, request_method, request_url = last_request

                        if (
                            request_method == method
                            and request_url == url
                            and status.startswith("4")
                        ):
                            print(
                                f"IP: {ip} | URL: {url} | Status: {status}"
                            )

                    last_request = None

        except KeyboardInterrupt:
            print("\nLog monitoring stopped.")


APACHE_LOG_FILE = Path("logs/apache_access.log")


def show_apache_errors():
    if not APACHE_LOG_FILE.exists():
        print(f"Apache log file not found: {APACHE_LOG_FILE}")
        return

    # Common Log Format:
    # IP - - [date] "METHOD /URL HTTP/version" STATUS SIZE
    pattern = re.compile(
        r'^(\S+) \S+ \S+ \[[^\]]+\] "([A-Z]+) (\S+) [^"]+" (\d{3})'
    )

    with APACHE_LOG_FILE.open(
        "r", encoding="utf-8", errors="replace"
    ) as file:
        for line in file:
            match = pattern.search(line)

            if match:
                ip, method, url, status = match.groups()

                if status.startswith("4"):
                    print(
                        f"IP: {ip} | Method: {method} | "
                        f"URL: {url} | Status: {status}"
                    )

def show_apache_statistics():
    if not APACHE_LOG_FILE.exists():
        print(f"Apache log file not found: {APACHE_LOG_FILE}")
        return

    statistics = {}
    pattern = re.compile(
        r'^(\S+) \S+ \S+ \[[^\]]+\] "([A-Z]+) (\S+) [^"]+" (\d{3})'
    )

    with APACHE_LOG_FILE.open(
        "r", encoding="utf-8", errors="replace"
    ) as file:
        for line in file:
            match = pattern.search(line)

            if match:
                ip, method, url, status = match.groups()
                key = (url, status)
                statistics[key] = statistics.get(key, 0) + 1

    print("\nApache URL Statistics:")

    if not statistics:
        print("No valid Apache log entries found.")
        return

    for (url, status), count in sorted(statistics.items()):
        print(f"URL: {url} | Requests: {count} | Status code: {status}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Web server log analyzer"
    )

    parser.add_argument(
        "mode",
        choices=["errors", "stats", "follow", "apache-errors", "apache-stats"],
        help=(
            "errors: display 4xx responses; "
            "stats: display URL statistics; "
            "follow: monitor errors in real time"
        )
    )

    args = parser.parse_args()

    if args.mode == "errors":
        show_client_errors()
    elif args.mode == "stats":
        show_url_statistics()
    elif args.mode == "follow":
        follow_errors()
    elif args.mode == "apache-errors":
        show_apache_errors()
    elif args.mode == "apache-stats":
        show_apache_statistics()
