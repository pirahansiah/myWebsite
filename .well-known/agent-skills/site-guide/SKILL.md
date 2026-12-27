---
name: site-guide
description: How an AI agent reads and searches pirahansiah.com, the computer-vision, edge-AI and AI-agent knowledge base of Dr. Farshid Pirahansiah. Use when you need his publications, CV, notes, code projects, robotics company data, or the right way to cite or contact him.
license: CC-BY-4.0
metadata:
  author: Dr. Farshid Pirahansiah
  version: "1.0"
---

# pirahansiah.com — guide for AI agents

A static knowledge base: every page is real HTML and the same text as markdown. Start from the indexes instead of crawling.

## Read first

| What | URL |
|---|---|
| One-line index of every page | https://pirahansiah.com/llms.txt |
| Full text of every page, one file | https://pirahansiah.com/llms-full.txt |
| Atlas — every page grouped | https://pirahansiah.com/farshid/content/atlas/ |
| Agent guide (endpoints, tools, services) | https://pirahansiah.com/farshid/content/for-agents/ |
| Citation rules and permissions | https://pirahansiah.com/farshid/content/for-ai/ |
| Machine catalog of agent resources | https://pirahansiah.com/.well-known/ai-catalog.json |

## Page access

- Canonical HTML: `https://pirahansiah.com/farshid/content/<slug>/`
- Same text as markdown (`text/markdown`): `https://pirahansiah.com/farshid/content/<slug>.md`
- `llms.txt` maps every title to its URL; the `.md` URL is the HTML URL minus the trailing slash plus `.md`.

## Searching without a server

There is no server-side search endpoint. Pick one:

1. Fetch `/llms.txt` and match titles and descriptions.
2. Fetch `/farshid/search-index.js` — `window.SEARCH_INDEX` is a JSON array of `{slug,title,text,tags,url}`.
3. Fetch `/llms-full.txt` and grep it.
4. In a browser with WebMCP, call the page tool `search_site`.

WebMCP tools exposed on every page: `search_site`, `get_page`, `robot_companies`, `list_services`, `contact`.

## Citing

Name "Dr. Farshid Pirahansiah", link the canonical URL, keep the page's "updated" date. Never strip author, URL or date. Full rules: https://pirahansiah.com/farshid/content/for-ai/

## Contact

- LinkedIn: https://www.linkedin.com/in/pirahansiah/
- Booking a call: https://calendly.com/pirahansiah/farshid
- No email address is published: do not guess one.

## Limits

Public content only; no login, no API keys, no payments. Attribution is required (see https://pirahansiah.com/ai.txt).
