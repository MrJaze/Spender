export const TAG_COLORS = [
  { color: '#cf3a3a', label: 'Red' },
  { color: '#c2541a', label: 'Orange' },
  { color: '#e3a008', label: 'Amber' },
  { color: '#3a8030', label: 'Green' },
  { color: '#0f7f76', label: 'Teal' },
  { color: '#2670e0', label: 'Blue' },
  { color: '#4f52c9', label: 'Indigo' },
  { color: '#9747c9', label: 'Purple' },
  { color: '#c93a7e', label: 'Pink' },
  { color: '#8a5a3c', label: 'Brown' },
]

export function luminance(hex) {
  const [r, g, b] = [1, 3, 5].map((start) => {
    const channel = parseInt(hex.slice(start, start + 2), 16) / 255
    return channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4
  })
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}

/**
 * CSS variables for something filled with a tag's color. Tags can have any
 * color, so the text on it is black or white, whichever contrasts more.
 */
export function tagStyle(color) {
  const value = luminance(color)
  const onColor = 1.05 / (value + 0.05) >= (value + 0.05) / 0.05 ? '#ffffff' : '#000000'
  return { '--tag': color, '--on-tag': onColor }
}
