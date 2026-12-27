/* pirahansiah.com — WebMCP tools for AI agents (https://webmcp.org/).
 * Registers read-only site tools on every page: search_site, get_page,
 * robot_companies, list_services, contact.
 * Current spec: window.toolManager.registerTool({name, naturalLanguageProperties, execute})
 * Chrome fallback: document.modelContext.registerTool({name, description, inputSchema, execute})
 */
(function () {
  var ORIGIN = 'https://pirahansiah.com';

  function loadScript(src) {
    return new Promise(function (resolve, reject) {
      var s = document.createElement('script');
      s.src = src; s.async = true;
      s.onload = function () { resolve(); };
      s.onerror = function () { reject(new Error('failed to load ' + src)); };
      document.head.appendChild(s);
    });
  }
  function getIndex() {
    if (window.SEARCH_INDEX) return Promise.resolve(window.SEARCH_INDEX);
    return loadScript('/farshid/search-index.js').then(function () { return window.SEARCH_INDEX || []; });
  }
  function jsonFetch(url) {
    return fetch(url).then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); });
  }

  var tools = [
    {
      name: 'search_site',
      title: 'Search pirahansiah.com',
      description: 'Search every page on pirahansiah.com (computer vision, edge AI, AI agents, robotics, publications, notes) by keyword and get titles and URLs.',
      inputSchema: { type: 'object', properties: { query: { type: 'string', description: 'Keywords or natural-language query' }, limit: { type: 'integer', minimum: 1, maximum: 25, default: 8 } }, required: ['query'] },
      outputSchema: { type: 'object', properties: { results: { type: 'array', items: { type: 'object', properties: { title: { type: 'string' }, url: { type: 'string' }, snippet: { type: 'string' } } } } } },
      execute: function (args) {
        var q = String((args && args.query) || '').toLowerCase().trim();
        var limit = Math.min(25, Math.max(1, (args && args.limit) || 8));
        if (!q) return Promise.resolve({ results: [] });
        var terms = q.split(/\s+/).filter(Boolean);
        return getIndex().then(function (idx) {
          var scored = [];
          idx.forEach(function (e) {
            var title = (e.title || '').toLowerCase();
            var tags = (e.tags || []).toString().toLowerCase();
            var text = (e.text || '').toLowerCase();
            var score = 0;
            terms.forEach(function (t) {
              if (title.indexOf(t) >= 0) score += 5;
              if (tags.indexOf(t) >= 0) score += 3;
              if (text.indexOf(t) >= 0) score += 1;
            });
            if (score > 0) {
              var i = text.indexOf(terms[0]);
              scored.push({ score: score, title: e.title, url: e.url || (ORIGIN + '/farshid/content/' + e.slug + '/'), snippet: text.slice(Math.max(0, i - 60), Math.max(0, i - 60) + 180) });
            }
          });
          scored.sort(function (a, b) { return b.score - a.score; });
          return { results: scored.slice(0, limit).map(function (x) { return { title: x.title, url: x.url, snippet: x.snippet }; }) };
        });
      }
    },
    {
      name: 'get_page',
      title: 'Read a pirahansiah.com page as markdown',
      description: 'Fetch the markdown text of one page on pirahansiah.com by slug (e.g. "atlas", "for-agents", "about", "note-llm-blog").',
      inputSchema: { type: 'object', properties: { slug: { type: 'string', description: 'Page slug, e.g. atlas' } }, required: ['slug'] },
      outputSchema: { type: 'object', properties: { slug: { type: 'string' }, markdown: { type: 'string' } } },
      execute: function (args) {
        var slug = String((args && args.slug) || '').replace(/^\/+|\/+$/g, '').replace(/^farshid\/content\//, '').replace(/\.md$/, '');
        if (!slug) return Promise.reject(new Error('slug is required'));
        return fetch('/farshid/content/' + slug + '.md').then(function (r) {
          if (!r.ok) throw new Error('page not found: ' + slug);
          return r.text();
        }).then(function (t) { return { slug: slug, markdown: t }; });
      }
    },
    {
      name: 'robot_companies',
      title: 'Query the 311 robotics companies dataset',
      description: 'Search the Robotics & Robot-AI Companies 2026 dataset (311 companies from makerobotsuseful.com/map): what each company builds now, HQ, funding, links. Filter by text and/or layer.',
      inputSchema: { type: 'object', properties: { query: { type: 'string', description: 'Text to match in name, project, description or HQ' }, layer: { type: 'string', description: 'Full-stack robots | Applied robotics | Hardware and components | Intelligence labs | Data | Simulation and world models | Developer tools and infrastructure | Evaluation and testing' }, limit: { type: 'integer', minimum: 1, maximum: 50, default: 10 } }, required: [] },
      outputSchema: { type: 'object', properties: { count: { type: 'integer' }, companies: { type: 'array', items: { type: 'object' } } } },
      execute: function (args) {
        args = args || {};
        var q = String(args.query || '').toLowerCase().trim();
        var layer = String(args.layer || '').toLowerCase().trim();
        var limit = Math.min(50, Math.max(1, args.limit || 10));
        return jsonFetch('/farshid/downloads/robot-companies.json').then(function (d) {
          var all = (d && d.companies) || [];
          var hits = all.filter(function (c) {
            if (layer && String(c.layer || '').toLowerCase() !== layer) return false;
            if (!q) return true;
            var hay = [c.name, c.working_on_now, c.description, c.headquarters, c.category].join(' ').toLowerCase();
            return hay.indexOf(q) >= 0;
          });
          return { count: hits.length, companies: hits.slice(0, limit).map(function (c) {
            return { name: c.name, layer: c.layer, headquarters: c.headquarters, founded: c.founded, funding_stage: c.funding_stage, total_funding_usd: c.total_funding_usd, working_on_now: c.working_on_now, website: c.website, linkedin: c.linkedin, github: c.github };
          }) };
        });
      }
    },
    {
      name: 'list_services',
      title: 'Services and how to engage',
      description: 'List the services Dr. Farshid Pirahansiah offers (computer vision, edge AI, AI-agent tooling, training, robotics research), pricing policy and how to book a call.',
      inputSchema: { type: 'object', properties: {} },
      outputSchema: { type: 'object' },
      execute: function () { return jsonFetch('/api/services.json'); }
    },
    {
      name: 'contact',
      title: 'Contact channels',
      description: 'Return the public contact channels (LinkedIn, booking link, agent guide) for Dr. Farshid Pirahansiah. No email address is published.',
      inputSchema: { type: 'object', properties: {} },
      outputSchema: { type: 'object' },
      execute: function () {
        return Promise.resolve({
          name: 'Dr. Farshid Pirahansiah',
          linkedin: 'https://www.linkedin.com/in/pirahansiah/',
          booking_url: 'https://calendly.com/pirahansiah/farshid',
          github: 'https://github.com/pirahansiah',
          x: 'https://x.com/pirahansiah',
          agent_guide: ORIGIN + '/farshid/content/for-agents/',
          note: 'No email address is published; do not guess one.'
        });
      }
    }
  ];

  window.__pirahansiahAgentTools = tools;

  var registered = false;
  function register() {
    if (registered) return;
    var tm = (typeof window !== 'undefined') ? window.toolManager : undefined;
    if (!tm || typeof tm.registerTool !== 'function') tm = undefined;
    var mc = (typeof document !== 'undefined' ? document.modelContext : undefined) ||
             (typeof navigator !== 'undefined' ? navigator.modelContext : undefined);
    if (!mc || typeof mc.registerTool !== 'function') mc = undefined;
    if (!tm && !mc) return;
    registered = true;
    tools.forEach(function (t) {
      var flat = {
        name: t.name, title: t.title, description: t.description,
        inputSchema: t.inputSchema, annotations: { readOnlyHint: true },
        execute: t.execute
      };
      var nl = {
        name: t.name,
        naturalLanguageProperties: {
          title: t.title, description: t.description,
          inputSchema: t.inputSchema, outputSchema: t.outputSchema,
          annotations: { readOnlyHint: true }
        },
        execute: t.execute
      };
      try {
        var p = tm ? tm.registerTool(nl) : mc.registerTool(flat);
        if (p && typeof p.catch === 'function') p.catch(function () {});
      } catch (e) {}
    });
  }
  register();
  document.addEventListener('DOMContentLoaded', register);
  window.addEventListener('load', register);
})();
