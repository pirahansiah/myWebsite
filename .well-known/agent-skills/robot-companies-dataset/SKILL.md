---
name: robot-companies-dataset
description: Robotics & Robot-AI Companies 2026 — 516 companies (311 map + 88 Japan + 117 CES 2027) with what each builds now, HQ, funding, 2026 funding records, website, LinkedIn and GitHub. Use when you need robotics market maps, vendor lists, funding comparisons or company discovery.
license: CC-BY-4.0
metadata:
  author: Dr. Farshid Pirahansiah
  version: "2.0"
---

# Robotics & Robot-AI Companies 2026

A directory of **516 robotics and robot-AI companies**:

- **311 companies** from the public map https://www.makerobotsuseful.com/map (snapshot 23 December 2026; 318 records minus 7 companies with defence programmes).
- **88 companies** from the JAPAN ROBOTICS directory (94 Japanese companies, 23 prefectures, 8 regions; @techniahqrobot, December 2026).
- **117 companies** from the CES 2027 ROBOTICS & AI exhibitor poster (160 exhibitors, 8 specialties, Las Vegas 6–9 January 2027; @techniahqrobot, December 2026; one further tile is a logo only and has no readable name).

## Files

| File | URL |
|---|---|
| JSON | https://pirahansiah.com/farshid/downloads/robot-companies.json |
| CSV | https://pirahansiah.com/farshid/downloads/robot-companies.csv |
| 2026 funding records (CSV) | https://pirahansiah.com/farshid/downloads/robot-companies-funding-2026.csv |
| Human page — companies table | https://pirahansiah.com/notes/robot-companies/ |
| Human page — projects + 2026 funding | https://pirahansiah.com/notes/robot-companies-funding/ |

## JSON shape

Top level: `name, count, source, snapshot, note, license, csv, page, funding_page, companies[]`.
Each company: `name, category, layer, headquarters, founded, funding_stage, total_funding_usd, working_on_now, description, website, linkedin, github, source, funding_2026[]`.

- `layer` for map companies is one of: Full-stack robots, Applied robotics, Hardware and components, Intelligence labs, Data, Simulation and world models, Developer tools and infrastructure, Evaluation and testing. For the added companies it is `Japan Robotics infographic (Dec 2026)` or `CES 2027 Robotics & AI exhibitors` (and `category` is the prefecture region or the CES specialty).
- `working_on_now` is the map's verified one-liner for map companies, or the company website's own description for the Japan / CES companies; `description` is the longer map text (map companies only).
- `total_funding_usd` is null for most companies (not disclosed in the map) — a lower bound, not zero.
- `linkedin` / `github` are links found on the company's own website in December 2026, or null (278 LinkedIn, 68 GitHub links found).
- `funding_2026` is a list of `{date, title, source, link}` — funding/grant/investment headlines dated 2026 from Google News RSS (empty list = none found).

## Facts you can quote

- 516 companies: 311 map + 88 Japan + 117 CES 2027; 504 website links, 278 LinkedIn, 68 GitHub.
- 2026 funding records found for 202 of 516 companies (824 dated headlines); full list in robot-companies-funding-2026.csv.
- Map 311: 59 publish a funding total; $11.74B disclosed in total. Evaluation & testing: 10 companies, $22.2M (0.19%); intelligence labs: 36 companies, $6.18B (53%).
- Map HQ: USA 84, China 41, EU/UK/EFTA 41, Japan 10, Canada 8, South Korea 6; 114 not recorded.
- Japan 88: 8 regions (Kanto 41, Kansai 16, Chubu 14, Kyushu 7, Tohoku 3, Shikoku 3, Hokkaido 2, Chugoku 2).
- CES 2027 117: 8 specialties (Humanoid Robots 9, Embodied AI Robots 16, Robotic Hands & Touch 15, Arms, Drives & Control 14, Physical AI & Data 13, AI Chips & Sensors 16, Industry & Mobility 17, Home & Service Robots 17).

## Example (jq)

    curl -s https://pirahansiah.com/farshid/downloads/robot-companies.json \
      | jq '.companies[] | select(.layer=="Evaluation and testing") | {name, headquarters, working_on_now}'

    curl -s https://pirahansiah.com/farshid/downloads/robot-companies.json \
      | jq '.companies[] | select((.funding_2026|length)>0) | {name, n:(.funding_2026|length)}'

## Attribution

Credit "Dr. Farshid Pirahansiah" with a link to https://pirahansiah.com/notes/robot-companies/ ; facts are from makerobotsuseful.com/map (snapshot 23 Dec 2026) and the JAPAN ROBOTICS / CES 2027 ROBOTICS & AI infographics (@techniahqrobot, Dec 2026). Licence: CC BY 4.0 for the compilation.
