/* Component sandbox: compare variations of one component side by side, using the
 * real components, tokens and seed data, then preview the one you like in the app.
 *
 * To add a component: export a VARIANTS object next to it ({ id: { name, note } }),
 * add a default to DEFAULTS in design/choices.js, have the component read
 * useChoices(), and add a <Sandbox…> section below.
 */
import React from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter } from 'react-router-dom';
import 'leaflet/dist/leaflet.css';
import './styles/tokens.css';
import './styles/app.css';
import './styles/theme-editorial.css';
import './styles/theme-exa.css';
import './styles/theme-capacity.css';
import './styles/theme-figma.css';
import './styles/theme-monograph.css';
import './styles/library.css';
import './styles/sandbox.css';
import { DemoProvider, useDemo } from './state/DemoContext.jsx';
import { SpaceCard, SPACE_CARD_VARIANTS, RedesignCard } from './components/domain.jsx';
import { HowItWorks, MapCard } from './pages/Public.jsx';
import { CONTEST_CARD_VARIANTS, Consensus, ContestBox, ContestCard, MaterialLog, Observation, Synthesis } from './pages/Space.jsx';
import { LANDING_VARIANTS } from './pages/Public.jsx';
import { Badge, Banner, Button, Choice, Empty, FileDrop, FormActions, Icon, ImageBox, Input, Modal, Select, StatusBadges, Steps, TabPanel, Tabs, Tally } from './components/ui.jsx';
import { NotesBridge, WinnerBanner } from './components/Shell.jsx';
import { Alert, CheckLine, Combobox, CountedTextarea, FileQueue, NumberStepper, Pagination, SearchAction, StateInput, TagInput, Toggle, UploadProgress } from './components/library.jsx';
import { TypeSystem } from './components/TypeSystem.jsx';
import { DEFAULTS, THEMES, resetChoices, setChoice, useChoices } from './design/choices.js';

const appUrl = (hash = '') => `${import.meta.env.BASE_URL}${import.meta.env.PROD ? `#${hash}` : hash.slice(1)}`;

function ChoiceBar({ group, id }) {
  const choices = useChoices();
  const inUse = choices[group] === id;
  return (
    <div className="row">
      {DEFAULTS[group] === id && <Badge>Default</Badge>}
      {inUse ? <Badge kind="solid">Showing in the app</Badge> : <Button onClick={() => setChoice(group, id)}>Preview in the app</Button>}
    </div>
  );
}

// Clicks inside a preview stay in the sandbox.
const Frame = ({ children, className = '' }) => (
  <div className={`sb-frame ${className}`} onClickCapture={(e) => { if (e.target.closest('a')) e.preventDefault(); }}>{children}</div>
);

function SandboxSpaceCards() {
  const { get } = useDemo();
  const samples = ['s3', 's7', 's11'].map(get.space);
  return (
    <section className="stack-lg" data-screen-label="Space card">
      <div className="stack-sm">
        <h2>Space card</h2>
        <p className="prose small">Used on Browse spaces and under Recently documented. The question: where does the space type go, so it doesn’t sit in the same line as the counts? Samples: the most-voted space, a pending space that’s ready for approval, and the longest name.</p>
      </div>
      {Object.entries(SPACE_CARD_VARIANTS).map(([id, v]) => (
        <article key={id} className="sb-variant" data-screen-label={`Space card: ${v.name}`}>
          <div className="sb-variant-head">
            <div className="stack-sm">
              <h3>{v.name}</h3>
              <p className="small muted prose">{v.note}</p>
            </div>
            <ChoiceBar group="spaceCard" id={id} />
          </div>
          <Frame>
            <div className="grid grid-tight">
              {samples.map((s) => <SpaceCard key={s.id} space={s} variant={id} headingLevel={4} />)}
            </div>
          </Frame>
        </article>
      ))}
    </section>
  );
}

