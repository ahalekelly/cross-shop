from __future__ import annotations

import httpx
import pytest

from cross_shop.core import wall_system

BODIES = [
    ("cloudflare", 503, {}, "<title>Just a moment...</title>"),
    ("cloudflare", 403, {"cf-mitigated": "challenge"}, ""),
    ("cloudflare", 403, {}, "<title>Attention Required! | Cloudflare</title><div id='cf-error-details'></div>"),
    ("akamai", 403, {"server": "AkamaiGHost"}, "Access Denied"),
    ("datadome", 403, {}, "<script src='https://js.datadome.co/tags.js'></script>"),
    ("perimeterx", 403, {}, "<div id='px-captcha'></div>"),
    ("perimeterx", 403, {"set-cookie": "_pxhd=abc; Path=/"}, "Access to this page has been denied"),
    ("kasada", 429, {"x-kpsdk-ct": "token"}, "retry"),
    ("imperva", 403, {"x-iinfo": "9-12345-0 NNNN"}, "Request unsuccessful."),
    ("imperva", 403, {}, "<html>Powered by Incapsula</html>"),
    ("aws_waf", 405, {}, "<script src='https://d1.awswaf.com/challenge.js'></script>"),
    ("captcha", 403, {}, "Please verify you are human before continuing"),
    ("perimeterx", 200, {}, "<title>Robot or human?</title><div id='px-captcha'></div>"),
    ("imperva", 200, {}, "Request unsuccessful. Incapsula incident ID: 123"),
    ("aws_waf", 202, {"x-amzn-waf-action": "challenge"}, ""),
]
ORDINARY = [
    (200, {}, "<html><body><h1>Pliers</h1><p>In stock</p></body></html>"),
    (200, {"server": "cloudflare", "cf-ray": "ray"}, "<script src='/cdn-cgi/challenge-platform/scripts/jsd/main.js'></script>"),
    (200, {"set-cookie": "_pxhd=abc; Path=/"}, "<form class='g-recaptcha'></form>"),
    (404, {"server": "cloudflare"}, "<script src='https://js.datadome.co/tags.js'></script>"),
    (403, {"server": "cloudflare", "cf-ray": "ray"}, '{"errors": "access token required"}'),
]


@pytest.mark.parametrize(("system", "status", "headers", "body"), BODIES)
def test_wall_markers_name_the_system(system: str, status: int, headers: dict[str, str], body: str) -> None:
    response = httpx.Response(status, headers=headers, text=body)
    assert wall_system(response) == system


@pytest.mark.parametrize(("status", "headers", "body"), ORDINARY)
def test_responses_from_protected_stores_are_not_walls(status: int, headers: dict[str, str], body: str) -> None:
    assert wall_system(httpx.Response(status, headers=headers, text=body)) is None
