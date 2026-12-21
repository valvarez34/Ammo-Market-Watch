# Ammo Price Board

Lowest online price per round for 11 ammunition types, grouped by match and range grade, with links to each store.

- `site/` is the website. It has no build step.
- `tools/update.py` reads the store pages and rewrites `site/data/board.json`.
- `.github/workflows/update.yml` runs it nightly around 12:00am Central, saves the prices and publishes the site to GitHub Pages. To update right away, open the Actions tab, choose the workflow and press "Run workflow".

If too few stores can be read, or a price looks wrong, the previous prices stay up and the page says so. Stores that refuse automated visits are left alone.

`site/d3.min.js` is D3 7.9.0 (ISC license). The lettering is Saira Stencil One (SIL Open Font License 1.1).
