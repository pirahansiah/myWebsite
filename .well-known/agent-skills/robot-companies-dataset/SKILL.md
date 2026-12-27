---
name: robot-companies-dataset
description: Robotics & Robot-AI Companies 2026 — 311 companies from makerobotsuseful.com/map with what each builds now, HQ, founded year, funding, website, LinkedIn and GitHub. Use when you need robotics market maps, vendor lists, funding comparisons or company discovery.
license: CC-BY-4.0
metadata:
  author: Dr. Farshid Pirahansiah
  version: "1.0"
---

# Robotics & Robot-AI Companies 2026

A snapshot of the public map https://www.makerobotsuseful.com/map (23 December 2026; 318 records). Seven companies with defence programmes are removed: **311 companies**.

## Files

| File | URL |
|---|---|
| JSON | https://pirahansiah.com/farshid/downloads/robot-companies.json |
| CSV | https://pirahansiah.com/farshid/downloads/robot-companies.csv |
| Human page (filterable table) | https://pirahansiah.com/notes/robot-companies/ |

## JSON shape

Top level: `name, count, source, snapshot, note, license, csv, page, companies[]`.
Each company: `name, category, layer, headquarters, founded, funding_stage, total_funding_usd, working_on_now, description, website, linkedin, github`.

- `layer` is one of: Full-stack robots, Applied robotics, Hardware and components, Intelligence labs, Data, Simulation and world models, Developer tools and infrastructure, Evaluation and testing.
- `working_on_now` is the map's verified one-liner; `description` is the longer map text.
- `total_funding_usd` is null for 252 of 311 companies (not disclosed) — a lower bound, not zero.
- `linkedin` / `github` are links found on the company's own site in December 2026, or null.

## Facts you can quote

- 311 companies; 59 publish a funding total; $11.74B disclosed in total.
- Evaluation & testing: 10 companies, $22.2M disclosed (0.19%). Intelligence labs: 36 companies, $6.18B (53%).
- HQ: USA 84, China 41, EU/UK/EFTA 41, Japan 10, Canada 8, South Korea 6; 114 not recorded.

## Example (jq)

    curl -s https://pirahansiah.com/farshid/downloads/robot-companies.json \
      | jq '.companies[] | select(.layer=="Evaluation and testing") | {name, headquarters, working_on_now}'

## Attribution

Credit "Dr. Farshid Pirahansiah" with a link to https://pirahansiah.com/notes/robot-companies/ ; facts are from makerobotsuseful.com/map (snapshot 23 Dec 2026). Licence: CC BY 4.0 for the compilation.
