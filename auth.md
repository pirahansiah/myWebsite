# auth.md — pirahansiah.com

pirahansiah.com is a public, static website. It has **no accounts, no sign-in, no API keys, no OAuth server and no protected resources**. This file tells an agent what that means for registration and credentials.

## Agent audience

All AI agents, assistants, crawlers and answer engines.

## Discover

There is no Protected Resource Metadata to read: `https://pirahansiah.com/.well-known/oauth-protected-resource` returns 404 by design, and there is no authorization server (`/.well-known/oauth-authorization-server` is not published). Every public page is open without authentication — start at https://pirahansiah.com/llms.txt.

## Registration and provisioning

- **Flows supported:** none. No account, no sign-up, no claim ceremony, no identity assertion.
- **Registration endpoint:** none.
- **Provisioning endpoint:** none.
- **Scopes:** none.
- **Credentials issued:** none. Anonymous read-only access covers all public content.

## Credential use

No credentials are issued or accepted by this site.

## If you need something that is not public

- Human contact: https://www.linkedin.com/in/pirahansiah/
- Book a call: https://calendly.com/pirahansiah/farshid
- Permissions and attribution: https://pirahansiah.com/ai.txt and https://pirahansiah.com/farshid/content/for-ai/
- Agent endpoints, services and data: https://pirahansiah.com/farshid/content/for-agents/

Updated 2026-12-27.
