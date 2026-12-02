# Shopify Admin GraphQL for shopclaw-aeo

Target: **Admin API 2026-10** (latest stable on 2026-12-01; checked against the shopify.dev 2026-10
reference and the Shopify MCP pinned schema). Endpoint: `https://<shop>.myshopify.com/admin/api/2026-10/graphql.json`.
Older versions: see "Version notes" at the end. Anything not confirmed is marked **unverified**.

Scopes: `read_products` (catalog, read-back), `read_publications` (publication checks), `read_reports`
(ShopifyQL), `write_products` (product, variant, metafield, collection writes), `write_files` (alt text).

## How to run a query

- **Shopify MCP**: `graphql_query` (read, max 100 items per connection page) and `graphql_mutation` (writes).
  `run-analytics-query` takes `{"query": "FROM ... SHOW ..."}` (ShopifyQL body only).
- **Shopify CLI** (from an app directory): `shopify app execute --store <shop>.myshopify.com --query-file q.graphql --variable-file vars.json --version 2026-10 --output-file out.json`.
  Mutations through `app execute` run **only on dev stores**, so live writes go through MCP or a token.
  Bulk: `shopify app bulk execute`.
- **Custom app token via curl**. Keep the token in an env var, never echo or log it:

```bash
: "${SHOP:?set SHOP=<shop>.myshopify.com}"; : "${SHOPIFY_ADMIN_TOKEN:?set the token in env, do not print it}"
gql() {  # usage: gql query.graphql '{"after":null}'
  local v="${2:-}"; [ -n "$v" ] || v='{}'
  jq -n --rawfile q "$1" --argjson v "$v" '{query:$q, variables:$v}' |
  curl -sS "https://$SHOP/admin/api/2026-10/graphql.json" \
    -H "Content-Type: application/json" -H "X-Shopify-Access-Token: $SHOPIFY_ADMIN_TOKEN" --data @-
}
```

## 1. Catalog export for the audit

The audit script reads exactly these fields. Variant `barcode` is a **deprecated** scalar in 2026-10
(replaced by the `barcodes` connection) but still queryable, and the script reads `barcode`, so keep it.
`barcodes` cannot be used in bulk (its node type has no `id`, bulk connections must implement Node).

### 1a. Paginated (small catalogs, up to ~250 products)

`first: 100` products with nested connections exceeds the 1000-point single-query cost limit. Start at
`$n = 10` and raise it while `extensions.cost.requestedQueryCost` stays under 1000 (exact cost **unverified**).

```graphql
# aeo/q-catalog.graphql
query Catalog($n: Int = 10, $after: String) {
  products(first: $n, after: $after) {
    pageInfo { hasNextPage endCursor }
    edges { node {
      id handle title status vendor productType
      category { fullName }
      descriptionHtml
      seo { title description }
      tags onlineStoreUrl
      options { name }
      variants(first: 50) { nodes { id title sku barcode price availableForSale } }
      media(first: 20) { nodes { alt ... on MediaImage { image { altText } } } }
      metafields(first: 20) { nodes { namespace key } }
    } }
  }
}
```

Loop and save as one `{"data":{"products":{"edges":[...]}}}` file:

```bash
mkdir -p aeo; after=null; echo '[]' > aeo/.edges.json
while :; do
  r=$(gql aeo/q-catalog.graphql "{\"n\":10,\"after\":$after}")
  echo "$r" | jq -e '.errors' >/dev/null && { echo "$r" | jq '.errors'; break; }
  jq -s '.[0] + .[1].data.products.edges' aeo/.edges.json <(echo "$r") > aeo/.tmp && mv aeo/.tmp aeo/.edges.json
  [ "$(echo "$r" | jq '.data.products.pageInfo.hasNextPage')" = true ] || break
  after=$(echo "$r" | jq '.data.products.pageInfo.endCursor')
done
jq '{data:{products:{edges:.}}}' aeo/.edges.json > aeo/catalog-export.json && rm aeo/.edges.json
```

With the MCP `graphql_query` tool, pass the same query with `variables` `{"n":10,"after":null}`, follow
`endCursor`, and write the merged edges into `aeo/catalog-export.json` in the same shape (a flat list of
product nodes also works).

### 1b. Bulk operation (any size, preferred over ~250 products)

