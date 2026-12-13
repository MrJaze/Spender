export const THEMES = [
  { id: 'light', label: 'Light' },
  { id: 'dark', label: 'Dark' },
]

export const ACCENTS = [
  { id: 'red', label: 'Red' },
  { id: 'blue', label: 'Blue' },
  { id: 'purple', label: 'Dark purple' },
  { id: 'green', label: 'Green' },
]

/** The colors themselves are CSS variables, see the top of styles.css. */
export function applyAppearance({ theme, accent } = {}) {
  const root = document.documentElement
  root.dataset.theme = theme ?? 'light'
  root.dataset.accent = accent ?? 'purple'
  // Colors the browser's own bars on phones.
  const background = getComputedStyle(root).getPropertyValue('--bg').trim()
  document.querySelector('meta[name="theme-color"]').content = background
}