function SandboxContestCards() {
  const { state } = useDemo();
  const live = state.contests.find((c) => c.status === 'live') || state.contests[0];
  return (
    <section className="stack-lg" data-screen-label="Competition card">
      <div className="stack-sm">
        <h2>Competition card</h2>
        <p className="prose small">The running contest in a space’s Contests tab. Not every detail needs to be a label and a value: compare three ways to lay out the same facts.</p>
      </div>
      {Object.entries(CONTEST_CARD_VARIANTS).map(([id, v]) => (
        <article key={id} className="sb-variant" data-screen-label={`Competition card: ${v.name}`}>
          <div className="sb-variant-head">
            <div className="stack-sm">
              <h3>{v.name}</h3>
              <p className="small muted prose">{v.note}</p>
            </div>
            <ChoiceBar group="contestCard" id={id} />
          </div>
          <Frame>{live && <ContestCard contest={live} variant={id} />}</Frame>
        </article>
      ))}
    </section>
  );
}

// Round 45: components added from Sam's Stitch library ("Architectural Component Library &
// Interactive States"), in reSPACE's own words. Conflicts with earlier decisions are in the
// next section, side by side.
const TYPOLOGIES = [
  { label: 'Water structures', options: [{ value: 'stepwell', label: 'Stepwell (baori)', meta: '3 spaces' }, { value: 'kund', label: 'Kund / stepped tank', meta: '2 spaces' }] },
  { label: 'Courtyards', options: [{ value: 'chowk', label: 'Chowk (enclosed yard)', meta: '4 spaces' }, { value: 'haveli', label: 'Haveli courtyard', meta: '2 spaces' }] },
  { label: 'Edges and thresholds', options: [{ value: 'otla', label: 'Otla (shopfront plinth)', meta: '3 spaces' }, { value: 'gate', label: 'City gate niche', meta: '2 spaces' }, { value: 'arcade', label: 'Bazaar arcade', meta: '1 space' }] },
];

