# DotcomSeekr Web Dashboard

The web dashboard modernises the legacy desktop experience with a responsive React + Vite application. It pairs with the existing Node API for domain discovery, Supabase for authentication, and Stripe for subscription management.

## Getting started

```bash
cd web
npm install
cp .env.example .env.local # fill in secrets
npm run dev
```

The app expects the Node API and Supabase services to be available. Update the `.env.local` file with the correct endpoints and keys:

| Variable | Description |
| --- | --- |
| `VITE_SUPABASE_URL` | Supabase project URL. |
| `VITE_SUPABASE_ANON_KEY` | Supabase public anon key. |
| `VITE_STRIPE_PUBLIC_KEY` | Stripe publishable (test) key. |
| `VITE_API_BASE_URL` | Base URL for the existing Node API (e.g. `http://localhost:3001`). |

## Available scripts

| Command | Description |
| --- | --- |
| `npm run dev` | Start the Vite development server. |
| `npm run build` | Create a production build. |
| `npm run preview` | Preview the production build locally. |
| `npm run lint` | Run ESLint with the project rules. |
| `npm run test` | Execute unit tests with Jest and Testing Library. |
| `npm run e2e` | Run Playwright end-to-end tests (requires `npm run dev` in another terminal). |

## Features

- Supabase Auth UI with session persistence and route protection.
- Domain search powered by the Node API with registrar filtering, exports, and hotkeys.
- Live activity log fed by the API event stream, mirroring the desktop log cards.
- Stripe subscription gating with checkout and billing portal shortcuts.
- Responsive layout with Tailwind CSS, dark mode, and mobile toggles for the sidebar and log panel.

## Testing & quality

- Unit tests live under `src/**/*.test.tsx` and are executed via Jest.
- End-to-end journeys are covered with Playwright in `tests/e2e`.
- Tailwind, ESLint, and Prettier are included to maintain code consistency.

Run the full suite during development:

```bash
npm run lint
npm run test
npx playwright install
npm run e2e
```

## Accessibility & shortcuts

- Keyboard focus states and ARIA labelling support screen readers out of the box.
- Global hotkeys:
  - `Ctrl/Cmd + E` to export search results.
  - `Ctrl/Cmd + C` to copy registrar email addresses.
- Buttons expose accessible names for assistive technologies and can be operated via keyboard.
