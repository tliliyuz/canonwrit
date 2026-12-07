# FRONTEND_INTERACTION — Frontend interaction baseline

> English translation of the authoritative Chinese document `docs/guides/frontend-interaction.md` maintained by the governance platform. If the translation and the Chinese original differ, the Chinese original governs.

| Scope | Every consumer repository's frontend UI: action feedback, confirmation and undo, async concurrency, data capacity, selection controls, form hosting, state coverage and field-level null display, long content and responsiveness, consistency and accessibility, navigation and copy |
| Out of scope | Visual style, branding, design tokens, and component-library selection; see each repository's frontend authoritative documents and the `ui-design` material |

This document sets the floor for interaction behavior, with clauses phrased as individually judgeable behaviors, each judgeable as "pass / issue / not applicable". The document is distributed uniformly to all consumer repositories by the governance platform; its text being shared across repositories does not reduce its force for this repository: the interaction acceptance of this repository's frontend changes takes this document as its source of criteria. Thresholds are default floors: a project convention may tighten them; loosening must record the reason in the project's frontend authoritative document and be ruled by the owner. Acceptance criteria for frontend specs must cover the scenarios in this document; browser acceptance follows the managed sections of [DEVELOPMENT](development.md). Product-level foolproofing floor — input validation, error semantics, idempotency, transactions, and config fail-fast — is not in this document; see [PRODUCT_ROBUSTNESS](product-robustness.md).

## 1. Feedback

- Every user action must have an immediate, visible result: show pending while in progress (button disabled or loading), and success visibility and failure visibility when done; silent success, console-only changes, or only changing invisible background state are forbidden.
- Success feedback points to the result: update visible state in place, attach a "view" entry to the toast, or navigate to the result page; changing backend data with no UI change does not count as feedback.
- Failure feedback states the cause and the next step (retry, edit input, contact channel) and keeps what the user already entered; do not show only "operation failed".
- Form validation errors appear near the corresponding field; after a submit failure, focus the first error field; do not only aggregate field errors in a toast.
- After create, edit, or delete, refresh the current view, count, or navigate to the detail; page navigation and refresh are part of feedback.

## 2. Feedback carriers and native browser dialogs

- Confirmation, forms, and prompts use the product's unified components: field errors inline, success as a toast or page state, blocking decisions as a modal, long forms as a drawer or a route.
- Do not use `window.alert` / `window.confirm` / `window.prompt` to carry business confirmation, feedback, or form input, including delete confirmation, error prompts, and rename/create input.
- Do not rely on the native browser validation bubble as the only error feedback; forms must have visible field-level errors.
- A toast does not carry information that needs a user decision or needs to be kept for reading; error toasts must not disappear too fast, and multiple errors must not overwrite each other.

## 3. Destructive operations and confirmation

- Irreversible operations or those with external side effects—delete, bulk change, overwrite, publish, clear—must have a second confirmation or provide undo.
- The confirmation dialog states the object, quantity, and consequence (for example, "delete 3 sources and their history"); "are you sure you want to proceed" is forbidden.
- A dangerous action must not be the default focus; the primary and cancel buttons are distinguishable; pressing Enter must not execute a dangerous action by default.
- Bulk operations show the selected count and partial-failure detail; failed items can be retried or exported.
- The impact scope shown before deletion must match the actual impact.

## 4. Async and concurrency

- During submission, disable repeated triggers to prevent double-clicks and duplicate requests; a button's loading state must not change width and cause layout shift.
- An optimistic update must roll back and inform on request failure.
- Long tasks show progress or a stage; when cancelable, provide a cancel entry, and the state is consistent after canceling.
- A concurrency conflict (409 or version mismatch) gives an explicit choice of refresh, merge, or overwrite.

## 5. Data capacity and containers

- Collections such as lists, tables, boards, and logs must have capacity bounds: server-side paging, a pager, fixed-height scrolling, or virtual scrolling; the whole page must not lengthen indefinitely with data.
- The first-screen load amount is declared by the project; when undeclared, a single page must not first-render more than 100 rows and must provide load-more or paging.
- Infinite scrolling must have "load more" or a sentinel, an end-of-list hint, and failure retry; there must not be neither paging nor an endpoint.
- Filtering, sorting, paging, and keyword are reflected in the URL or a recoverable state; they survive back, refresh, and share.
- After create, edit, or delete, keep the current filter and page number and refresh the results and total; when a new object does not match the current filter, give an explicit hint.