Bulk limits: at least one and at most five connections, nesting at most two levels, no `first` needed.
Metafields need `id` so the script can tell their JSONL rows apart.

```graphql
mutation {
  bulkOperationRunQuery(groupObjects: false, query: """
  { products { edges { node {
      id handle title status vendor productType
      category { fullName }
      descriptionHtml seo { title description } tags onlineStoreUrl
      options { name }
      variants { edges { node { id title sku barcode price availableForSale } } }
      media { edges { node { id alt ... on MediaImage { image { altText } } } } }
      metafields { edges { node { id namespace key } } }
  } } } }
  """) {
    bulkOperation { id status }
    userErrors { field message }
  }
}
```

Poll with the returned id (`currentBulkOperation` is deprecated since 2026-01; use `bulkOperation(id:)`):

```graphql
query Poll($id: ID!) {
  bulkOperation(id: $id) { id status errorCode objectCount rootObjectCount url partialDataUrl }
}
```

Repeat every 5 to 10 s until `status` is `COMPLETED` (or `FAILED` / `CANCELED`: stop and report `errorCode`).
Then download (the URL is pre-signed, no token needed; results expire after seven days):

```bash
curl -sSL "$BULK_URL" -o aeo/catalog-export.jsonl
```

Each child row (variant, media, metafield) carries `__parentId` pointing at its product.

### 1c. Run the audit

```bash
python3 scripts/aeo_catalog_audit.py --admin aeo/catalog-export.json --brand "<store>" --out aeo/catalog-$(date +%F).json
# bulk export: same command with --admin aeo/catalog-export.jsonl (detected by the .jsonl extension)
```

## 2. Read-back queries

One product by handle (`productByHandle` is deprecated; use `productByIdentifier`):

```graphql
query One($handle: String!) {
  productByIdentifier(identifier: { handle: $handle }) {
    id handle title status vendor productType updatedAt
    category { id fullName }
    descriptionHtml seo { title description } tags onlineStoreUrl
    options { name }
    variants(first: 100) { nodes { id title sku barcode barcodes(first: 20) { nodes { type value } } price inventoryItem { id sku } } }
    media(first: 50) { nodes { id alt status ... on MediaImage { image { altText } } } }
    metafields(first: 50) { nodes { id namespace key type value compareDigest } }
  }
}
```

Shop policies (compare policy text with what structured data and llms.txt claim):

```graphql
{ shop { shopPolicies { type title body url updatedAt } } }
```

Publication status. `onlineStoreUrl` is null when the product is not published to the Online Store.
For an explicit check, list publications, pick the Online Store one, then test the product:

```graphql
{ publications(first: 25) { nodes { id catalog { title } } } }
```

```graphql
query Pub($id: ID!, $pub: ID!) {
  product(id: $id) {
    status
    publishedOnPublication(publicationId: $pub)
    resourcePublicationsV2(first: 25) { nodes { isPublished publishDate publication { id catalog { title } } } }
  }
}
```

Identifying the Online Store publication by `catalog.title` is **unverified** (the deprecated
`Publication.name` was the old way). Catalog-wide filter: `products(query: "published_status:online_store_channel")`.

`status` values: `ACTIVE`, `DRAFT`, `ARCHIVED`, `UNLISTED`. `UNLISTED` (2025-10 and later) means active
but reachable only by direct link: not in storefront search, collections or recommendations, returned by
Storefront API and Liquid only when referenced by handle, id or metafield. Treat UNLISTED products as
invisible to discovery in the audit; older API versions report them as `ACTIVE`.

## 3. Gated write mutations

### Rules (apply to every write below)

1. Never write without owner approval of a change-set (product ids, field, before, after).
2. Before each write, read the current value with the section 2 query and record it in the change-set as `before`.
3. Canary: apply to one product, read back, show the owner, then continue in batches of at most 25.
4. Read back every write; compare with the intended value (normalise whitespace in HTML).
5. Stop the run on the first `userErrors` entry or read-back mismatch. Do not retry blindly.
6. Rollback = re-fetch the current value first (a human may have edited since). If it still equals what
   we wrote, write the recorded `before`; if it differs, stop and ask the owner.
7. For metafields use `compareDigest` from the read so a concurrent edit makes the write fail instead of clobbering.

