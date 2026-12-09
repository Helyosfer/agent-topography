# User-level MCP servers

These live in the Claude app's connector and MCP settings, not in a project file. Most need a sign-in, and **the user** signs in. An agent only checks whether each is connected and, if one is missing, tells the user which screen to add it from.

| MCP | What for | Note |
|---|---|---|
| Blender | Modeling, Poly Haven / Sketchfab assets | Blender must be installed; the add-on connection is enabled on the Blender side |
| context7 | Up-to-date library and engine docs | No sign-in |
| Playwright + built-in browser | Reading pages, checking web UIs | Ships with the app |
| Paper search | Literature search | Only numbers, pages and citations are taken; no text is copied |
| Cloud storage connector | Large source folders | Sign-in by the user |
| Scheduled tasks | Resume after a limit resets, successor sessions | Ships with the app |

**Deliberately not installed:** GitHub MCP (`gh` is enough), paid voice-generation MCPs, sound libraries that need an API key, immature language-server MCPs, unused source managers.
