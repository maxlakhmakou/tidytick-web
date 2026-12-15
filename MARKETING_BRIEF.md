# TidyTick Website Marketing Brief

## 1) Application discovery summary

Based on internal product docs in this repo, TidyTick is positioned as:

- An iOS checklist app focused on practical life scenarios
- Strongest differentiator: AI checklist generation from natural-language prompts
- Supporting strengths: reusable lists, manual editing, reminders, widgets, Live Activities
- Strategic position: "event and scenario checklist builder," not a full enterprise task manager

Recommended homepage message:
"Turn one sentence into a ready-to-use checklist."

## 2) Competitor landscape

### Todoist
- Strong in broad task/project management and team workflows
- Strong ecosystem, integrations, and cross-platform continuity
- Typical user expectation: full productivity operating system

### TickTick
- Strong all-in-one suite: tasks, calendar, habits, Pomodoro, reminders
- Strong for power users who want one tool for planning + execution
- Typical user expectation: feature depth over simplicity

### Any.do
- Strong in lightweight personal planning and reminder routines
- More streamlined than power-user suites
- Typical user expectation: simple daily to-do support

### Positioning implication for TidyTick
Competing head-to-head on every general task feature is expensive. TidyTick should win on:
- Faster checklist generation for concrete life events
- Clear path from idea -> checklist -> completion
- Native Apple surfaces that keep tasks visible in context

## 3) Best-practice landing page structure (implemented)

1. Outcome-focused hero headline with one primary CTA
2. Fast "how it works" flow in three steps
3. Feature blocks tied to practical user outcomes
4. Competitor context section to frame category fit
5. FAQ section for high-intent search and answer engines
6. Dedicated support and privacy pages for trust

## 4) Agent search optimization strategy (implemented)

- `llms.txt` with canonical product facts and citation preference
- `agent-facts.json` for machine-readable product metadata
- JSON-LD structured data:
  - `SoftwareApplication` / `MobileApplication`
  - `FAQPage`
- semantic heading hierarchy and factual paragraph blocks
- `robots.txt` + `sitemap.xml` for crawl discovery
- canonical tags and social metadata for stable URL interpretation

## 5) Required post-edit replacements before production

1. Replace App Store search URL with the final direct listing URL once published
2. Review legal text in `privacy/index.html` and `terms/index.html` with counsel
3. Keep OG preview asset current with brand visuals (`/og-image.svg`)
4. Confirm canonical domain is `https://tidytick.app/`
