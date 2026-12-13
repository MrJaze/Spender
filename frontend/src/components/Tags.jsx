import { tagStyle } from '../tagColors.js'

export function TagPill({ tag }) {
  return (
    <span className="pill is-colored" style={tagStyle(tag.color)} title={tag.name}>
      {tag.name}
    </span>
  )
}

/** Stands in for a tag where expenses without tags are summed up. */
export function UntaggedPill() {
  return <span className="pill">Untagged</span>
}

/** All tags as gray pills; selected ones turn to their own color. */
export function TagPicker({ tags, selectedIds, onChange, label, scroll = false }) {
  function toggle(id) {
    onChange(
      selectedIds.includes(id)
        ? selectedIds.filter((selected) => selected !== id)
        : [...selectedIds, id],
    )
  }

  return (
    <div className={scroll ? 'tag-picker is-scrolling' : 'tag-picker'} role="group" aria-label={label}>
      {tags.map((tag) => {
        const selected = selectedIds.includes(tag.id)
        return (
          <button
            key={tag.id}
            type="button"
            className={selected ? 'pill is-colored' : 'pill'}
            style={tagStyle(tag.color)}
            aria-pressed={selected}
            onClick={() => toggle(tag.id)}
          >
            {tag.name}
          </button>
        )
      })}
    </div>
  )
}
