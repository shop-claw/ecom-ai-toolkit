# shopclaw-aeo theme templates

Always install on an UNPUBLISHED copy of the theme first (Online Store > Themes > Actions > Duplicate), preview it, run the checks below, then publish. Keep the prior value of every file you replace so the change can be undone.

| File | Goes to (in the theme) | Fixes audit checks |
|---|---|---|
| `product-jsonld.liquid` | `snippets/aeo-product-jsonld.liquid`, plus one line in the product template: `{% render 'aeo-product-jsonld', product: product %}` | S1 S2 S3 S3g S7 S8 S9 S11 |
| `organization-jsonld.liquid` | `snippets/aeo-organization-jsonld.liquid`, plus `{% render 'aeo-organization-jsonld' %}` in `<head>` of `layout/theme.liquid` (homepage only, built in) | S10 S12 S4 S5 |
| `agents.md.liquid` | `templates/agents.md.liquid` (served at `/agents.md`, mirrored at `/llms.txt` and `/llms-full.txt`) | G1 G2 |
| `robots.txt.liquid` | `templates/robots.txt.liquid` | A1 |

## Install on an unpublished theme copy

1. Duplicate the live theme, open the copy's code editor (or push with Shopify CLI to the copy's theme id).
2. Add the files as above. Fill every `FILL` marker and the policy variables at the top of `organization-jsonld.liquid`. These MUST match the published refund and shipping policies.
3. Remove the theme's and apps' existing Product, Organization, WebSite and BreadcrumbList JSON-LD so each entity appears once.
4. Preview the copy (`?preview_theme_id=<id>`).

## Verify

- Product page: view source, confirm exactly one `Product`/`ProductGroup`, then run Google Rich Results Test and validator.schema.org.
- Homepage: one `OnlineStore` and one `WebSite`.
- `/agents.md`, `/llms.txt` render with no `FILL` left; `/robots.txt` shows the default groups.
- Re-run the shopclaw-aeo audit and confirm the listed check ids pass.

## Before installing: check for existing markup (never ship two)

Many stores already emit JSON-LD from the theme, a review app, an SEO app or a metafield written by a script. View source on a product page and the homepage first.

| Template | Usual overlap | Action |
|---|---|---|
| `product-jsonld.liquid` | theme default Product markup, review or SEO app markup, a metafield-based JSON-LD pipeline | Keep exactly one source. If you keep an existing pipeline, fix it there instead of adding this snippet |
| `product-jsonld.liquid` (BreadcrumbList) | a breadcrumbs section that emits its own BreadcrumbList | Remove one of the two |
| `organization-jsonld.liquid` | an Organization or WebSite block already in `layout/theme.liquid` | Merge the return and shipping nodes into it, or replace it, keeping any brand disambiguation |
| `product-jsonld.liquid` (brand) | stores reselling licensed or third-party brands | `brand` comes from `product.vendor`; drop it when the vendor is not the real brand |
| `agents.md.liquid`, `robots.txt.liquid` | rarely customized | New |

## Assumptions to confirm on first install

- `shop.brand.metafields.social_links.<platform>.value` for social URLs (from shopify.dev brand object docs).
- Rating metafield `.value` exposes `.rating`, `.scale_min`, `.scale_max`.
- `variant.price | divided_by: 100.0` is correct for the store's currencies.
- `collections | sort: 'products_count'` works on the `collections` drop; if it returns nothing, set the `aeo-agents` menu instead.


Note on robots.txt.liquid: a bot that gets its own User-agent group follows only that group, not the `*` rules. If you enable the optional AI-agent block, copy any `*` Disallow rules you still want (cart, checkout, account) into it.
