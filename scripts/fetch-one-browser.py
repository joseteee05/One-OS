#!/usr/bin/env python3
"""Fetch the pinned package without recording its download link in build logs."""

import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import sys
from urllib.error import URLError
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener


class DownloadPage(HTMLParser):
    url = ''

    def handle_starttag(self, tag, attributes):
        attributes = dict(attributes)
        if tag == 'a' and attributes.get('id') == 'downloadButton':
            self.url = attributes.get('href', '')


def mediafire_url(value):
    parts = urlparse(value)
    host = parts.hostname or ''
    return parts.scheme == 'https' and (host == 'www.mediafire.com' or host.endswith('.mediafire.com'))


class MediaFireRedirects(HTTPRedirectHandler):
    def redirect_request(self, request, stream, code, message, headers, new_url):
        if not mediafire_url(new_url):
            raise ValueError('MediaFire redirected to an unexpected destination')
        return super().redirect_request(request, stream, code, message, headers, new_url)


def download(page_url, output):
    if not mediafire_url(page_url):
        raise ValueError('Expected an HTTPS MediaFire file link')
    opener = build_opener(MediaFireRedirects())
    with opener.open(Request(page_url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=30) as response:
        page = DownloadPage()
        page.feed(response.read(2 * 1024 * 1024).decode('utf-8', errors='replace'))
    if not mediafire_url(page.url):
        raise ValueError('MediaFire did not return a package download link')
    pinned_hash = (Path(__file__).resolve().parents[1] / 'branding' / 'one-browser.sha256').read_text().strip()
    partial = output.with_suffix('.partial')
    try:
        with opener.open(Request(page.url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60) as response:
            with partial.open('wb') as destination:
                total = 0
                for chunk in iter(lambda: response.read(1024 * 1024), b''):
                    total += len(chunk)
                    if total > 160 * 1024 * 1024:
                        raise ValueError('The package download exceeds the size limit')
                    destination.write(chunk)
        with partial.open('rb') as package:
            if hashlib.file_digest(package, 'sha256').hexdigest() != pinned_hash:
                raise ValueError('The package SHA-256 differs from the verified original')
        partial.replace(output)
    finally:
        partial.unlink(missing_ok=True)


if __name__ == '__main__':
    event = json.loads(Path(sys.argv[1]).read_text())
    try:
        download(event['inputs']['browser_url'], Path(sys.argv[2]))
    except (OSError, KeyError, URLError):
        sys.exit('Could not download the verified One Browser package')
    except ValueError as error:
        sys.exit(str(error))
    print('One Browser package SHA-256 verified.')
