# cross-shop

`cross-shop` batches product search, exact product detail, and anonymous destination shipping quotes across public storefronts and marketplaces. Its compact JSON output is built for AI agents: store constants are hoisted, empty fields disappear, search results use handles instead of refs, and image URLs stay in the run cache.

## Install

Install the CLI from PyPI:

```sh
uv tool install cross-shop
cross-shop search '[{"store":"https://example.com","query":"bearing"}]'
```

Run a one-off command without installing:

```sh
uvx cross-shop search '[{"store":"https://example.com","query":"bearing"}]'
```

Other commands follow the same form:

```sh
cross-shop product '["r1.1.1"]'
cross-shop quote '[{"store":"https://example.com","lines":[{"item":"r1.1.1.2","quantity":3}]}]'
cross-shop images r1.1.1 1:3
cross-shop config show
```

From a source checkout, replace `cross-shop` with `uv run --project <package-dir> cross-shop`. Run tests with `uv run --project <package-dir> pytest`.

## MCP

The stdio MCP server exposes `search`, `product`, `quote`, and `images` with the same compact results as the CLI. Register it with Claude Code:

```sh
claude mcp add cross-shop -- uvx cross-shop mcp
```

Equivalent `.mcp.json`:

```json
{
  "mcpServers": {
    "cross-shop": {
      "command": "uvx",
      "args": ["cross-shop", "mcp"]
    }
  }
}
```

