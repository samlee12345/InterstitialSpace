// Map pins shaped as a teardrop with a small drawing of the space's type inside.
// Icons are line drawings on a 20×20 grid; the tip of the pin sits on the space's location.
export const TYPE_ICONS = {
  // stepped tank seen in section: steps going down on both sides
  stepwell: 'M1.5 4h3.5v4h2.5v4h5V8H15V4h3.5 M7.5 15.5h5',
  // walls round an open square
  courtyard: 'M3 3h14v14H3z M7.5 7.5h5v5h-5z',
  // steps rising to a platform
  'chowk steps': 'M3 16h4v-3.5h3.5V9H14V5.5h3 M3 16h14',
  // arched gate in a wall
  'gateway threshold': 'M2 17h16 M4 17V9a6 6 0 0 1 12 0v8 M8 17v-5a2 2 0 0 1 4 0v5',
  // doorway with its sill
  threshold: 'M6 16V4h8v12 M3 16h14 M11.5 10.5h0.01',
  other: 'M10 6.5a3.5 3.5 0 1 0 0.01 0',
};

export const typeIcon = (type) => TYPE_ICONS[type] || TYPE_ICONS.other;

export function TypeIcon({ type, className = 'type-icon' }) {
  return (
    <svg className={className} viewBox="0 0 20 20" aria-hidden="true" focusable="false">
      <path d={typeIcon(type)} />
    </svg>
  );
}

export function PinGlyph({ type }) {
  return (
    <svg className="pin-glyph" viewBox="0 0 30 38" aria-hidden="true" focusable="false">
      <path className="pin-shape" d="M15 36.5S2 23.5 2 14a13 13 0 0 1 26 0c0 9.5-13 22.5-13 22.5z" />
      <path className="pin-icon" transform="translate(6 5) scale(0.9)" d={typeIcon(type)} />
    </svg>
  );
}
