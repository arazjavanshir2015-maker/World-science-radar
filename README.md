# WORLD SCIENCE RADAR — Final Prototype Package

A Persian RTL scientific news dashboard with RSS aggregation, topic filtering, search, priority filter, bookmarks, article detail modal, and a basic offline/sample fallback.

## Topics monitored
- Electronics: semiconductors, ICs, circuit design
- Telecommunications: signal processing, wireless, 5G/6G, cryptography and communications
- Power engineering: power systems, smart grids, protection, stability, machines, drives, converters
- Control: classical/modern/robust/adaptive/nonlinear control, automation and robotics
- AI, physics/math, space, energy, universities, scientific papers

## Run locally
Requires Python 3 (standard library only).
1. Unzip the package.
2. Open terminal in the project folder.
3. Run `python server.py` (or `python3 server.py`).
4. Open `http://localhost:8000` in a browser.

The server retrieves RSS/Atom feeds and caches them for 15 minutes. A feed may fail due to publisher outages, anti-bot controls, changed RSS structure, or network access; the site falls back to sample data. Headlines/descriptions from RSS are not AI-generated, peer-review verification is not automatic, and source pages should be checked.

## Publish online
This package is a prototype, not deployed. For public deployment, use a host that supports Python processes (e.g. Render/Railway/Fly.io) or container hosting. Add HTTPS, review source licenses and rate limits, secure deployment, monitor errors, and avoid exposing any secrets. An AI summarizer or user accounts require an additional API/database and credentials.

## RSS feed list
Feeds are configured in `server.py` in `FEEDS`. You can edit or add feeds.

## Deployment using Render (no local server needed for visitors)
1. Create a GitHub account (if you don't already have one), then create a new repository and upload all files in this folder.
2. In Render, choose **New → Blueprint** and connect the repository containing `render.yaml`.
3. Review the service settings and deploy. Render will provide a public HTTPS URL after deployment.
4. Open that URL on your phone. In your browser menu choose **Add to Home screen** to use it like an app.

The included `render.yaml` is a deployment template; the app has not been deployed or verified on a live host. Free-host availability, sleep behavior, and limits may change. The dashboard is public once deployed; bookmarks remain local to each browser/device.
