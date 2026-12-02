# Sources (checked 2026-12-01)

| Topic | Source | What this skill takes from it |
|---|---|---|
| Shopify agentic storefronts | help.shopify.com/en/manual/online-sales-channels/agentic-storefronts/products | Shopify Catalog is the authoritative feed for agentic channels (ChatGPT and Copilot via Catalog, opt-out possible; Google AI Mode/Gemini via Google & YouTube channel; Meta via its channel). Eligibility, catalog inclusion and display are separate steps. `/agents.md` canonical, `/llms.txt` and `/llms-full.txt` mirror it, customizable with `agents.md.liquid`. Unlisted status hides products from AI channels. robots rules only affect open-web discovery, not Catalog feeds. B2B-only products excluded when detected. Channel mapping for metafields. |
| Google merchant listing | developers.google.com/search/docs/appearance/structured-data/merchant-listing | Product requires name, image, offers (Offer, not AggregateOffer); numeric price + currency; most specific GTIN; shipping and return policy markup, store-wide policy on Organization preferred; Product markup in initial HTML. |
| Structured data validation | github.com/adobe/structured-data-validator | Merchant-listing rule set (required image/offers, GTIN on product or all offers, Offer price/priceCurrency/availability, OfferShippingDetails and MerchantReturnPolicy fields). Can be run in the browser console on a page for a second opinion. |
| Universal Commerce Protocol | github.com/universal-commerce-protocol/ucp, ucp.dev | `/.well-known/ucp` business profile: capabilities (catalog, cart, checkout, order), services and transports (REST, MCP, A2A). |
| Claude for Commerce on Shopify | github.com/Shopify/claude-for-commerce-examples | Storefront agent discovers a store via `/.well-known/ucp`, searches the live catalog, builds carts, answers from policies and FAQs, hands checkout to Shopify. So policies and FAQ text are agent inputs. |
| AEO audit method | github.com/wespreadjam/openaeo (MIT) | Prompt set split by type and buyer vs category words; mention vs recommendation vs citation; lost-answer labels; clean-room Claude collection; paste pack for consumer apps; samples on buying prompts; accuracy check; rerun the same way. |
| AI visibility tracking | github.com/danishashko/geo-aeo-tracker (MIT) | Multi-engine tracking, citation opportunity lists (where competitors are cited and you're not), page-level AEO audit items (llms.txt, crawler access, BLUF, raw HTML text). |
| SEO data + agent skills | github.com/every-app/open-seo | MCP + skills pattern for agents; Optional data source for keyword demand. |
| WebMCP | github.com/ora/webmcp | Find / read / use readiness layers; in-browser agent tools on `document.modelContext`. Not scored here yet; listed as a later-phase option. |
| ShopClaw | the Store Brain pattern (guides/01-store-brain.md in this repo) | write gate, observe-analyze-act-measure-learn loop, change-set template |

Re-check the Shopify and Google pages when a run disagrees with them; both change often.