### productUpdate: description, SEO, productType, vendor, category

Fixes: thin or missing description, missing SEO title/description, empty productType, vendor equal to
store name, missing taxonomy category. Before-value: `descriptionHtml seo productType vendor category { id }`.

Find the category id first:

```graphql
{ taxonomy { categories(first: 10, search: "espresso grinder") { nodes { id fullName isLeaf } } } }
```

```graphql
mutation Fix($p: ProductUpdateInput!) {
  productUpdate(product: $p) {
    product { id descriptionHtml seo { title description } productType vendor category { id fullName } }
    userErrors { field message }
  }
}
# variables: {"p":{"id":"gid://shopify/Product/1","descriptionHtml":"<p>...</p>",
#   "seo":{"title":"...","description":"..."},"productType":"...","vendor":"...",
#   "category":"gid://shopify/TaxonomyCategory/..."}}  (send only the fields in the approved change)
```

Read-back: section 2 product query, compare each written field.

### productVariantsBulkUpdate: barcode (GTIN) and SKU

Fixes: variants without GTIN, missing or duplicate SKU. Before-value: `variants { id sku barcodes { type value } }`.
In 2026-10 `barcodes: [BarcodeInput]` **replaces the whole barcode set** (max 20; cannot send both
`barcode` and `barcodes`), so include existing barcodes you want to keep. SKU is written through
`inventoryItem.sku` (variant `sku` is still readable).

```graphql
mutation Var($productId: ID!, $v: [ProductVariantsBulkInput!]!) {
  productVariantsBulkUpdate(productId: $productId, variants: $v) {
    productVariants { id sku barcode barcodes(first: 20) { nodes { type value } } }
    userErrors { field message }
  }
}
# variables: {"productId":"gid://shopify/Product/1",
#   "v":[{"id":"gid://shopify/ProductVariant/2","barcodes":[{"value":"0123456789012"}],
#         "inventoryItem":{"sku":"WAND-OAK-01"}}]}
```

`BarcodeInput.type` is optional (enum `BarcodeType`, values not listed here). Read-back: section 2.

### fileUpdate: image alt text

Fixes: product images with empty alt. `productUpdateMedia` is deprecated; use `fileUpdate` with the
MediaImage id from `media { nodes { id } }`. Needs `write_files`; the file must be in READY state.
Before-value: `media { nodes { id alt } }`.

```graphql
mutation Alt($files: [FileUpdateInput!]!) {
  fileUpdate(files: $files) {
    files { id alt }
    userErrors { field message code }
  }
}
# variables: {"files":[{"id":"gid://shopify/MediaImage/3","alt":"Oak wand with spiral handle, 35 cm"}]}
```

Never pass `referencesToRemove` here (it detaches media from the product). Read-back: section 2 `media`.

### metafieldsSet: spec metafields

Fixes: specs (material, dimensions, age range) only in prose. Max 25 metafields per call, atomic.
Before-value: `metafield(namespace:, key:) { value compareDigest }` (null digest means it did not exist).

```graphql
mutation Mf($m: [MetafieldsSetInput!]!) {
  metafieldsSet(metafields: $m) {
    metafields { id namespace key type value compareDigest }
    userErrors { field message code }
  }
}
# variables: {"m":[{"ownerId":"gid://shopify/Product/1","namespace":"custom","key":"material",
#   "type":"single_line_text_field","value":"Oak","compareDigest":"<digest from read, or null if new>"}]}
```

Prefer existing metafield definitions (and the category metafields Shopify suggests for the taxonomy
category) over new namespaces. Read-back: section 2 `metafields`.

### collectionUpdate: collection description

Fixes: collections with no intro copy. Before-value: `collection(id:) { descriptionHtml seo { title description } }`.

```graphql
mutation Col($c: CollectionUpdateInput!) {
  collectionUpdate(collection: $c) {
    collection { id descriptionHtml seo { title description } }
    userErrors { field message }
  }
}
# variables: {"c":{"id":"gid://shopify/Collection/4","descriptionHtml":"<p>...</p>"}}
```

On 2026-01 and 2026-04 the signature is `collectionUpdate(input: CollectionInput!)` with the same fields.

## 4. Shopify Catalog and agentic channels (admin UI only)

