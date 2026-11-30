// Round 45: components added from Sam's Stitch component library ("Architectural
// Component Library & Interactive States"). They use the app's tokens, so every theme
// styles them; under Monograph they look closest to the Stitch file.
import { useEffect, useId, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { Button, Icon } from './ui.jsx';

// A text field with a visible state: 'valid' shows a check and the hint as confirmation,
// 'error' outlines it and shows the message, `locked` is disabled with a lock.
export function StateInput({ label, hint, error, valid, locked, ...p }) {
  const id = useId();
  const state = error ? 'is-error' : valid ? 'is-valid' : locked ? 'is-locked' : '';
  return (
    <div className={`field state-field ${state}`}>
      <label htmlFor={id}>{label}</label>
      <span className="input input-affix">
        <input id={id} disabled={locked} aria-invalid={!!error || undefined} aria-describedby={`${id}-msg`} {...p} />
        {valid && <Icon name="check" label="Valid" />}
        {error && <Icon name="alert" label="Error" />}
        {locked && <Icon name="lock" label="Locked" />}
      </span>
      {(error || hint) && <span id={`${id}-msg`} className={error ? 'error' : 'small muted'} role={error ? 'alert' : undefined}>{error || hint}</span>}
    </div>
  );
}

// Search with a trailing action button inside the field.
export function SearchAction({ label, action = 'Find', hint, onSubmit, ...p }) {
  const id = useId();
  const [q, setQ] = useState('');
  return (
    <form className="field" role="search" onSubmit={(e) => { e.preventDefault(); onSubmit?.(q); }}>
      <label htmlFor={id}>{label}</label>
      <span className="input input-affix search-action">
        <Icon name="search" />
        <input id={id} type="search" value={q} onChange={(e) => setQ(e.target.value)} {...p} />
        <button type="submit" className="search-action-btn">{action}</button>
      </span>
      {hint && <span className="small muted">{hint}</span>}
    </form>
  );
}

// Number input with − and + buttons; arrow keys work in the field too.
export function NumberStepper({ label, value, onChange, step = 1, min = 0, max = Infinity, unit, hint, decimals = 0 }) {
  const id = useId();
  const clamp = (v) => Math.min(max, Math.max(min, Math.round(v * 10 ** decimals) / 10 ** decimals));
  return (
    <div className="field">
      <label htmlFor={id}>{label}{unit && <span className="muted"> ({unit})</span>}</label>
      <span className="stepper">
        <button type="button" className="stepper-btn" onClick={() => onChange(clamp(value - step))} disabled={value <= min} aria-label={`Decrease ${label}`}><Icon name="minus" /></button>
        <input id={id} className="stepper-input" inputMode="decimal" value={value.toLocaleString(undefined, { minimumFractionDigits: decimals, maximumFractionDigits: decimals })}
          onChange={(e) => { const n = parseFloat(e.target.value.replace(/,/g, '')); if (!Number.isNaN(n)) onChange(clamp(n)); }}
          onKeyDown={(e) => { if (e.key === 'ArrowUp') { e.preventDefault(); onChange(clamp(value + step)); } if (e.key === 'ArrowDown') { e.preventDefault(); onChange(clamp(value - step)); } }} />
        <button type="button" className="stepper-btn" onClick={() => onChange(clamp(value + step))} disabled={value >= max} aria-label={`Increase ${label}`}><Icon name="plus" /></button>
      </span>
      {hint && <span className="small muted">{hint}</span>}
    </div>
  );
}

// Textarea with a live character count.
export function CountedTextarea({ label, max = 500, value, onChange, hint, ...p }) {
  const id = useId();
  return (
    <div className="field">
      <span className="row between"><label htmlFor={id}>{label}</label><span className="xs muted counted" aria-live="polite">{value.length}/{max}</span></span>
      <textarea id={id} className="input" maxLength={max} value={value} onChange={(e) => onChange(e.target.value)} {...p} />
      {hint && <span className="small muted">{hint}</span>}
    </div>
  );
}

// On/off switch (role="switch"), with an optional line under the label.
export function Toggle({ label, hint, checked, onChange, disabled }) {
  const id = useId();
  return (
    <div className={`toggle-row ${disabled ? 'is-disabled' : ''}`}>
      <span className="stack-xs">
        <label htmlFor={id} className="toggle-label">{label}</label>
        {hint && <span className="xs muted">{hint}</span>}
      </span>
      <button id={id} type="button" role="switch" aria-checked={checked} className="toggle" onClick={() => onChange(!checked)} disabled={disabled}><span className="toggle-knob" /></button>
    </div>
  );
}

// Checkbox line that can also be indeterminate (some, not all).
export function CheckLine({ label, hint, checked, indeterminate, onChange, disabled }) {
  const ref = useRef(null);
  useEffect(() => { if (ref.current) ref.current.indeterminate = !!indeterminate; }, [indeterminate]);
  return (
    <label className={`check-line ${disabled ? 'is-disabled' : ''}`}>
      <input ref={ref} type="checkbox" checked={checked} onChange={onChange} disabled={disabled} />
      <span className="stack-xs"><span>{label}</span>{hint && <span className="xs muted">{hint}</span>}</span>
    </label>
  );
}

// Combobox: type to filter a grouped list; arrow keys move, Enter picks, Escape closes.
export function Combobox({ label, groups, value, onChange, placeholder, hint }) {
  const id = useId();
  const [q, setQ] = useState('');
  const [open, setOpen] = useState(false);
  const [at, setAt] = useState(0);
  const flat = groups.flatMap((g) => g.options.filter((o) => o.label.toLowerCase().includes(q.toLowerCase())).map((o) => ({ ...o, group: g.label })));
  const pick = (o) => { onChange(o.value); setQ(''); setOpen(false); };
  const selected = groups.flatMap((g) => g.options).find((o) => o.value === value);
  const onKey = (e) => {
    if (e.key === 'ArrowDown') { e.preventDefault(); setOpen(true); setAt((a) => Math.min(flat.length - 1, a + 1)); }
    if (e.key === 'ArrowUp') { e.preventDefault(); setAt((a) => Math.max(0, a - 1)); }
    if (e.key === 'Enter' && open && flat[at]) { e.preventDefault(); pick(flat[at]); }
    if (e.key === 'Escape') setOpen(false);
  };
  let n = -1;
  return (
    <div className="field combobox" onBlur={(e) => { if (!e.currentTarget.contains(e.relatedTarget)) setOpen(false); }}>
      <label htmlFor={id}>{label}</label>
      <span className="input input-affix">
        <Icon name="search" />
        <input id={id} role="combobox" aria-expanded={open} aria-controls={`${id}-list`} aria-autocomplete="list" aria-activedescendant={open && flat[at] ? `${id}-o${at}` : undefined}
          value={open ? q : selected?.label || ''} placeholder={placeholder} onFocus={() => { setOpen(true); setAt(0); }} onChange={(e) => { setQ(e.target.value); setOpen(true); setAt(0); }} onKeyDown={onKey} />
        <Icon name="chevron-down" />
      </span>
      {open && (
        <ul id={`${id}-list`} role="listbox" className="combobox-list" aria-label={label}>
          {groups.map((g) => {
            const opts = flat.filter((o) => o.group === g.label);
            if (!opts.length) return null;
            return (
              <li key={g.label} role="presentation">
                <span className="combobox-group">{g.label}</span>
                <ul role="group" aria-label={g.label}>
                  {opts.map((o) => {
                    n += 1;
                    const i = n;
                    return (
                      <li key={o.value} id={`${id}-o${i}`} role="option" aria-selected={o.value === value} className={`combobox-option ${i === at ? 'is-active' : ''}`} onMouseDown={(e) => { e.preventDefault(); pick(o); }} onMouseEnter={() => setAt(i)}>
                        <span>{o.value === value && <Icon name="check" />}{o.label}</span>{o.meta && <span className="xs muted">{o.meta}</span>}
                      </li>
                    );
                  })}
                </ul>
              </li>
            );
          })}
          {flat.length === 0 && <li className="combobox-empty small muted">No match for “{q}”.</li>}
        </ul>
      )}
      {hint && <span className="small muted">{hint}</span>}
    </div>
  );
}

// Multi-select tags: chips with ×, and a field to add more.
export function TagInput({ label, tags, onChange, placeholder = 'Add a tag' }) {
  const id = useId();
  const [t, setT] = useState('');
  const add = () => { const v = t.trim(); if (v && !tags.includes(v)) onChange([...tags, v]); setT(''); };
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      <div className="tag-input">
        {tags.map((x, i) => (
          <span key={x} className={`tag ${i < 2 ? 'tag-on' : ''}`}>{x}<button type="button" aria-label={`Remove ${x}`} onClick={() => onChange(tags.filter((y) => y !== x))}><Icon name="close" /></button></span>
        ))}
        <input id={id} value={t} placeholder={placeholder} onChange={(e) => setT(e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); add(); } if (e.key === 'Backspace' && !t && tags.length) onChange(tags.slice(0, -1)); }} />
      </div>
    </div>
  );
}

