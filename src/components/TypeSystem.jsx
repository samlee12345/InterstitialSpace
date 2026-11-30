import React from 'react';

// Round 43: the type system, measured live from the real classes, so it is right for
// whichever theme is picked (themes change fonts, weights, case and tracking).
const STYLES = [
  { id: 'display', name: 'Display', use: 'Landing page headline', el: <h1 className="display">The stoop</h1> },
  { id: 'figure', name: 'Big figure', use: 'Prices, prizes, earnings and points totals', el: <span className="display">$X,XXX</span> },
  { id: 'h1', name: 'Heading 1', use: 'Page titles, space names', el: <h1>Amphitheatre, Jawahar Kala Kendra</h1> },
  { id: 'h2', name: 'Heading 2', use: 'Section titles', el: <h2>What people say it’s like</h2> },
  { id: 'h3', name: 'Heading 3', use: 'Card and sub-section titles', el: <h3>Field observations</h3> },
  { id: 'display-sm', name: 'Figure small', use: 'Contest prize on competition cards', el: <span className="display-sm">$12,000</span> },
  { id: 'body', name: 'Body', use: 'Paragraphs, comments, descriptions', el: <p>Calm and open between events; full and loud at festivals.</p> },
  { id: 'bold', name: 'Body bold', use: 'Names, labels in lists, emphasis', el: <p className="bold">Architect B</p> },
  { id: 'link', name: 'Link', use: 'Links in running text', el: <p><a href="#type">View record</a></p> },
  { id: 'small', name: 'Small', use: 'Notes, help text, table cells', el: <p className="small">Experiences posted on site earn full points.</p> },
  { id: 'muted', name: 'Small muted', use: 'Metadata: dates, credits, hints', el: <p className="small muted">Added 12 Nov · Documented by Community member 1</p> },
  { id: 'xs', name: 'Extra small', use: 'Tips, fine print, demo notes', el: <p className="xs muted">Tip: include a person in the frame.</p> },
  { id: 'kicker', name: 'Kicker', use: 'Type // city line on record cards', el: <p className="record-kicker">Steps // Jaipur</p> },
  { id: 'button', name: 'Button', use: 'All buttons', el: <span className="btn">Add your experience</span> },
  { id: 'badge', name: 'Badge', use: 'Status and type labels', el: <span className="badge">Pending</span> },
  { id: 'tab', name: 'Tab', use: 'Space page tabs', el: <span className="tab"><span className="tab-num">01 / </span>Experiences (4)</span> },
  { id: 'input', name: 'Field text', use: 'Inputs, selects, textareas', el: <span className="input">Search for a space</span> },
  { id: 'brand', name: 'Wordmark', use: 'Header and footer name', el: <span className="brand">reSPACE</span> },
];
const SCALE = ['xs', 'sm', 'md', 'lg', 'xl', '2xl', '3xl'];
const GENERIC = /^(system-ui|-apple-system|sans-serif|serif|monospace|ui-\w+)$/;
const firstFamily = (stack) => stack.split(',')[0].trim().replace(/^["']|["']$/g, '');
const px = (v) => `${Math.round(parseFloat(v) * 10) / 10}px`;
const rem = (v) => `${Math.round((parseFloat(v) / 16) * 1000) / 1000}rem`;
const lineHeight = (cs) => (cs.lineHeight === 'normal' ? 'normal' : (parseFloat(cs.lineHeight) / parseFloat(cs.fontSize)).toFixed(2).replace(/\.?0+$/, ''));

export function TypeSystem() {
  const refs = React.useRef({});
  const [m, setM] = React.useState({});
  const [scale, setScale] = React.useState({});
  const measure = React.useCallback(() => {
    const out = {};
    for (const s of STYLES) {
      const el = refs.current[s.id]?.firstElementChild;
      if (!el) continue;
      const cs = getComputedStyle(el.matches('p') && el.firstElementChild?.matches('a') ? el.firstElementChild : el);
      out[s.id] = {
        family: firstFamily(cs.fontFamily), stack: cs.fontFamily, size: cs.fontSize, weight: cs.fontWeight,
        lh: lineHeight(cs), ls: cs.letterSpacing === 'normal' ? '0' : cs.letterSpacing, case: cs.textTransform, color: cs.color,
      };
    }
    setM(out);
    const root = getComputedStyle(document.documentElement);
    setScale(Object.fromEntries(SCALE.map((k) => [k, root.getPropertyValue(`--text-${k}`).trim()])));
  }, []);
  React.useEffect(() => {
    measure();
    document.fonts?.ready.then(measure);
    // The theme picker sets data-theme on <html>; measure again after it repaints.
    const mo = new MutationObserver(() => requestAnimationFrame(measure));
    mo.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
    return () => mo.disconnect();
  }, [measure]);

  // Families in use, each with the styles that use it.
  const families = {};
  for (const s of STYLES) {
    const f = m[s.id]?.family;
    if (!f) continue;
    (families[f] = families[f] || { stack: m[s.id].stack, uses: [] }).uses.push(s.name);
  }

  return (
    <div className="type-system stack-lg">
      <section className="stack-sm" aria-labelledby="ts-fam">
        <h4 id="ts-fam" className="ts-label">Typefaces</h4>
        <div className="type-families">
          {Object.entries(families).map(([f, v]) => (
            <figure key={f} className="type-family" style={{ fontFamily: v.stack }}>
              <span className="type-family-aa" aria-hidden="true">Aa</span>
              <figcaption className="stack-xs">
                <span className="bold">{GENERIC.test(f) ? 'System UI font' : f}</span>
                <span className="type-family-chars" aria-hidden="true">ABCDEFGHIJKLM abcdefghijklm 0123456789 &amp; @ ₹ $</span>
                <span className="xs muted ts-meta">Used for: {v.uses.join(', ')}</span>
              </figcaption>
            </figure>
          ))}
        </div>
      </section>

      <section className="stack-sm" aria-labelledby="ts-scale">
        <h4 id="ts-scale" className="ts-label">Size scale (tokens)</h4>
        <ol className="type-scale">
          {SCALE.map((k) => (
            <li key={k}>
              <span className="type-scale-meta"><code>--text-{k}</code> <span className="xs muted">{scale[k]} · {scale[k] ? `${Math.round(parseFloat(scale[k]) * 16)}px` : ''}</span></span>
              <span className="type-scale-sample" style={{ fontSize: `var(--text-${k})` }}>The space between</span>
            </li>
          ))}
        </ol>
        <p className="xs muted">Every text size in the prototype comes from this scale; themes can change the values. Paragraphs stop at 68 characters wide.</p>
      </section>

      <section className="stack-sm" aria-labelledby="ts-styles">
        <h4 id="ts-styles" className="ts-label">Text styles</h4>
        <div className="table-wrap">
          <table className="type-table">
            <thead><tr><th>Style</th><th>Sample</th><th>Font</th><th>Size</th><th>Weight</th><th>Line height</th><th>Tracking / case</th><th>Used for</th></tr></thead>
            <tbody>
              {STYLES.map((s) => {
                const v = m[s.id];
                return (
                  <tr key={s.id} data-style={s.id}>
                    <th scope="row" className="small">{s.name}</th>
                    <td className="type-sample" ref={(el) => { refs.current[s.id] = el; }}>{s.el}</td>
                    <td className="small" title={v?.stack}>{v ? (GENERIC.test(v.family) ? 'System UI' : v.family) : '…'}</td>
                    <td className="small nowrap">{v ? <>{px(v.size)}<br /><span className="xs muted">{rem(v.size)}</span></> : '…'}</td>
                    <td className="small">{v?.weight}</td>
                    <td className="small">{v?.lh}</td>
                    <td className="small">{v ? <>{v.ls === '0' || v.ls === '0px' ? '—' : v.ls}{v.case !== 'none' && <><br /><span className="xs muted">{v.case}</span></>}</> : ''}</td>
                    <td className="small muted">{s.use}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        <p className="xs muted">Values are measured from the live page, so they change with the theme picked above. Fonts that are licensed show a system stand-in.</p>
      </section>
    </div>
  );
}
