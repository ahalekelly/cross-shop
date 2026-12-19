from __future__ import annotations

from typing import Any, NotRequired, TypedDict

from mcp.server.fastmcp import FastMCP
from pydantic import ConfigDict, with_config

from cross_shop.service import MARKETPLACES, CrossShop

mcp = FastMCP("cross-shop")
service = CrossShop()
unsearchable = [host for host in MARKETPLACES if host not in service.searchable]


@with_config(ConfigDict(extra="forbid"))
class SearchEntry(TypedDict):
    store: str
    query: str


@with_config(ConfigDict(extra="forbid"))
class QuoteLine(TypedDict):
    item: str | dict[str, Any]
    quantity: int


@with_config(ConfigDict(extra="forbid"))
class StoreQuote(TypedDict):
    store: str
    lines: list[QuoteLine]


@with_config(ConfigDict(extra="forbid"))
class Destination(TypedDict):
    country: str
    postal_code: str
    region: NotRequired[str]
    city: NotRequired[str]
    address1: NotRequired[str]


@mcp.tool(
    description=(
        "Search 1–100 entries, returning up to limit products for each. store is any storefront's domain, or a marketplace: "
        f"{', '.join(service.searchable)}. shop.app covers every Shopify store; zoro.com returns Zoro's eBay listings at eBay prices. "
        "shopping.google.com covers most US stores, including Zoro, Grainger and Home Depot, which block other tools. listing.seller names each result's store, and product on a result returns every store's price, shipping and direct link. A store's name in the query is only a hint: a store missing from the results may still sell the item. "
        "In Google Shopping queries, put the brand or product type beside a part number (Taco 007-F5 pump, not 007-F5): a part number alone returns mostly unrelated products. "
        + (f"These have no API key here, so searching them fails: {', '.join(unsearchable)}. " if unsearchable else "")
        + "Results use r<run>.<s>.<i> item handles; append .<v> for a variant, then "
        "pass handles to product or quote."
    )
)
def search(
    entries: list[SearchEntry],
    limit: int = 20,
    description_chars: int = 300,
    redetect: bool = False,
) -> dict[str, Any]:
    return service.search(
        entries,
        limit=limit,
        description_chars=description_chars,
        redetect=redetect,
    )


@mcp.tool(
    description=(
        "Fetch detail for 1–100 product URLs, refs, or "
        "r<run>.<s>.<i>[.<v>] handles. Product results issue fresh handles for quote."
    )
)
def product(
    inputs: list[str | dict[str, Any]],
    description_chars: int = 2000,
    redetect: bool = False,
) -> dict[str, Any]:
    return service.product(
        inputs,
        description_chars=description_chars,
        redetect=redetect,
    )


@mcp.tool(
    description=(
        "Quote shipping from 1–20 stores with 1–20 lines each. item is a URL, ref, or "
        "r<run>.<s>.<i>[.<v>] handle; use .<v> for multi-variant products. destination "
        "defaults to the saved address; country is a two-letter code, region a state. "
        "subtotal is what the cart charges, which can be below list_price when the store discounts in the cart."
    )
)
def quote(
    quotes: list[StoreQuote],
    destination: Destination | None = None,
    redetect: bool = False,
) -> dict[str, Any]:
    return service.quote(
        quotes,
        destination=destination,
        redetect=redetect,
    )


@mcp.tool(
    description=(
        "Download up to ten cached images for item handle r<run>.<s>.<i>; "
        "selection is N or START:END."
    )
)
def images(handle: str, selection: str | None = None) -> list[str]:
    return service.images_for(handle, selection)
