// Checks the colors in styles.css against WCAG AA, for both themes and all accents:
// 4.5:1 for text, 3:1 for control outlines and fills.
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { luminance, TAG_COLORS, tagStyle } from '../src/tagColors.js'

const css = readFileSync(new URL('../src/styles.css', import.meta.url), 'utf8')

function variables(selector) {
  const start = css.indexOf(`${selector} {`)
  assert.notEqual(start, -1, `${selector} is missing from styles.css`)
  const block = css.slice(start, css.indexOf('}', start))
  return Object.fromEntries(
    [...block.matchAll(/--([\w-]+): (#[0-9a-f]{6});/g)].map(([, name, value]) => [name, value]),
  )
}

function contrast(a, b) {
  const [dark, light] = [luminance(a), luminance(b)].sort((x, y) => x - y)
  return (light + 0.05) / (dark + 0.05)
}

// [foreground, background, minimum]
const PAIRS = [
  ...['bg', 'surface', 'hover'].flatMap((background) => [
    ['text', background, 4.5],
    ['text-muted', background, 4.5],
    ['accent-text', background, 4.5],
    ['danger', background, 4.5],
  ]),
  ['accent-text', 'accent-soft', 4.5],
  ['danger', 'danger-soft', 4.5],
  ['success', 'success-soft', 4.5],
  ['on-accent', 'accent', 4.5],
  ['on-accent', 'accent-hover', 4.5],
  ['on-danger-fill', 'danger-fill', 4.5],
  ['on-danger-fill', 'danger-fill-hover', 4.5],
  ['on-pill', 'pill', 4.5],
  ['on-pill', 'pill-hover', 4.5],
  ['control-border', 'surface', 3],
  ['control-border', 'bg', 3],
  ['accent', 'surface', 3],
  ['accent', 'bg', 3],
  ['danger-fill', 'surface', 3],
]

for (const theme of ['light', 'dark']) {
  for (const accent of ['red', 'blue', 'purple', 'green']) {
    test(`${theme} theme with ${accent} accent`, () => {
      const colors = {
        ...variables(':root'),
        ...variables('[data-accent]'),
        ...variables(`\n[data-accent='${accent}']`),
        ...(theme === 'dark' && {
          ...variables(":root[data-theme='dark']"),
          ...variables(`[data-theme='dark'] [data-accent='${accent}']`),
        }),
      }
      const failures = PAIRS.filter(
        ([foreground, background, minimum]) =>
          contrast(colors[foreground], colors[background]) < minimum,
      ).map((pair) => `${pair} is ${contrast(colors[pair[0]], colors[pair[1]]).toFixed(2)}`)
      assert.deepEqual(failures, [])
    })
  }
}

test('text on tag colors', () => {
  const custom = ['#ffffff', '#000000', '#777777', '#ffff00', '#0000ff']
  for (const color of [...TAG_COLORS.map((preset) => preset.color), ...custom]) {
    const ratio = contrast(tagStyle(color)['--on-tag'], color)
    assert.ok(ratio >= 4.5, `${color} is ${ratio.toFixed(2)}`)
  }
})
