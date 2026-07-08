# [Project name]

_Replace the heading above with the project's name, and this line with one sentence describing what this app does for users._

## Run & Operate

- `pnpm --filter @workspace/api-server run dev` — run the API server (port 5000)
- `pnpm run typecheck` — full typecheck across all packages
- `pnpm run build` — typecheck + build all packages
- `pnpm --filter @workspace/api-spec run codegen` — regenerate API hooks and Zod schemas from the OpenAPI spec
- `pnpm --filter @workspace/db run push` — push DB schema changes (dev only)
- Required env: `DATABASE_URL` — Postgres connection string

## Stack

- pnpm workspaces, Node.js 24, TypeScript 5.9
- API: Express 5
- DB: PostgreSQL + Drizzle ORM
- Validation: Zod (`zod/v4`), `drizzle-zod`
- API codegen: Orval (from OpenAPI spec)
- Build: esbuild (CJS bundle)

## Where things live

- `artifacts/powersheds-site/index.html` — собранная главная прототипа ГК «НХЛ» (генерируется, руками не править)
- `artifacts/powersheds-site/index.orig.html` — нетронутый слепок powersheds.com (источник сборки)
- `artifacts/powersheds-site/nhl-build/transform.py` — все контентные замены; запуск из папки powersheds-site: `python3 nhl-build/transform.py` (index.orig.html → index.html)
- `artifacts/powersheds-site/nhl-build/products.json` — товары с gk-nhl.ru для вкладок «Популярное оборудование»
- `artifacts/powersheds-site/public/assets/js/nhl.js` — анимации и интерактив (hero-слайдер, scroll-fill, marquee, табы, мегаменю)
- `artifacts/powersheds-site/public/assets/css/nhl.css` — шрифты с кириллицей (Inter/Unbounded), оранжевый акцент НХЛ
- `artifacts/powersheds-site/public/assets/images/nhl/` — медиа gk-nhl.ru (лого, фото, бренды, товары)
- `docs/TZ-gk-nhl-adaptation.md` — ТЗ на адаптацию
- Запуск сайта: `PORT=5173 BASE_PATH=/ pnpm --filter @workspace/powersheds-site run dev`

## Architecture decisions

_Populate as you build — non-obvious choices a reader couldn't infer from the code (3-5 bullets)._

## Product

_Describe the high-level user-facing capabilities of this app once they exist._

## User preferences

_Populate as you build — explicit user instructions worth remembering across sessions._

## Gotchas

_Populate as you build — sharp edges, "always run X before Y" rules._

## Pointers

- See the `pnpm-workspace` skill for workspace structure, TypeScript setup, and package details