// One file uploading: name, size and speed, percentage, a bar, and cancel.
export function UploadProgress({ name, size, pct, detail, onCancel }) {
  return (
    <div className="upload-row">
      <Icon name="file" />
      <div className="stack-xs grow">
        <div className="row between"><span className="upload-name">{name}</span><span className="small bold">{pct}%</span></div>
        <span className="xs muted">{size}{detail ? ` · ${detail}` : ''}</span>
        <span className="upload-bar" role="progressbar" aria-label={`Uploading ${name}`} aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100}><span style={{ width: `${pct}%` }} /></span>
      </div>
      {onCancel && <button type="button" className="icon-btn" aria-label={`Cancel ${name}`} onClick={onCancel}><Icon name="close" /></button>}
    </div>
  );
}

// Files attached and checked, with a status tag each, a total and Clear all.
export function FileQueue({ title, files, limit, onRemove, onClear }) {
  const total = files.reduce((t, f) => t + f.mb, 0);
  return (
    <section className="file-queue" aria-label={title}>
      <div className="row between"><span className="bold small">{title} ({files.length})</span>{onClear && files.length > 0 && <button type="button" className="link-btn small" onClick={onClear}>Clear all</button>}</div>
      <ul className="file-queue-list">
        {files.map((f) => (
          <li key={f.name} className="file-queue-item">
            <span className={`file-type ${f.type === 'CAD' ? 'file-type-strong' : ''}`}>{f.type}</span>
            <span className="stack-xs grow"><span className="upload-name">{f.name}</span><span className="xs muted">{f.mb} MB · {f.note}</span></span>
            {f.status && <span className="badge">{f.status}</span>}
            {onRemove && <button type="button" className="icon-btn" aria-label={`Remove ${f.name}`} onClick={() => onRemove(f.name)}><Icon name="trash" /></button>}
          </li>
        ))}
      </ul>
      {limit && <span className="xs muted">{Math.round(total * 10) / 10} MB of {limit} MB</span>}
    </section>
  );
}