## 6. Selection controls

- When options exceed 20 or the source is remote data, the control must be searchable; the popover has a maximum height and can scroll, and must not render all options at once.
- Remote search has input debounce, a loading state, empty-result and failure prompts; a selection can be cleared or replaced.
- A multi-select shows the selected count and how to cancel; when there are too many options, provide grouping or filtering.

## 7. Form hosting and context

- Creating and editing must not replace or overwrite the list, detail, or board the user is browsing with a form; use a modal, drawer, or a route and provide a way back.
- Cancel, close, and Esc do not silently discard entered content; when there are unsaved changes, explicitly ask whether to keep or discard.
- After a successful submit, close the hosting layer, refresh the source view, or navigate to the new object's detail, and give feedback.
- Create and edit reuse the same form pattern; required fields, validation, error copy, and field order are consistent.
- After the modal opens, focus moves into the form and returns to the triggering element on close; scrolling inside the modal and page scrolling do not interfere.

## 8. State coverage

- Every data view covers first load, empty, no results, error, no permission, and success; different states use different copy and actions.
- Empty state provides a create entry or an explanation; no results provides clearing the filter; error provides retry.
- Do not substitute a blank page, a permanent spinner, or placeholder content inconsistent with the real state.
- Empty, loading, and error states must not impersonate each other; a skeleton must not persist long enough to cause misjudgment.
- Field-level null and missing values are converted by a unified formatter: the same type (text, number, time, amount, enum) uses the same placeholder (for example "—") in every view, and the page must not show raw `null` / `undefined` / `NaN` text.
- A value that exists but is empty (`""`, `[]`, numeric 0, boolean `false`) is displayed by business meaning: 0 shows 0, `false` shows the registered copy, and empty text shows a placeholder or empty-state copy; do not swallow all of them into a placeholder.
- Not loaded, no permission, load failure, and "a value exists but is empty" must be distinguishable in display; a placeholder must not impersonate a not-loaded or error state.
- The formatter is the single entry for null display: components must not each fall back with `??`, string concatenation, or template interpolation; connect a new field type to the formatter first.

## 9. Long content, layout, and responsiveness

- Long text, long identifiers, and long lists have an explicit truncation, wrapping, or expansion strategy, with the full content visible on hover or focus; do not break the layout.
- When a table has many columns, pin key columns or scroll horizontally; keep the header visible while scrolling.
- On a narrow screen, modals, drawers, and tables can complete the main flow; touch targets are large enough and do not overlap.
- At any width, there must be no unexpected horizontal scrolling or content overlap.

## 10. Consistency, accessibility, and navigation

- The same action uses the same pattern, icon, and copy globally; icon buttons have a readable name.
- The main flow is completable by keyboard; modal focus is controlled, Esc closes, and exceptions for dangerous confirmation must be explained.
- Toasts and async states can be perceived by assistive technology; errors and states are not conveyed by color alone.
- Primary objects have a stable URL; detail, filter, and paging can go back and be shared; leaving an unsaved form gives a prompt.

## 11. Copy

- Button and field names are specific and state what will happen; the same object uses the same term.
- Error messages state the problem, cause, and next step; do not expose stack traces, raw error codes, or internal identifiers.
- Success prompts use completed-state wording and do not use information-free text like "operation successful".

## 12. Minimal browser acceptance scenarios

Frontend page acceptance covers at least the following scenarios, with results recorded in the acceptance record; items not executed are marked with a reason and must not be written as passed.

- Data volume: lists of at least 200 rows and options of at least 50, verifying that containers do not run away and that scrolling and truncation strategies are correct.
- Operations: double-click submit, cancel a form, submit invalid input, perform a destructive operation, induce a 500/timeout and a partial failure.
- Content: 200-character long text, a long title, a multi-column table, a narrow screen 375 wide.
- Null values: construct responses with a required field as `null`, an optional field missing its key, empty text, an empty collection, numeric 0, and `false`; verify the page shows no raw `null` / `undefined` / `NaN` and that null, not-loaded, no-permission, and error states are distinguishable.
- Scan: business code has no `window.alert` / `window.confirm` / `window.prompt` calls; every action shows visible feedback within 1 second (long tasks show progress).

The "no native dialog calls" part is mechanically enforced by the platform check `browser_dialogs`; exemption scope and the inline exemption marker are described in [PRODUCT_ROBUSTNESS](product-robustness.md) §9.3. The remaining scenarios still rely on manual browser acceptance.
