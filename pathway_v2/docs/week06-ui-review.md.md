# UI Specification

## 1. Layout and responsiveness

- Use a mobile-first layout.
- At viewport widths below `640px`, display content in a single column.
- At viewport widths of `640px` and above, use a two-column layout where the page structure supports it.
- Use Tailwind CSS utility classes for styling and responsive behavior.

## 2. Page structure and semantics

- Organize the page using semantic HTML landmarks:
  - `<header>` for the page or site header.
  - `<nav>` for primary or contextual navigation.
  - `<main>` for the primary page content.
  - `<footer>` for footer content.
- Use semantic elements appropriate to the content and interaction; do not use landmark elements solely as styling containers.

## 3. Forms and inputs

- Every form input must have a programmatically associated `<label>`.
- Each label's `for` attribute must match the `id` of its corresponding input.
- Do not rely on placeholder text as the only input label.

## 4. Status indicators

- Display status values as coloured pill-shaped indicators.
- Include readable status text inside each pill.
- Colour must never be the only means of communicating status; status must remain understandable without colour.

## 5. Primary actions

- Make the primary action visually distinct from secondary actions.
- Display no more than one primary action per screen.
- Ensure the primary action's visual treatment and wording make its purpose clear.

## 6. Keyboard focus and interaction

- Provide clearly visible focus states for every interactive element, including links, buttons, form controls, and custom interactive components.
- Do not remove browser focus outlines unless they are replaced with an equally visible or more visible focus treatment.
- Ensure interactive elements can be reached and operated using a keyboard.

## 7. Accessibility and contrast

- Body text must meet a minimum contrast ratio of `4.5:1` against its background.
- Apply the contrast requirement across relevant component states, including default, hover, focus, and disabled states where text remains meaningful.
- Do not use colour as the sole indicator of meaning or state.

## 8. Acceptance criteria

- [ ] Below `640px`, the page uses a single-column layout.
- [ ] At `640px` and above, the page uses a two-column layout where applicable.
- [ ] Styling is implemented with Tailwind CSS utility classes.
- [ ] The page uses semantic `<header>`, `<nav>`, `<main>`, and `<footer>` landmarks as appropriate.
- [ ] Every input has an associated `<label for="...">` whose `for` value matches the input's `id`.
- [ ] Every status is shown in a coloured pill that also contains readable text.
- [ ] There is at most one visually distinct primary action per screen.
- [ ] Every interactive element has a visible focus state.
- [ ] Body text meets a minimum contrast ratio of `4.5:1`.

## 8. Accessibility Failure after redesigning
    Keyboard only - Contrast - Landmarks and labels - Zoom to 200%
    No failure found after accessibility tests.