---
name: figma-to-shopify-visual-qa
description: "Compare a Shopify preview with its approved design at the same viewport. Use for figma to shopify visual qa requests with a Figma frame or reference image, preview capture, viewport width and the state to compare."
---

# Figma to Shopify Visual QA

Compare the same section at the same width and UI state. Work from large layout differences down to text and image details. Each finding identifies the element, the evidence and the change a developer can verify on the next screenshot.

## Inputs

A Figma frame or reference image, preview capture, viewport width and the state to compare.

## Workflow

1. Align the viewport, zoom, state, content and font availability. If those differ, request matching captures or mark the affected comparisons as uncertain.
2. Compare column proportions and major anchors before gaps, baselines, font weights and crops. Report the reference, observed outcome and affected component. Use exact pixel values only when supported by a ruler, coordinates or measured bounds.
3. For every correction describe how to verify it. If new captures are supplied, compare the affected region again at the same widths.

## First run

Compare the reference and preview from the demo at 375 px. Report the two visible spacing differences, any price alignment change, and what you would recheck.

### Sample input

```text
Open demo/reference.png and demo/preview.png in this skill folder. Both depict a fictional product section at the same 375 px viewport. For a text-only orientation the design places the title at x=24, y=225 and the price at x=24, y=259. The preview places them at x=40, y=225 and x=40, y=275. The image bounds are identical.
```

### Expected sample result

Title and price move 16 px right relative to the image. The title-to-price vertical spacing grows by 16 px. The price remains left-aligned to the title. Recheck the shared left edge and vertical spacing.
