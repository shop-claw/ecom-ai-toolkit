---
name: shopify-theme-regression-tests
description: "Turn a change to your Shopify theme into a repeatable Playwright test. Use for shopify theme regression tests requests with theme preview, acceptance criterion, existing Playwright setup and a product fixture."
---

# Shopify Theme Regression Tests

Start with a change a shopper can observe, such as selecting a size and adding it to the cart. The test checks the resulting variant or cart state. Run it at the supported viewports and keep the spec with the theme.

## Inputs

Theme preview, acceptance criterion, existing Playwright setup and a product fixture.

## Workflow

1. Map the requested change to an observable result. Use actual variant IDs from the fixture, preview catalog or Shopify Ajax response. Prefer role and label locators, isolated cart state and assertions on chosen variant or cart contents.
2. Use an existing project’s config. Run against a local fixture or unpublished theme preview. Keep any credentials in the existing protected test configuration. Never submit a real order in a theme regression check.
3. Capture the command, viewport and assertion result. A test written but not executed has status unrun. For the demo, use demo/variant-picker.html and demo/variant-picker.spec.cjs with an installed Playwright Test runner and Chromium.

## First run

Write and run a Playwright regression test for the demo variant picker. Select Medium and verify that Add to cart records M-102. Run the same assertion at 375 and 1280 px.

### Sample input

```text
The bundled fixture starts at Small (S-101). Choosing Medium (M-102) and pressing Add to cart should record M-102. In the bundled demo folder with @playwright/test and Chromium available, run: npx playwright test variant-picker.spec.cjs --workers=1
```

### Expected sample result

Two tests pass, one at 375 px and one at 1280 px. Both assert M-102 after the Medium selection. This is a fixture run. A merchant theme needs its own preview, locators and assertion.
