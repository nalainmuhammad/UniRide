# UniRide interface design — 27 October 2026

The current interface follows the user's navy/blue palette. It replaces the
earlier green/cream iteration. Public pages introduce the journey; operational
screens prioritise clear actions, readable records, and persistent feedback.

| Colour | Exact value | Use |
|---|---|---|
| Deep Navy | #000926 | Sidebar, headings, text, sign-in story |
| Sapphire | #0F52BA | Primary actions, links, active navigation, route line |
| Ice Blue | #D6E6F3 | Welcome banner and illustrated journey |
| Powder Blue | #A6C5D7 | Field borders, supporting lines, map details |
| White | #FFFFFF | Forms, cards, tables, primary page surface |

Derived pale blues separate table headers and page backgrounds. Red and amber
are reserved for errors and delayed/pending states; written labels convey the
same meaning without depending on colour.

## Research and translation into UniRide

- [Apple homepage](https://www.apple.com/): inspected the actual page and its
  compact navigation, large focal heading, generous spacing, and restrained
  paired calls to action. UniRide uses those principles with its own route
  illustration and transport-specific copy.
- [Samsung homepage](https://www.samsung.com/us/): reviewed the navigation and
  large campaign sections; adopted clear hierarchy and rounded action controls.
  Product illustrations, brand marks, and proprietary assets were not copied.
- [Animated Tabs on 21st.dev](https://preview.21st.dev/%40educalvolpz/components/animated-tabs):
  reference for a moving selected background and keyboard navigation.
- [21st.dev motion primitives](https://preview.21st.dev/%40ibelick/library/motion-primitives):
  reference for small in-view reveals and content transitions.

The selected animation ideas are implemented locally in Motion.tsx and CSS.
No third-party component source was copied; no new animation runtime is required.
The sidebar highlight follows measured button bounds, tabs use arrow/Home/End
keyboard controls, and below-fold sections reveal once as they enter view.
The illustrated route draws once. There are no auto-playing carousels, cursor
trails, or animations that delay a form or transaction.

## Screens and interaction

- Landing: centred introduction, original SVG route diagram, actual database
  network counts, three journey steps, student/driver/office tabs, and campus map.
- Workspaces: navy sidebar grouped by purpose, white toolbar, ice-blue greeting,
  database-backed metrics, attendance history, role-specific actions.
- Data entry: labelled fields, native modal focus containment, Escape dismissal,
  visible API errors, confirmation after persistence, and busy/disabled controls.
- Navigation: sidebar section survives refresh and supports browser back/forward.
  Public mobile navigation exposes the same destinations as desktop.
- Tables scroll horizontally on narrow screens; navigation collapses below 850px.
  Layout adjusts again below 700px. The sign-in form stays uncluttered on phones.

System fonts avoid network font dependencies. The original SVG artwork is local.
OpenStreetMap tiles require internet connectivity. Maps explicitly label old
positions and synthetic/simulated sources. A schematic map is not road navigation.

Reduced motion disables reveals, drawing, and transitions while preserving all
content. Focus rings, skip links, accessible dialog titles, and status text are
included. These design checks are not a claim of a complete WCAG conformance audit.

Active styling: [`frontend/src/app/globals.css`](file:///D:/UniRide_Project/frontend/src/app/globals.css) (forms, tables, responsive layouts)
and [`frontend/src/app/experience.css`](file:///D:/UniRide_Project/frontend/src/app/experience.css) (brand and page composition). Components: `PublicHeader`,
`JourneyVisual`, `Motion`, `Workspace`, `RoutePlannerPanel`, `AnalyticsPanel`, `RecordManager`, and role-specific dialogs.
Unused legacy prototype styles and components have been removed during codebase refactoring.
