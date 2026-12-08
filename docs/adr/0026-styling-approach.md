# ADR-0026: Styling approach: Tailwind CSS

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Frontend

| Option | Pros | Cons |
| --- | --- | --- |
| **Tailwind CSS, utility-first (chosen)** | Styles next to the markup; design tokens (spacing, colors) built in; unused CSS removed at build; no class naming; dark mode and responsive variants built in; very common | Long class lists in JSX; a vocabulary to learn |
| CSS Modules | Plain CSS, scoped per component; no new syntax | Naming and tokens to organize by hand; styles in a separate file |
| CSS-in-JS: runtime (styled-components, Emotion) or zero-runtime (Panda CSS, vanilla-extract) | Styles in TypeScript, typed themes | Runtime libraries cost performance and have lost momentum (styled-components entered maintenance mode in 2025); zero-runtime ones are less widespread |

**Justification.** Tailwind gives consistent spacing, color and typography scales by default and keeps styling local to each component, which keeps changes local. Default tokens help but guarantee neither visual consistency nor accessibility; those still need design rules and tests. It is also the base of the component layer chosen in ADR-0042.

**Discussion.** The two choices are separate: Tailwind decides how styles are written, ADR-0042 decides where ready-made components come from. Full component kits with their own styling system (MUI, Mantine) answer both at once; they are fast for admin-style screens but impose their look and theming model. They can technically coexist with Tailwind, at the cost of two sets of styling conventions.