Pi can read the same config through [pi-mcp-adapter](https://www.npmjs.com/package/pi-mcp-adapter), installed with `pi install npm:pi-mcp-adapter`.

## Commands

- `search <entries-json> [--limit 20] [--description-chars 300] [--redetect] [--debug]` accepts 1–100 `{store,query}` entries; `store` is a storefront domain or HTTPS URL. `--limit` caps the products per entry. Repeated stores share one session and detection, and products are deduplicated.
- `product <items-json> [--description-chars 2000] [--redetect] [--debug]` accepts 1–100 product URLs, run handles, or ref objects.
- `quote <quotes-json> [--destination <json>] [--redetect] [--debug]` accepts 1–20 stores with 1–20 lines each. One cart contains every line for a store entry. `subtotal` is what the cart charges for them, which can be below their `list_price` when the store discounts in the cart.
- `images <item-handle> [N|START:END]` downloads at most ten cached product images and prints absolute paths.
- `config set-destination <json>`, `config show`, and `config import-vendors <path>` manage persistent configuration. `config show` reports configured credential blocks without printing secrets or private-key paths.
- `mcp` runs the stdio MCP server.

Search and product write monotonic run IDs. `r7.2.5` means item 5 from store 2 in run 7; `r7.2.5.3` means its third variant. Handles expire after seven days. Product detail emits strict, self-contained durable refs such as `{"platform":"shopify","store":"https://example.com","variant_id":"gid://shopify/ProductVariant/123"}`. Query strings and fragments on product URLs are dropped, so a `?variant=` link returns every variant; quote the one you want by its handle or ref.

Store workers run concurrently, up to five at a time. Operations for one store remain sequential in one isolated cookie jar. An unexpected adapter exception becomes an `api_error` for that store without aborting other workers. Exit status is 1 when any entry has `status:api_error`.

## Storefronts and marketplaces

Storefront adapters cover Shopify, WooCommerce, Magento GraphQL/HTML/guest REST, BigCommerce Stencil/Storefront REST, Squarespace, Wix, Ecwid, and Salesforce Commerce Cloud boundaries. Wix, Ecwid, and customized SFCC or OpenCart checkout remain explicit browser boundaries.

These origins, with or without `www.`, use marketplace adapters without live platform detection:

| Origin | Backend | Detail and quote boundary |
| --- | --- | --- |
| `https://shop.app` | Shopify Global Catalog UCP MCP, identified by this repo's [`ucp-profile.json`](ucp-profile.json) | Detail preserves seller domains and handoff links; quote a merchant offer |
| `https://www.aliexpress.com` | AliExpress Affiliate API | Affiliate search only; no quote |
| `https://shopping.google.com` | SerpApi Google Shopping | Results name the store in `listing`; detail costs one more SerpApi search and lists up to 13 stores' prices, shipping, and direct links; quote the store itself |
| `https://www.amazon.com` | SerpApi search and Amazon all-offers display detail | Exact ASIN detail; no anonymous cart API |
| `https://www.ebay.com` | eBay Browse API | Results carry a `listing` block (condition, seller feedback, shipping, Best Offer, bids); detail adds returns, sold count, and item specifics, and expands multi-variation listings into variants; checkout APIs are restricted-tier |
| `https://www.zoro.com` | eBay Browse API, limited to Zoro's eBay store | Part of Zoro's catalog, at its eBay prices; zoro.com itself blocks automated requests |
| `https://www.walmart.com` | SerpApi Walmart search and anonymous item-page detail | Exact item detail; delivery location follows the request IP, so no quote |
| `https://www.bestbuy.com` | Best Buy Products API | Exact SKU detail; shipping fields are catalog-level, so no quote |
| `https://www.etsy.com` | Etsy Open API v3 | Exact listing detail; quotes are buyer prices for the destination country |

Google Shopping, Amazon, AliExpress, and Walmart search results are leads. Re-verify the exact listing, variant, stock, and delivered price. An Etsy listing with variations prices its cheapest offering, so its variant is named `Lowest-priced variation`.

## Data and settings

The default data directory comes from `platformdirs.user_data_path("cross-shop")`. Set `CROSS_SHOP_DATA_DIR` to override it. Runtime data never writes into the package tree.

- `settings.json` stores destination and optional integrations.
- `vendors.json` is the atomic, lock-protected canonical-origin platform registry.
- `run-counter` never resets, so deleted runs cannot make old handles point at new data.
- `runs/` stores full seven-day result payloads, including refs and image URLs omitted from stdout.
- `images/` stores files downloaded by `images`.

Destination precedence is `--destination`, then `settings.json`, then the built-in San Francisco address. `country` and `postal_code` are required; `region`, `city`, and `address1` are optional.

```json
{
  "destination": {"country":"US","region":"CA","city":"San Francisco","address1":"747 Howard St","postal_code":"94103"},
  "web_bot_auth": {"private_key_path":"/secure/private.pem","key_directory_url":"https://agent.example/.well-known/http-message-signatures-directory"},
  "serpapi": {"api_key":"…"},
  "aliexpress": {"app_key":"…","app_secret":"…"},
  "ebay": {"client_id":"…","client_secret":"…"},
  "bestbuy": {"api_key":"…"},
  "etsy": {"keystring":"…","shared_secret":"…"}
}
```

## Credentials

- `settings.serpapi.api_key`: SerpApi Google Shopping, Amazon, and Walmart search.
- `settings.aliexpress.app_key` and `settings.aliexpress.app_secret`: AliExpress Affiliate Product Query.
- `settings.ebay.client_id` and `settings.ebay.client_secret`: eBay Developers Program production Browse API keyset. eBay keeps a new production keyset disabled, and rejects its token requests as `invalid_client`, until you subscribe to marketplace account-deletion notifications or claim the exemption for apps that don't store eBay data.
- `settings.bestbuy.api_key`: Best Buy Developer API key, issued only to company-domain email addresses. Its terms cap caching at 72 hours and forbid use on behalf of other retailers.
- `settings.etsy.keystring` and `settings.etsy.shared_secret`: Etsy Open API v3 app credentials from the approval-gated registration at etsy.com/developers/register.

The MCP `search` description lists the marketplaces that lack credentials so agents skip them. Requesting one returns a structured setup error. Restart the server after changing credentials.

## Web Bot Auth

Shopify product URLs resolve through the public Ajax product endpoint; durable variant refs resolve through Storefront GraphQL. Unsigned Shopify HTTP is the default. `settings.web_bot_auth` opts into Ed25519 HTTP Message Signatures. The signer validates the key type and JWK thumbprint, creates fresh nonce and expiry material for every request, refuses pre-signed requests, and signs redirects only after the Shopify adapter verifies the HTTPS authority and API path. A configured but missing or unreadable key is an `api_error`; the tool never falls back to unsigned traffic.

Host your public key directory with the included [Cloudflare Worker](key-directory/README.md).
