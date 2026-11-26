"""Measure HTTP download throughput over ten sequential requests."""

import argparse
import sys
from http.client import HTTPException
from time import perf_counter
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


REQUEST_COUNT = 10
CHUNK_BYTES = 64 * 1024
TIMEOUT_SECONDS = 30


def http_url(value: str) -> str:
    try:
        parts = urlsplit(value)
        if parts.scheme in ("http", "https") and parts.hostname:
            return value
    except ValueError:
        pass
    raise argparse.ArgumentTypeError("нужен HTTP(S)-адрес с именем сервера")


def download(url: str) -> int:
    """Read the response body to EOF without keeping it in memory."""
    request = Request(url, headers={"Accept-Encoding": "identity"})
    received = 0
    with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        while chunk := response.read(CHUNK_BYTES):
            received += len(chunk)
        length = response.headers.get("Content-Length")
        if length is not None and "Transfer-Encoding" not in response.headers:
            if received != int(length):
                raise OSError(f"ожидалось {length} байт, получено {received}")
    return received


def main() -> int:
    parser = argparse.ArgumentParser(description="Замер скорости загрузки по HTTP(S)")
    parser.add_argument("url", type=http_url, help="адрес ресурса для скачивания")
    args = parser.parse_args()

    total_bytes = 0
    total_seconds = 0.0
    for number in range(1, REQUEST_COUNT + 1):
        started = perf_counter()
        try:
            size = download(args.url)
        except (OSError, HTTPException, ValueError) as error:
            print(f"Запрос {number}/{REQUEST_COUNT}: {error}", file=sys.stderr)
            return 1
        total_seconds += perf_counter() - started
        total_bytes += size

    print(f"Завершено запросов: {REQUEST_COUNT}")
    print(f"Среднее время запроса: {total_seconds / REQUEST_COUNT:.6f} с")
    print(f"Скачано всего: {total_bytes} байт")
    print(f"Скорость скачивания: {total_bytes / (1024 ** 2) / total_seconds:.6f} МиБ/с")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
