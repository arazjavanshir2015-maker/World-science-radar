# World Science Radar v2

Responsive Persian/English scientific news radar. Aggregates RSS/Atom feeds for electronics, telecommunications and signal processing, power, control, AI, physics, space, energy, universities and research papers.

## Deploy on Render

This repository includes `render.yaml`. Connect the GitHub repository to Render using **New → Blueprint** and deploy. The service is configured for Python 3 and uses only the Python standard library.

## API

- `GET /api/news` — returns cached feed aggregation and source status.
- `GET /api/news?refresh=1` — forces a fresh collection from RSS/Atom sources.
- `POST /api/refresh` — forces a fresh collection.
- `GET /api/health` — current cache/source health.

The app's refresh button uses the forced-refresh endpoint. Feed failures are reported individually and do not prevent successful feeds from appearing.

## Notes

- RSS/Atom sources can block, change or rate-limit requests; failed feeds are reported in the source-health section.
- News links point to publishers or repositories. Verify claims on the source article.
- Saved articles are stored locally in the browser/device and are not synchronized between devices.
- Render free instances may sleep during inactivity and take time to wake.
