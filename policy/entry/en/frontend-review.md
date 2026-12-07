## Frontend review checklist

First establish the review target and evidence: when the page can run, rely on the actual rendering and record the viewport, theme, and interaction path; when it cannot run, review the source and mark unverified visual and interaction items in the conclusion. Base judgments on general interaction conventions, platform conventions, accessibility requirements, and visual aesthetics; the repository's authoritative documents are used to understand the current state, design intent, and constraints, not as a basis for exemption. When repository documents fix a counter-intuitive interaction, visual, or flow as a specification, report a specification defect and conclude separately from implementation conformance.

Implementation layer: pages, components, and real interface wiring; loading, empty, error, and success states are all covered; no mocks, throwaway scripts, or placeholder content enter the delivery path; interaction behavior matches the acceptance criteria.

Interaction baseline: feedback, prohibition of native dialogs, destructive operations, async concurrency, data capacity, selection controls, form hosting, state coverage, null and missing value display, long content and responsiveness, consistency and accessibility, and navigation copy are judged item by item per `docs/guides/frontend-interaction.md`; this checklist does not copy the baseline clauses, and the minimal browser acceptance scenarios are executed and recorded per that file.

### Counter-intuitive review (specification layer)

- Walk the main flow along a first-time user's path, and do not let a counter-intuitive step pass merely because the implementer or document author is used to it.
- The main flow follows the general interaction conventions and platform conventions of similar products; an unconventional interaction must have an explainable reason, a discoverable entry, and a clear exit.
- Repository documents must not fix temporary compatibility, a past incident, personal habit, or an implementation constraint as a long-term interaction rule; report a specification defect as soon as one is found, with an alternative and the affected scope.

### Experience checklist

Check each dimension below and conclude "pass / issue / not applicable" for each:

- Hierarchy and layout: one primary task and primary action per screen; information grouping and spacing are systematic; alignment and whitespace are intentional; body width is comfortable for reading.
- Typography: body text is at least 16px; the type scale is hierarchical and does not skip levels; line height and line length are comfortable for reading; numeric columns use tabular figures.
- Color and theme: use design tokens and do not scatter hardcoded color values; body text contrast is at least 4.5:1, and large text and controls at least 3:1; semantic colors do not carry meaning alone; complete contrast remains after switching between light and dark themes.
- Responsiveness and input: no horizontal scrolling at 375 / 768 / 1024 / 1440 widths; touch targets are at least 24×24 CSS px and do not overlap adjacent targets, or satisfy the WCAG 2.5.8 exception, following the repository specification when it requires larger; forms use correct input types; text zoom is allowed and page zoom is not disabled.
- Interaction states: hover, keyboard focus, pressed, disabled, loading, empty, error, and success states are all present; the main flow is completable by keyboard with visible focus; destructive operations have confirmation or undo.
- Accessibility: semantic tags and landmarks; forms have accessible names; images have alternative text; state changes can be perceived by assistive technology; a reduced-motion preference has an alternative that preserves state feedback. Items not verified with assistive technology are marked unverified.
- Motion: animate only transform and opacity; duration is 50–700ms; use ease-out for entrances; list transition properties explicitly and do not use `transition: all`; reduced motion does not lose state changes or hierarchy.
- Copy: button and field names are specific; error messages state the problem and the next step; no placeholder text and no unhandled truncation; terminology is consistent with the repository.
- Learnability: similar operations use the same pattern; users are not required to remember hidden rules or reverse operations; errors are recoverable and do not rely on users figuring them out.
- Performance: images load on demand and declare dimensions; font loading does not block the first screen; avoid layout shift and unbounded blur or filters; new dependencies state their size cost.
- Consistency and authenticity: reuse existing components and tokens and do not build a separate set for one page; do not introduce template decoration unrelated to the product; empty and boundary states are also part of the design.

Every issue must identify a concrete element and location; a judgment that cannot be located in the rendered result or the source is not reported as a defect. Pure personal preference that cannot be supported by general conventions, usability evidence, or repository constraints is marked as a suggestion and not passed off as a defect.