// Alerts in four kinds: info, success, warning (time-sensitive) and error. Optional link,
// action button and close. Errors use role="alert"; the others role="status".
const ALERT_ICON = { info: 'info', success: 'check', warning: 'clock', error: 'alert' };
export function Alert({ kind = 'info', title, children, link, action, onClose }) {
  return (
    <div className={`notice notice-${kind}`} role={kind === 'error' ? 'alert' : 'status'}>
      <span className="notice-icon"><Icon name={ALERT_ICON[kind]} /></span>
      <p className="notice-text">{title && <span className="notice-title">{title} </span>}{children}</p>
      {link && <Link className="notice-link" to={link[0]}>{link[1]} <span aria-hidden="true">→</span></Link>}
      {action && <Button size="sm" variant={kind === 'error' ? 'danger' : 'primary'} onClick={action[1]}>{action[0]}</Button>}
      {onClose && <button type="button" className="icon-btn" aria-label="Dismiss" onClick={onClose}><Icon name="close" /></button>}
    </div>
  );
}

// Pagination: previous, pages with gaps, next, and a "Showing" line.
export function Pagination({ page, pages, onChange, perPage, total, noun = 'spaces' }) {
  const list = [...new Set([1, page - 1, page, page + 1, pages])].filter((p) => p >= 1 && p <= pages).sort((a, b) => a - b);
  const items = [];
  list.forEach((p, i) => { if (i && p - list[i - 1] > 1) items.push(`gap${i}`); items.push(p); });
  const from = (page - 1) * perPage + 1;
  return (
    <nav className="pagination" aria-label="Pages">
      <div className="pagination-row">
        <button type="button" className="icon-btn page-btn" onClick={() => onChange(page - 1)} disabled={page === 1} aria-label="Previous page"><Icon name="chevron-left" /></button>
        {items.map((p) => (typeof p === 'string' ? <span key={p} className="page-gap" aria-hidden="true">…</span>
          : <button key={p} type="button" className={`page-btn ${p === page ? 'is-current' : ''}`} aria-current={p === page ? 'page' : undefined} onClick={() => onChange(p)}>{p}</button>))}
        <button type="button" className="icon-btn page-btn" onClick={() => onChange(page + 1)} disabled={page === pages} aria-label="Next page"><Icon name="chevron-right" /></button>
      </div>
      <span className="xs muted">Showing {from}–{Math.min(total, from + perPage - 1)} of {total} {noun}</span>
    </nav>
  );
}