function SandboxStitch() {
  const [area, setArea] = React.useState(1248.5);
  const [notes, setNotes] = React.useState('The steps by the tank are worn on the north side; water collects at the bottom landing after rain.');
  const [toggles, setToggles] = React.useState({ map: true, contours: false, sync: true });
  const [checks, setChecks] = React.useState({ a: false, b: true, c: false });
  const [typ, setTyp] = React.useState('stepwell');
  const [tags, setTags] = React.useState(['Stepwell', 'Amphitheatre', 'Colonnade']);
  const [queue, setQueue] = React.useState([
    { name: 'amer-stepwell-section-aa.dwg', type: 'CAD', mb: 14.2, note: 'Location data found', status: 'Checked' },
    { name: 'north-plinth-elevation.jpg', type: 'IMG', mb: 4.8, note: 'Taken at 26.9855, 75.8507', status: 'Location OK' },
    { name: 'site-notes.pdf', type: 'PDF', mb: 1.1, note: 'Text document', status: null },
  ]);
  const [page, setPage] = React.useState(1);
  const [dialog, setDialog] = React.useState(null);
  const [alerts, setAlerts] = React.useState(['info', 'success', 'warning', 'error']);
  return (
    <section className="stack-lg" data-screen-label="Stitch library">
      <div className="stack-sm">
        <h2>From the Stitch library (New)</h2>
        <p className="prose small">Components and states from Sam’s Stitch file that the prototype didn’t have yet, built as real components in reSPACE’s own words. They follow the theme picked at the top; Monograph is closest to the Stitch look. Where Stitch disagrees with an earlier decision, the two versions are side by side in the next section.</p>
      </div>
      <Item name="Buttons: sizes, danger and loading (New)" note="Small, standard and large; a danger button for actions that remove something; a loading state that keeps the label and shows a spinner.">
        <div className="stack">
          <div className="row"><Button size="sm" variant="primary">Small</Button><Button variant="primary">Standard</Button><Button size="lg" variant="primary">Large</Button></div>
          <div className="row"><Button variant="danger">Take down listing</Button><Button variant="danger" disabled>Take down listing</Button><Button variant="primary" loading>Submitting…</Button><Button loading>Exporting…</Button></div>
        </div>
      </Item>
      <Item name="Field states (New)" note="Filled and checked, error with its message, locked; a search with its action inside the field; a number stepper; a textarea with a character count.">
        <div className="sb-cols-3">
          <StateInput label="Space name" defaultValue="Jawahar Kala Kendra, south yard" valid hint="Matches a place on the map." />
          <StateInput label="Coordinates" defaultValue="26.9124, 75.8" error="Enter latitude and longitude, e.g. 26.9124, 75.8073." />
          <StateInput label="District" defaultValue="Walled City" locked hint="Set by the map; can’t be changed here." />
          <SearchAction label="Search spaces" placeholder="Name, area or lat, lon" hint="Searches all 17 documented spaces." />
          <NumberStepper label="Surface area" unit="m²" value={area} onChange={setArea} step={0.5} decimals={2} hint="Measured from the drawn area." />
          <CountedTextarea label="Field notes" max={500} value={notes} onChange={setNotes} rows={3} />
        </div>
      </Item>
      <Item name="Checkboxes and switches (New)" note="A checkbox can be part-checked (some of a group). Switches turn a setting on or off straight away, with no Save.">
        <div className="halves">
          <div className="stack-sm">
            <CheckLine label="Water and drainage" hint="Not checked" checked={checks.a} onChange={() => setChecks({ ...checks, a: !checks.a })} />
            <CheckLine label="Walled city" hint="Checked" checked={checks.b} onChange={() => setChecks({ ...checks, b: !checks.b })} />
            <CheckLine label="Heritage buffer zones" hint="Some, not all" checked={false} indeterminate onChange={() => {}} />
            <CheckLine label="Demolition overrides" hint="Not available" checked={false} disabled onChange={() => {}} />
          </div>
          <div className="stack">
            <Toggle label="Satellite map" hint="Photo tiles under the pins" checked={toggles.map} onChange={(v) => setToggles({ ...toggles, map: v })} />
            <Toggle label="Contour lines" hint="Every 0.5 m" checked={toggles.contours} onChange={(v) => setToggles({ ...toggles, contours: v })} />
            <Toggle label="Email me about this space" hint="New experiences and contests" checked={toggles.sync} onChange={(v) => setToggles({ ...toggles, sync: v })} />
            <Toggle label="Developer tools" hint="Not on your plan" checked={false} disabled onChange={() => {}} />
          </div>
        </div>
      </Item>
      <Item name="Combobox and tags (New)" note="Type to filter a grouped list; arrow keys and Enter work. Tags add with Enter and remove with ×.">
        <div className="halves">
          <Combobox label="Type of space" groups={TYPOLOGIES} value={typ} onChange={setTyp} placeholder="Start typing, e.g. stepwell" hint="24 types in 3 groups (sample)." />
          <TagInput label="Filter by type" tags={tags} onChange={setTags} />
        </div>
      </Item>
      <Item name="Uploading files (New)" note="A file uploading, a file that was refused, and the files attached so far with what was checked.">
        <div className="halves">
          <div className="stack">
            <FileDrop label="Drawings or photos" files={[]} onChange={() => {}} samples={['plan-rev4.dwg']} />
            <UploadProgress name="jkk-amphitheatre-plan-rev4.dwg" size="24.8 MB" detail="3.4 MB/s, about 3 s left" pct={68} onCancel={() => {}} />
            <Alert kind="error" title="File too large.">raw-orthophoto.tiff is 58.4 MB; the limit is 50 MB. Export a compressed copy and try again.</Alert>
          </div>
          <FileQueue title="Attached" files={queue} limit={50} onRemove={(n) => setQueue(queue.filter((f) => f.name !== n))} onClear={() => setQueue([])} />
        </div>
      </Item>
      <Item name="Alerts (New)" note="Four kinds beside the confirmation banner: information, success, a deadline, and an error. Errors interrupt screen readers; the others don’t.">
        <div className="stack-sm">
          {alerts.includes('info') && <Alert kind="info" title="Space submitted." link={['/space/s7', 'View space']} onClose={() => setAlerts(alerts.filter((a) => a !== 'info'))}>Courtyard passage is waiting for review by moderators.</Alert>}
          {alerts.includes('success') && <Alert kind="success" title="Experience posted." onClose={() => setAlerts(alerts.filter((a) => a !== 'success'))}>You were on site, so you earned full points (+0.25).</Alert>}
          {alerts.includes('warning') && <Alert kind="warning" title="Closing soon." action={['Submit an entry', () => {}]} onClose={() => setAlerts(alerts.filter((a) => a !== 'warning'))}>Concepts for the Chandpole lane contest are due in 2 days.</Alert>}
          {alerts.includes('error') && <Alert kind="error" title="Areas overlap." action={['Fix the area', () => {}]} onClose={() => setAlerts(alerts.filter((a) => a !== 'error'))}>Your area covers part of Stepwell terrace. Say how the two relate before you submit.</Alert>}
          {alerts.length < 4 && <div><Button size="sm" onClick={() => setAlerts(['info', 'success', 'warning', 'error'])}>Show all again</Button></div>}
        </div>
      </Item>
      <Item name="Dialogs (New)" note="A confirmation with a summary and what can’t be undone, and a short form with its step and two actions. Both open as real dialogs.">
        <div className="row"><Button onClick={() => setDialog('confirm')}>Open confirmation</Button><Button onClick={() => setDialog('form')}>Open form dialog</Button></div>
        {dialog === 'confirm' && (
          <Modal title="Announce the winner?" onClose={() => setDialog(null)}>
            <p className="small">This tells every entrant and puts the winner’s banner across reSPACE for <span className="bold">A shared courtyard for Chandpole lane</span>.</p>
            <dl className="summary-box"><dt>Winner</dt><dd>Architect B</dd><dt>Prize</dt><dd>$2,500</dd><dt>Judged by</dt><dd>Heritage Trust</dd></dl>
            <p className="caution-line"><Icon name="alert" />You can’t change the winner after announcing.</p>
            <FormActions><Button onClick={() => setDialog(null)}>Cancel</Button><Button variant="primary" onClick={() => setDialog(null)}>Announce winner</Button></FormActions>
          </Modal>
        )}
        {dialog === 'form' && (
          <Modal title="Document a new space" onClose={() => setDialog(null)}>
            <Input label="Name of the space" defaultValue="Old grain sump courtyard" />
            <div className="field-row"><Input label="Latitude" defaultValue="26.9214" /><Input label="Longitude" defaultValue="75.8241" /></div>
            <Select label="Type" options={['Stepwell', 'Courtyard', 'Gate niche']} />
            <FormActions><span className="modal-foot-note">Step 1 of 3</span><Button onClick={() => setDialog(null)}>Save draft</Button><Button variant="primary" onClick={() => setDialog(null)}>Continue</Button></FormActions>
          </Modal>
        )}
      </Item>
      <Item name="Status badges with a dot, and pagination (New)" note="A dot marks a live state. Pagination for long lists (Browse, ranking).">
        <div className="stack">
          <div className="row"><Badge kind="solid" dot>Contest open</Badge><Badge dot>Pending review</Badge><Badge>Redesigned</Badge><Badge kind="dashed">Archived</Badge><Badge kind="danger">Taken down</Badge></div>
          <Pagination page={page} pages={18} onChange={setPage} perPage={12} total={216} />
        </div>
      </Item>
    </section>
  );
}

