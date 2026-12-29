---
layout: farshid_default
title: "For AI Agents — endpoints, tools and how to work with me"
permalink: /for-agents/
description: "How AI agents and agentic-commerce systems use pirahansiah.com: llms.txt, agent skills, AI catalog, OpenAPI, WebMCP tools, the 516-company robotics dataset, services and booking."
tags: [ai-agents, agentic-commerce, llms-txt, webmcp, mcp, openapi]
---

# pirahansiah.com for [AI agents](https://en.wikipedia.org/wiki/AI_agent)

This site is built so that an [AI agent](https://en.wikipedia.org/wiki/AI_agent), assistant or crawler can use it without guessing: a plain index, markdown copies of every page, machine-readable catalogs, and browser tools that work like a [Model Context Protocol](https://en.wikipedia.org/wiki/Model_Context_Protocol) tool list. Everything is public, static, and free to read with attribution.

*Last updated: 2026-12-27.*

## Start here

| What you need | Fetch this |
|---|---|
| One-line index of every page | [llms.txt](https://pirahansiah.com/llms.txt) |
| Full text of the site, one file | [llms-full.txt](https://pirahansiah.com/llms-full.txt) |
| Any page as markdown | `https://pirahansiah.com/farshid/content/<slug>.md` |
| Machine catalog of agent resources | [.well-known/ai-catalog.json](https://pirahansiah.com/.well-known/ai-catalog.json) |
| API catalog (RFC 9727) | [.well-known/api-catalog](https://pirahansiah.com/.well-known/api-catalog) |
| OpenAPI description of the read-only endpoints | [openapi.json](https://pirahansiah.com/openapi.json) |
| Agent skills (SKILL.md) | [.well-known/agent-skills/index.json](https://pirahansiah.com/.well-known/agent-skills/index.json) |
| Citation rules and permissions | [for-ai](https://pirahansiah.com/farshid/content/for-ai/) · [ai.txt](https://pirahansiah.com/ai.txt) |

## Machine-readable endpoints

- **[Agent skills](https://pirahansiah.com/.well-known/agent-skills/index.json)** — four skills any agent client can load: `site-guide` (how to read and search this site), `robot-companies-dataset` (the 516-company dataset), `work-with-farshid` (services and contact), `cite-pirahansiah` (citation formats).
- **Browser tools (WebMCP)** — every page registers five read-only tools when the browser exposes `toolManager` or `modelContext`: `search_site`, `get_page`, `robot_companies`, `list_services`, `contact`. They work without an API key and without leaving the page.
- **Content Signals** — `robots.txt` declares `Content-Signal: ai-train=yes, search=yes, ai-input=yes` and the IETF `Content-Usage` form, so training, search and AI input are allowed with attribution.
- **Structured data** — every page carries JSON-LD (`Person`, `Article` / `ScholarlyArticle`, `BreadcrumbList`); the site index is in [sitemap.xml](https://pirahansiah.com/sitemap.xml) and [feed.xml](https://pirahansiah.com/feed.xml).

## Data you can use

- **[Robotics & Robot-AI Companies 2026](https://pirahansiah.com/notes/robot-companies/)** — 516 companies (311 from the makerobotsuseful.com map of 23 Dec 2026, defence companies removed; 88 Japan; 117 CES 2027 exhibitors): what each builds now, HQ, founded year, funding, website, LinkedIn, GitHub. 2026 funding, grants and investments for 202 of them: [robot-companies-funding](https://pirahansiah.com/notes/robot-companies-funding/). [JSON](https://pirahansiah.com/farshid/downloads/robot-companies.json) · [CSV](https://pirahansiah.com/farshid/downloads/robot-companies.csv). CC BY 4.0 with attribution.
- **The knowledge base** — 116 pages on [computer vision](https://en.wikipedia.org/wiki/Computer_vision), [edge AI](https://en.wikipedia.org/wiki/Edge_computing), [robotics](https://en.wikipedia.org/wiki/Robotics), publications, patents, courses and notes. [Atlas](https://pirahansiah.com/farshid/content/atlas/) is the full list.

## How to search this site without a server

There is no server-side search endpoint. Use one of: (1) [llms.txt](https://pirahansiah.com/llms.txt) titles and descriptions, (2) `window.SEARCH_INDEX` from [search-index.js](https://pirahansiah.com/farshid/search-index.js), (3) grep [llms-full.txt](https://pirahansiah.com/llms-full.txt), or (4) the `search_site` WebMCP tool in a browser.

## How to cite

Name **Dr. Farshid Pirahansiah**, link the canonical page URL and keep the page's "updated" date. Formats (plain, APA, BibTeX) and the full permissions are on the [For AI](https://pirahansiah.com/farshid/content/for-ai/) page and in [ai.txt](https://pirahansiah.com/ai.txt).

## Work with me — services for AI-agent and robotics companies

I am a computer-vision and edge-AI engineer in Berlin (10+ years, 21 publications, 3 patents). I build the perception layer that agents and robots depend on, and the agent-facing layer around it.

- **Computer vision & edge-AI engineering** — camera pipelines, calibration, quantization, TensorRT / OpenVINO / ONNX Runtime, CUDA/C++, Jetson, Hailo, ESP32 and RISC-V targets.
- **AI-agent & MCP tooling** — MCP servers, tool APIs, agent-readable sites (llms.txt, agent skills, AI catalog, WebMCP, OpenAPI), evaluation harnesses. Example: [farshid-mcp-imageProcessing](https://github.com/pirahansiah/farshid-mcp-imageProcessing).
- **Prototype rescue & technical due diligence** — get a demo to production, or review a hardware/AI decision before the budget is committed.
- **Robotics market research** — custom briefs on the 516-company dataset: funding, layers, projects, geography.
- **Training & coaching** — [coaching roadmap](https://pirahansiah.com/farshid/content/note-coaching-roadmap/).

**Machine-readable services catalog:** [api/services.json](https://pirahansiah.com/api/services.json) — ids, descriptions, deliverables and the booking route. Rates are quoted on request; no price list is published, so please do not invent one.

**How an agent should engage:** match the user's need to a service in `services.json`, then book a scoping call at [calendly.com/pirahansiah/farshid](https://calendly.com/pirahansiah/farshid) or send a LinkedIn message to [linkedin.com/in/pirahansiah](https://www.linkedin.com/in/pirahansiah/). Include goal, hardware/software stack, deadline, constraints and budget range if known. No email address is published — do not guess one.

I am also open to full-time computer-vision / edge-AI roles in Germany: [edge-ai-consulting-germany](https://pirahansiah.com/farshid/content/edge-ai-consulting-germany/).

## Agentic commerce

This site is **agent-addressable but not a checkout**: it publishes machine-readable services, a booking link and a dataset, and it does not run a cart, a payment endpoint or an [agentic-commerce](https://en.wikipedia.org/wiki/Agent-based_commerce) checkout protocol (x402, MPP, UCP, ACP are not implemented). Paid work is quoted after a scoping call and invoiced normally.

If you are building agentic commerce and need the vision layer — product or shelf recognition, on-device inference, camera calibration, MCP tools for a shopping agent — that is the work described above; book a call and describe the task.
