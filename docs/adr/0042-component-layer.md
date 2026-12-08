# ADR-0042: Component layer: shadcn/ui (on Tailwind)

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Frontend

| Option | Pros | Cons |
| --- | --- | --- |
| **shadcn/ui: components copied into the project, built on Radix primitives and Tailwind (chosen)** | Code owned by the project, fully editable; accessible primitives; consistent look from day one; very widespread, well known by agents | Copied code is ours to maintain; upstream fixes are pulled manually |
| React Aria Components (Adobe) + Tailwind | Best-in-class accessibility and internationalization; unstyled, styled with Tailwind | All visual styling to write; larger API |
| Headless UI (Tailwind Labs) + Tailwind | Made by the Tailwind team; small and simple | Few components; styling to write |
| daisyUI (Tailwind plugin) | Ready-made class names (`btn`, `card`), themes, very fast to start | CSS only: interactive behavior and accessibility of dialogs, menus or comboboxes must be added separately |

**Justification.** shadcn/ui gives a clean, accessible default without locking the project into a library: any component can be reshaped. It also has the largest ecosystem of examples and blocks (login, settings, dashboards) that match the default pages.

**Discussion.**

- **The copy-in model.** shadcn/ui is not installed as a dependency: a CLI copies each component's source into `components/ui/`. Upgrades are therefore not automatic; the CLI can show the difference with the upstream version, and each component is updated deliberately. In return, no library release can break or restyle the UI unexpectedly.
- **What comes from where.** Behavior and accessibility (focus management, keyboard navigation, ARIA attributes) come from the underlying primitives; the look comes from Tailwind classes and CSS variables for colors, radius and fonts, which makes theming and dark mode a matter of changing variables.
- **Coverage.** Buttons, forms, dialogs, menus, tables, toasts, tabs and ready-made blocks (login, settings, dashboards) cover the default pages. Complex widgets (date range pickers, rich comboboxes) are thinner; React Aria Components is stronger there and can be mixed in for a specific widget.
- **When React Aria would win.** Products with heavy internationalization (right-to-left languages, localized dates) or strict accessibility requirements; its cost is writing all the styling.
- **Why not daisyUI.** It is quick for static pages but leaves the hard part (accessible interactive behavior) to the developer.
- **Agents.** shadcn/ui's patterns are among the most represented in public code, so agents produce consistent components with little guidance.
- **Limits.** Accessible primitives do not guarantee an accessible composition (labels, focus order, error announcements), so keyboard and focus behavior is covered by tests. Copied components still depend on Radix and other packages, whose upgrades can change behavior; upstream fixes are reviewed periodically.

**Depends on:** ADR-0026.
