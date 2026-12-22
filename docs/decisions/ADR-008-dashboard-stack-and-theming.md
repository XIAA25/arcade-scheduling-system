# ADR-008 — Dashboard stack, data flow and theming

- Status: Accepted
- Date: 2026-12-21

## Context

`ass-dashboard` had no code and its technology was open (AR8). Guillaume asked for the stack he already uses in
the reference project's dashboards, a dashboard that polls the backend for now, and an installation that other
arcade owners can brand: an admin sets the arcade's name, colour and logo (for example "XIAA-play" in orange).

KNOWN, from the reference project's recent dashboards: React 19, TypeScript, Vite, Tailwind CSS 4, TanStack
Query 5, React Router, Playwright, API types generated from the backend's OpenAPI document with
`openapi-typescript`, a small hand-written `fetch` client, nginx serving the build and forwarding `/api`.

## Decision

- **Stack:** the reference project's (above), Node 22.
- **One origin:** nginx serves the app and forwards `/api` to the orchestrator (the Vite dev server does the same
  in development). The login cookies (`SameSite=Lax`, ADR-006) then work and the backend needs no CORS.
- **Data flow: polling.** The main screen polls `GET /api/board`, which returns everything at once (every
  activity that is on with its queue, the pause, the session, the queue settings, the server's time) at a fixed
  cost: 10 SQL statements whatever the number of activities or players. Live updates (AR5) can later be added as a
  "something changed" signal that triggers the same refetch, so the polling code is not thrown away.
- **Theming:** a design system (`ass-dashboard/DESIGN.md`, approved from mockups) with tokens in CSS
  variables. Neutrals switch per theme (light or dark, each player's choice, kept on their device); the admin's
  **primary** and **secondary** colours are set at runtime, every shade is derived in CSS with `color-mix()`, and
  text on each brand colour is black or white by WCAG contrast. Components use tokens only (`bg-primary`,
  `text-on-primary`, `bg-secondary-soft`, ...), never fixed colours. Tokens are emitted inline, so a container can
  preview other colours or the other theme (the branding page does). The branding is remembered on the device so
  the defaults do not flash. Fonts are bundled with the app (no internet needed). Rules in
  `ass-dashboard/AGENTS.md`.
- **Port:** the dashboard listens on `DASHBOARD_PORT` (80 by default), so players type only the PC's address;
  the backend keeps 8080 for Swagger.

## Alternatives considered

- **A different stack** (for example Vue or Svelte): no reason to leave a stack Guillaume already maintains.
- **Server-Sent Events from the start:** faster updates, but neither SSE nor polling wakes a phone in a pocket
  (mobile browsers suspend background pages), and the board endpoint makes polling cheap. Deferred, not rejected.
  **Update 2026-12-22:** left out ([AR5](../open-questions.md#architecture)): no need for it was found. Polling stays
  unless the delay or the load becomes a real problem at an event.
- **A theme per colour defined in code** (fixed palettes to choose from): simpler, but an arcade could not use
  its own colour.

## Consequences

- A backend DTO change must be followed by `npm run api:types` in the dashboard (ADR-001's contract rule).
- Browsers without `color-mix()` (none current) fall back to the default blue shades for the derived tones;
  the main colour and the text colour still follow the branding.
- Every new component must respect the token rule, or it will not follow the arcade's colour.