- Shopify Catalog / agentic settings: Shopify admin > **Sales channels > Agentic**. Shopify says eligible
  products are included in Shopify Catalog automatically; the requirements are in the help center
  article "Shopify Catalog" (requirements page not checked here: **unverified** which criteria apply).
- Product data mapping: Sales channels > Agentic > Sources > Shopify Catalog (arrow) > **Review product data
  mapping**. Title and description can be mapped to a product field or metafield (or Liquid); product
  category cannot be mapped there. Field coverage counts only active products published to a storefront.
- Admin API: no query or mutation exposes Catalog eligibility or the mapping (searched the 2026-10 docs).
  `productResourceFeedback` only returns feedback written by the calling app, so it is not an eligibility
  signal. Record these checks as manual screenshots from the owner: **admin UI only**.

## 5. Analytics: AI referral traffic

ShopifyQL runs through MCP `run-analytics-query` or Admin GraphQL `shopifyqlQuery(query:)` (exists in
2026-10, needs `read_reports` plus level 2 protected customer data access). Response:
`parseErrors`, `tableData { columns { name dataType displayName } rows }`.

Sessions by referring domain (filter AI domains client-side; `IN` lists in WHERE are **unverified**):

```
FROM sessions
  SHOW sessions, sessions_that_completed_checkout
  GROUP BY referrer_domain WITH TOTALS
  SINCE startOfDay(-30d) UNTIL today
  ORDER BY sessions DESC LIMIT 1000
```

Shopify's own AI classification (values include ChatGPT, Google AI Mode and Gemini, Microsoft Copilot, Shop):

```
FROM sessions SHOW sessions GROUP BY agentic_referring_channel SINCE startOfDay(-30d) UNTIL today
```

Orders and revenue by the order's referrer:

```
FROM sales
  SHOW orders, total_sales
  GROUP BY order_referrer_domain
  SINCE startOfDay(-30d) UNTIL today
  ORDER BY total_sales DESC LIMIT 1000
```

Run each with `-30d` and `-90d`. Match AI sources on the domain column: `chatgpt.com`, `chat.openai.com`,
`perplexity.ai`, `gemini.google.com`, `copilot.microsoft.com`, `claude.ai`; report `bing.com` separately
(mostly classic search, Copilot answers often arrive as bing.com). Whether `referrer_domain` strips `www.`
in the sessions schema is **unverified** (documented for campaign_sessions); strip it yourself.
`total_sessions` = the WITH TOTALS row. Save as `aeo/traffic.json`:

```json
{"period": "last_30d", "ai_sessions": 0, "total_sessions": 0, "ai_orders": 0, "ai_revenue": 0,
 "by_source": {"chatgpt.com": 0, "perplexity.ai": 0, "gemini.google.com": 0,
               "copilot.microsoft.com": 0, "claude.ai": 0, "bing.com": 0}}
```

GA4 equivalent: in the GA4 Data API (or Explore), report `sessions`, `transactions` (or `ecommercePurchases`)
and `purchaseRevenue` by dimension `sessionSource`, with a dimension filter of match type
`FULL_REGEXP` (or `PARTIAL_REGEXP`) on `sessionSource` such as
`(chatgpt\.com|chat\.openai\.com|perplexity\.ai|gemini\.google\.com|copilot\.microsoft\.com|claude\.ai|bing\.com)`,
for date ranges `30daysAgo..yesterday` and `90daysAgo..yesterday`; run a second request without the filter
for total sessions and write the same `aeo/traffic.json` shape. Many AI apps strip the referrer, so both
sources undercount AI traffic; say so in the report.

## Version notes

| Item | 2026-10 | 2026-01 |
|---|---|---|
| Variant barcode write | `barcodes: [BarcodeInput]` (`barcode` deprecated) | `barcode: String` (**unverified** whether `barcodes` exists yet) |
| `collectionUpdate` arg | `collection: CollectionUpdateInput` (since 2026-07) | `input: CollectionInput!` |
| Bulk polling | `bulkOperation(id:)` / `bulkOperations` | same (`currentBulkOperation` deprecated) |
| Alt text | `fileUpdate` (`productUpdateMedia` deprecated) | `fileUpdate` |
| SKU write | `inventoryItem: { sku }` | same |
| `UNLISTED` status | visible | visible (2025-10 and later) |
