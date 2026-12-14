"""Validate site URLs supplied through the website before they are monitored."""

import ipaddress
import socket
from urllib.parse import urlsplit


class UnsafeURLError(ValueError):
    """Raised when a URL is not an allowed public HTTP(S) address."""


def validate_public_url(url):
    """Return the URL unchanged if it is a public http(s) address, else raise."""
    url = url.strip()
    parts = urlsplit(url)
    if parts.scheme not in {"http", "https"} or not parts.hostname:
        raise UnsafeURLError("Enter a URL that starts with http:// or https://.")
    if parts.port == 0:
        raise UnsafeURLError("That URL has an invalid port.")

    hostname = parts.hostname
    if hostname == "localhost" or hostname.endswith(".localhost"):
        raise UnsafeURLError("Local addresses are not allowed.")

    try:
        addresses = socket.getaddrinfo(hostname, parts.port or (443 if parts.scheme == "https" else 80))
    except socket.gaierror:
        raise UnsafeURLError("Could not resolve that host.") from None

    for family, _, _, _, sockaddr in addresses:
        ip = ipaddress.ip_address(sockaddr[0])
        if (
            ip.is_private or ip.is_loopback or ip.is_link_local
            or ip.is_reserved or ip.is_multicast or ip.is_unspecified
        ):
            raise UnsafeURLError("Private and local network addresses are not allowed.")

    return url