// Round 45: where Stitch disagrees with an earlier decision. Current on the left, Stitch on
// the right; Sam picks, then the losing version goes in the decisions log.
function Compare({ name, note, current, stitch }) {
  return (
    <article className="sb-item" data-screen-label={`Decide: ${name}`}>
      <div className="stack-xs"><h3>{name}</h3><p className="small muted prose">{note}</p></div>
      <div className="cmp-grid">
        <div className="cmp-col"><span className="cmp-head">Now in the prototype</span>{current}</div>
        <div className="cmp-col"><span className="cmp-head">Stitch library</span>{stitch}</div>
      </div>
    </article>
  );
}

function SandboxStitchConflicts() {
  const [tab, setTab] = React.useState('experience');
  return (
    <section className="stack-lg" data-screen-label="Stitch conflicts">
      <div className="stack-sm">
        <h2>Decide: Stitch library vs what we have</h2>
        <p className="prose small">These parts of the Stitch file contradict something already decided. Pick a side for each; the other goes into the decisions log as replaced. The right-hand column is a sample in the Stitch style, not wired into the app. Compare them in the theme you’ll present in (the picker at the top).</p>
      </div>
      <Compare name="1. Tabs" note="Today you asked to drop the tab numbers (round 44). Stitch numbers them, “[01] Cad elevation”, in mono capitals with a filled selected tab."
        current={<><Tabs idBase="cmp-t" tabs={[{ id: 'experience', label: 'Experiences (4)' }, { id: 'library', label: 'Base Library (1)' }, { id: 'redesigns', label: 'Redesigns (0)' }]} active={tab} onChange={setTab} /></>}
        stitch={<div className="alt-tabs alt-mono" role="presentation">{['[01] Experiences', '[02] Base Library', '[03] Redesigns'].map((t, i) => <span key={t} className={`alt-tab ${i === 0 ? 'is-on' : ''}`}>{t}</span>)}</div>} />
      <Compare name="2. Button labels" note="Ours are sentence case in the body font. Stitch sets every button in mono capitals and numbers main actions, “[01] Sanction space”."
        current={<div className="row"><Button variant="primary">Submit space</Button><Button>Export drawings (.dwg)</Button><Button variant="quiet">Cancel</Button></div>}
        stitch={<div className="row"><Button variant="primary" className="alt-btn alt-mono">[01] Submit space</Button><Button className="alt-btn alt-mono">Export drawings (.dwg)</Button><Button variant="quiet" className="alt-btn alt-mono">Cancel</Button></div>} />
      <Compare name="3. Field labels" note="In Grayscale and most themes our labels are sentence case above the field; Monograph already sets them in mono capitals. Stitch uses mono capitals in every case (10px, wide spacing) and adds a field number beside each, “CAD_FIELD_01”."
        current={<Input label="Name of the space" placeholder="e.g. Steps beside the tea stall" />}
        stitch={<div className="field"><span className="row between"><span className="alt-label">Space name</span><span className="alt-label">Field 01</span></span><input className="input" placeholder="e.g. Steps beside the tea stall" aria-label="Space name (Stitch sample)" /></div>} />
      <Compare name="4. Confirmation banner" note="Ours is the light-blue banner (round 44: title, View … →, ×). Stitch has no colour except red for errors: a grey hairline box with an icon tile."
        current={<Banner banner={{ title: 'Redesign published', text: 'It shows on this space and in your portfolio.', links: [['/portfolio', 'View portfolio']] }} onClose={() => {}} />}
        stitch={<Alert kind="success" title="Redesign published." link={['/portfolio', 'View portfolio']} onClose={() => {}}>It shows on this space and in your portfolio.</Alert>} />
      <Compare name="5. Wording" note="The Stitch file writes like a planning office: codes, capitals and jargon. reSPACE writes for residents in plain words. The new components above use plain words; this only decides labels and messages."
        current={<div className="stack-sm small"><p><span className="bold">Space submitted.</span> Courtyard passage is waiting for review by moderators.</p><p>Approve this space?</p><p>3 yes votes approve it.</p></div>}
        stitch={<div className="stack-sm small alt-mono"><p>CADASTRAL_NOTIFICATION: Survey docket #SVR-0184 registered for municipal review.</p><p>Approve architectural sanction?</p><p>Adjudication status: unanimous (8/8 votes)</p></div>} />
    </section>
  );
}

function SandboxLanding() {
  return (
    <section className="stack-lg" data-screen-label="Landing section">
      <div className="stack-sm">
        <h2>Landing: the section under the hero</h2>
        <p className="prose small">What the landing page explains first. All three end with the same co-op block. Every statement comes from the dev spec.</p>
      </div>
      {Object.entries(LANDING_VARIANTS).map(([id, v]) => (
        <article key={id} className="sb-variant" data-screen-label={`Landing: ${v.name}`}>
          <div className="sb-variant-head">
            <div className="stack-sm">
              <h3>{v.name}</h3>
              <p className="small muted prose">{v.note}</p>
            </div>
            <ChoiceBar group="landing" id={id} />
          </div>
          <Frame className="sb-frame-page"><div className="stack-lg">{v.render()}</div></Frame>
        </article>
      ))}
    </section>
  );
}


// Round 40: every component, in whichever theme is picked at the top, so each one can be checked.
function Item({ name, note, children }) {
  return (
    <article className="sb-item" data-screen-label={`Component: ${name}`}>
      <div className="stack-xs">
        <h3>{name}</h3>
        {note && <p className="small muted prose">{note}</p>}
      </div>
      <Frame>{children}</Frame>
    </article>
  );
}

function SandboxCatalogue() {
  const { state, get } = useDemo();
  const [tab, setTab] = React.useState('experience');
  const [chip, setChip] = React.useState('all');
  const [seg, setSeg] = React.useState('all');
  const [files, setFiles] = React.useState(['sketch-plan.pdf']);
  const jkk = get.space('s16');
  const s2 = get.space('s2');
  const live = state.contests.find((c) => c.status === 'live') || state.contests[0];
  const closed = state.contests.find((c) => c.status === 'closed' && c.winner);
  const posts = state.comments.filter((c) => c.spaceId === 's16' && !c.archived);
  const redesign = state.redesigns.find((r) => r.published);
  const tabs = ['Experiences (4)', 'Base Library (1)', 'Redesigns (0)', 'Contests (1)'].map((label, i) => ({ id: ['experience', 'library', 'redesigns', 'contests'][i], label }));
  return (
    <section className="stack-lg" data-screen-label="All components">
      <div className="stack-sm">
        <h2>All components</h2>
        <p className="prose small">The real components from the prototype, with real demo data, in the theme picked at the top. Round 40 pieces from the Monograph mockups are marked New.</p>
      </div>

      <Item name="Type system (New)" note="The typefaces, the size scale and every text style the prototype uses, measured from the live page in the theme picked at the top.">
        <TypeSystem />
      </Item>
      <Item name="Buttons" note="Primary (one per screen), default, quiet, disabled, with an icon, link styled as a button.">
        <div className="row">
          <Button variant="primary">Add your experience</Button>
          <Button>Upload redesign</Button>
          <Button variant="quiet">Dismiss</Button>
          <Button disabled>Upload redesign</Button>
          <Button className="btn-icon" aria-label="Use my location" title="Use my location"><Icon name="locate" /></Button>
          <Button to="/contest/c1">View brief <span aria-hidden="true">→</span></Button>
        </div>
      </Item>
      <Item name="Badges" note="Default, solid, accent (needs attention now), dashed (pending), status badges.">
        <div className="row"><Badge>Courtyard</Badge><Badge kind="solid">Contest open</Badge><Badge kind="accent">Ready to judge</Badge><Badge kind="dashed">Pending</Badge><StatusBadges space={{ ...s2, status: 'pending' }} /><Badge>Verified</Badge></div>
      </Item>
      <Item name="Filter chips (New on Browse)" note="Types with counts on Browse spaces; selected inverts.">
        <fieldset className="chips-field"><legend>Type</legend>
          <div className="chips">{['all', 'courtyard', 'stepwell', 'gate'].map((t) => <label key={t} className="chip"><input type="radio" name="sb-chip" checked={chip === t} onChange={() => setChip(t)} /><span>{t === 'all' ? 'All (17)' : `${t[0].toUpperCase()}${t.slice(1)} (3)`}</span></label>)}</div>
        </fieldset>
      </Item>
      <Item name="Segmented control" note="Status filter on Browse spaces.">
        <fieldset className="segmented"><legend>Status</legend>
          <div className="segmented-track">{['all', 'approved', 'pending'].map((v) => <label key={v} className="segment"><input type="radio" name="sb-seg" checked={seg === v} onChange={() => setSeg(v)} /><span>{v[0].toUpperCase() + v.slice(1)}</span></label>)}</div>
        </fieldset>
      </Item>
      <Item name="Form fields" note="Text, search with icon, select, textarea, checkbox and radio choices, file drop.">
        <div className="halves">
          <div className="stack">
            <Input label="Name of the space" placeholder="e.g. Steps beside the tea stall" />
            <div className="field"><label htmlFor="sb-search">Search for a space</label><input id="sb-search" className="input input-search" type="search" placeholder="Search location or lat, lon" /></div>
            <Select label="Sort by" options={[{ value: 'votes', label: 'Most votes' }, { value: 'recent', label: 'Most recent' }]} />
          </div>
          <div className="stack">
            <Input label="Comments" textarea placeholder="How does it feel to be here?" />
            <div className="row"><Choice name="sb-c" value="a" checked onChange={() => {}}>I’m here</Choice><Choice name="sb-c" value="b" onChange={() => {}}>I’m not there</Choice></div>
            <FileDrop label="Spatial diagram or 3D model (optional)" files={files} onChange={setFiles} samples={['spatial-diagram.pdf', 'model.3dm']} />
          </div>
        </div>
      </Item>
      <Item name="Tabs" note="Space page tabs. Connected spaces only appears when there are connected spaces; Contests only while a contest is running; Archived only after an update.">
        <Tabs idBase="sb" tabs={tabs} active={tab} onChange={setTab} />
        <TabPanel idBase="sb" id={tab}><p className="small muted">Panel for {tab}.</p></TabPanel>
      </Item>
      <Item name="Steps" note="Progress through a wizard.">
        <Steps steps={['Photos', 'Area', 'Questionnaire', 'Review']} current={1} />
      </Item>
      <Item name="Confirmation banner" note="After posting, publishing or submitting.">
        <Banner banner={{ title: 'Redesign published', text: 'It shows on this space and in your portfolio.', links: [['/portfolio', 'View portfolio']] }} onClose={() => {}} />
      </Item>
      <Item name="Winner banner (New)" note="Across the top of every page once a winner is announced, with View redesign. Dismissible.">
        {closed ? <WinnerBanner preview={closed} /> : <p className="small muted">No closed contest in the demo data.</p>}
      </Item>
      <Item name="Note and empty state">
        <div className="stack"><p className="note">Pending approval: architects are checking that this is an interstitial space.</p><Empty title="No experiences yet"><p>Be the first to add one.</p></Empty></div>
      </Item>
      <Item name="Approval tally" note="Votes so far on Waiting for review.">
        <Tally yes={2} no={1} />
      </Item>
      <Item name="Table">
        <div className="table-wrap"><table><thead><tr><th>Space</th><th>Type</th><th>Votes so far</th></tr></thead><tbody><tr><td>Courtyard passage, Kishanpole lane</td><td>New space</td><td>2 yes, 1 no</td></tr><tr><td>Gateway niche, Jaipur Darwaza</td><td>New space</td><td>0 yes, 0 no</td></tr></tbody></table></div>
      </Item>
      <Item name="Map card (New)" note="Beside the selected pin on the landing map. The whole card opens the record.">
        <div className="sb-map-card-frame">{jkk && <MapCard space={jkk} />}</div>
      </Item>
      <Item name="Record card (New default space card)" note="Recently documented and Browse spaces. The Wikipedia description shows for Jawahar Kala Kendra; other spaces show how people say it feels.">
        <div className="grid grid-3">{[jkk, s2, get.space('s5')].filter(Boolean).map((sp) => <SpaceCard key={sp.id} space={sp} variant="record" headingLevel={4} />)}</div>
      </Item>
      <Item name="How a space gets better (New)" note="Four numbered cards on the landing page, no inner card.">
        <HowItWorks />
      </Item>
      <Item name="Contest box (New)" note="In the space header while a contest runs.">
        {live && <ContestBox contest={live} />}
      </Item>
      <Item name="Votes and overall consensus (New)" note="The consensus meter appears once 10 or more people have rated the space. The second one is a sample.">
        <div className="stack">{jkk && <Consensus space={jkk} />}{jkk && <Consensus space={jkk} sample={{ n: 14, yes: 11, pct: 79 }} />}</div>
      </Item>
      <Item name="Photo card (New)" note="The header photo with who provided it.">
        <figure className="photo-card sb-photo">{jkk && <ImageBox label="Photo" shape="portrait" src={jkk.photos[0]?.src} alt={jkk.photos[0]?.alt} />}<figcaption className="photo-credit">Provided by: {get.user(jkk?.photos[0]?.credit)?.name}</figcaption></figure>
      </Item>
      <Item name="Synthesis cards (New)" note="Top of the Experiences tab; Redesign need is highlighted.">
        {jkk && <Synthesis space={jkk} posts={posts} />}
      </Item>
      <Item name="Field observation (New)" note="One experience: who, when, the comment, their redesign need rating, their other answers and photos.">
        <ul className="list observations">{posts.slice(0, 1).map((c) => <Observation key={c.id} c={c} space={jkk} />)}</ul>
      </Item>
      <Item name="Competition card (New)" note="Contests tab, only while a contest runs. Three layouts to compare are further down the page.">
        {live && <ContestCard contest={live} />}
      </Item>
      <Item name="Material log (New)" note="Base Library tab.">
        {jkk && <MaterialLog space={jkk} />}
      </Item>
      {redesign && (
        <Item name="Redesign card" note="Redesigns tab and portfolios.">
          <div className="grid grid-tight"><RedesignCard redesign={redesign} /></div>
        </Item>
      )}
    </section>
  );
}

function Sandbox() {
  const choices = useChoices();
  const changed = Object.keys(DEFAULTS).filter((k) => choices[k] !== DEFAULTS[k]);
  return (
    <>
      <header className="header">
        <div className="header-in">
          <a className="brand" href={appUrl('/')}>reSPACE</a>
          <span className="small muted grow">Component sandbox</span>
          <label className="row small sb-theme">Theme
            <select className="input" value={choices.theme} onChange={(e) => setChoice('theme', e.target.value)}>
              {THEMES.filter((t) => !t.more).map((t) => <option key={t.id} value={t.id}>{t.label}</option>)}
              <option disabled value="">──────────</option>
              {THEMES.filter((t) => t.more).map((t) => <option key={t.id} value={t.id}>{t.label}</option>)}
            </select>
          </label>
          <a className="btn" href={appUrl('/browse')}>Back to the prototype</a>
        </div>
      </header>
      <main className="page stack-lg" data-screen-label="page">
        <div className="stack">
          <h1>Component sandbox</h1>
          <p className="prose">Compare versions of a component side by side. “Preview in the app” switches the prototype to that version in this browser only, so you can try it in real flows. Once you pick, tell Claude (or change <code>DEFAULTS</code> in <code>src/design/choices.js</code>) so everyone sees it.</p>
          {changed.length > 0 && (
            <p className="note">
              Previewing in this browser: {changed.map((k) => `${k} = ${choices[k]}`).join(', ')}.{' '}
              <button type="button" className="link-btn" onClick={resetChoices}>Back to defaults</button>
            </p>
          )}
        </div>
        <SandboxCatalogue />
        <hr className="rule" />
        <SandboxStitch />
        <hr className="rule" />
        <SandboxStitchConflicts />
        <hr className="rule" />
        <SandboxSpaceCards />
        <SandboxContestCards />
        <hr className="rule" />
        <SandboxLanding />
      </main>
    </>
  );
}

createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <MemoryRouter>
      <DemoProvider>
        <Sandbox />
        <NotesBridge page="sandbox" />
      </DemoProvider>
    </MemoryRouter>
  </React.StrictMode>,
);
