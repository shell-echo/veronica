"""Public network reads through an explicitly supplied policy-enforcing transport."""
from dataclasses import dataclass
from html.parser import HTMLParser
import ipaddress
import re
from typing import Protocol
from urllib.parse import urljoin, urlsplit
import zlib


@dataclass(frozen=True)
class WebResponse:
    status: int
    body: bytes
    media_type: str
    location: str = ''
    encoding: str = 'identity'


class PublicEgress(Protocol):
    """Trusted adapters must resolve inside the policy, pin peer IP and verify TLS for the original host.

    No redirects, automatic decompression, cookies, proxy environment or ambient credentials.
    Enforce limits while streaming, before returning bytes.
    """
    def resolve(self, host: str, *, network_policy_ref: str, timeout: float) -> tuple[str, ...]: ...
    def get(self, url: str, *, address: str, network_policy_ref: str, timeout: float,
            max_bytes: int) -> WebResponse: ...


def public_target(url, transport, policy, remaining):
    if (not policy or not isinstance(url, str) or len(url) > 2048 or not url.isascii()
            or any(ord(c) <= 32 or ord(c) == 127 or c == '\\' for c in url)):
        raise ValueError('invalid-public-url')
    parsed = urlsplit(url)
    host = parsed.hostname or ''
    if (parsed.scheme not in ('http', 'https') or not host or parsed.username is not None
            or parsed.port not in (None, 443 if parsed.scheme == 'https' else 80)
            or '%' in host or parsed.netloc.endswith(':') or host.endswith('.')
            or host.endswith(('.local', '.localhost', '.internal', '.home.arpa'))):
        raise ValueError('invalid-public-target')
    try:
        addresses = [str(ipaddress.ip_address(host))]
    except ValueError:
        if not re.fullmatch(r'(?=.{1,253}$)(?:[a-z0-9][a-z0-9-]{0,62}\.)+[a-z]{2,63}', host):
            raise ValueError('invalid-public-host') from None
        addresses = transport.resolve(host, network_policy_ref=policy, timeout=remaining())
    if not addresses or len(addresses) > 32:
        raise ValueError('unresolved-public-target')
    for address in addresses:
        ip = ipaddress.ip_address(address)
        if (not ip.is_global or ip.is_multicast or ip.is_reserved or '%' in address
                or (ip.version == 6 and (ip.ipv4_mapped or ip.sixtofour or ip.teredo
                    or ip in ipaddress.ip_network('64:ff9b::/96')))):
            raise ValueError('non-public-address')
    return parsed._replace(fragment='').geturl(), str(ipaddress.ip_address(addresses[0]))


class TextOnly(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hidden = 0
        self.title = False
        self.heading = []
        self.text = []

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style', 'template', 'noscript'):
            self.hidden += 1
        self.title = tag == 'title'

    def handle_endtag(self, tag):
        if tag in ('script', 'style', 'template', 'noscript'):
            self.hidden = max(0, self.hidden - 1)
        self.title = False

    def handle_data(self, data):
        if not self.hidden:
            (self.heading if self.title else self.text).append(data)


def fetch(transport, url, policy, remaining):
    for _ in range(4):
        url, address = public_target(url, transport, policy, remaining)
        response = transport.get(url, address=address, network_policy_ref=policy, timeout=remaining(), max_bytes=524288)
        if len(response.body) > 524288:
            raise ValueError('response-limit')
        if response.status in (301, 302, 303, 307, 308):
            if not response.location or len(response.location) > 2048:
                raise ValueError('invalid-redirect')
            url = urljoin(url, response.location)
            continue
        media = response.media_type.partition(';')[0].lower().strip()
        if response.status != 200 or media not in ('text/html', 'text/plain', 'text/markdown'):
            raise ValueError('unsupported-response')
        body = response.body
        if response.encoding == 'gzip':
            decoder = zlib.decompressobj(31)
            body = decoder.decompress(body, min(1048576, 32 * len(body)) + 1)
            if not decoder.eof or decoder.unused_data or len(body) > min(1048576, 32 * len(response.body)):
                raise ValueError('expansion-limit')
        elif response.encoding != 'identity':
            raise ValueError('unsupported-encoding')
        text = body.decode('utf-8-sig')
        title = urlsplit(url).hostname
        if media == 'text/html':
            parser = TextOnly()
            parser.feed(text)
            parser.close()
            title = ' '.join(parser.heading).strip() or title
            text = ' '.join(parser.text)
        remaining()
        return url, title[:160], ' '.join(text.split())
    raise ValueError('redirect-limit')
