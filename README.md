# Ammo Market Watch

Lowest online price per round for 31 ammunition types, grouped by weapon type and grade, with links to each store.

- `site/` is the website. It has no build step.
- `site/data/board.json` holds the prices. A nightly update outside this repository reads the store pages around 12:00am Central and saves them here with `tools/save_prices.py`.
- `.github/workflows/publish.yml` publishes `site/` to GitHub Pages after every change.

If too few stores can be read, or a price looks wrong, the previous prices stay up and the page says so. Stores that refuse automated visits are left alone.

`site/d3.min.js` is D3 7.9.0 (ISC license). The lettering is Saira Stencil One (SIL Open Font License 1.1).
