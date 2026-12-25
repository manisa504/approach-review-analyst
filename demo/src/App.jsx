import { useState } from 'react'
import Chart from './Chart.jsx'
import data from './cases.json'
import { frozen, right, source, wrong } from './check.js'

const FIELD = { value: 'reading', low: 'lowest normal reading', high: 'highest normal reading', second: 'time', count: 'seconds outside the normal band' }

function Claim({ item, parts, chosen, choose }) {
  return (
    <p className="claim">
      {parts.map((p, i) => typeof p === 'string' ? p : (
        <button key={i} type="button" className={right(data, item, p) ? 'number' : 'number bad'} aria-pressed={chosen === p}
          aria-label={`${p.written}, show the source`} onClick={() => choose(chosen === p ? null : p)}>{p.written}</button>
      ))}
    </p>
  )
}

function Case({ item, decision, decide }) {
  const [attempt, setAttempt] = useState(0)
  const [chosen, choose] = useState(null)
  const draft = item.attempts[attempt]
  const stuck = frozen(item)
  const errors = draft ? wrong(data, item, draft) : []
  const cited = v => draft ? [...new Set(draft.flat().filter(p => p.variable === v && p.second != null).map(p => p.second))] : []
  return (
    <section aria-labelledby="title">
      <h2 id="title">{item.id}: {item.class}</h2>
      <p>{item.meaning}</p>

      {!draft && <div className="card">
        <h3>No draft</h3>
        <p><b>Insufficient evidence.</b> {data.names[stuck[0]][0]} shows the same value for all 160 seconds, so the sensor is probably not working. The system refuses to explain this approach. An analyst has to look at it.</p>
      </div>}

      {draft && <div className="card">
        <h3>{item.attempts.length > 1 ? `Draft, attempt ${attempt + 1} of 2` : 'Draft'}</h3>
        {draft.map((parts, i) => <Claim key={i} {...{ item, parts, chosen, choose }} />)}
        <p className="quiet" aria-live="polite">
          {!chosen ? 'Select a number to see the reading behind it.' :
            `The draft says ${chosen.written}. The source says ${source(data, item, chosen)}. This is the ${FIELD[chosen.field]} for ${data.names[chosen.variable][0].toLowerCase()}${chosen.second == null ? '' : ` at second ${chosen.second}`}.`}
        </p>
        <p className={errors.length ? 'result bad' : 'result good'} role="status">
          {errors.length
            ? `✕ Blocked by the number checker. The draft says ${errors[0].written}, but the source says ${source(data, item, errors[0])}. An analyst never gets this draft.`
            : `✓ The number checker compared all ${draft.flat().filter(p => typeof p === 'object').length} numbers with the readings. They match.`}
        </p>
        {errors.length > 0 && <button type="button" className="main" onClick={() => { setAttempt(1); choose(null) }}>Show the second attempt</button>}
      </div>}

      {draft && !errors.length && <div className="card">
        <h3>Your decision</h3>
        {decision
          ? <p role="status">You chose to {decision} this draft. <button type="button" className="link" onClick={() => decide(null)}>Undo</button></p>
          : <><p>Nothing becomes a record until a person decides.</p>
            <button type="button" className="main" onClick={() => decide('approve')}>Approve</button>{' '}
            <button type="button" className="other" onClick={() => decide('reject')}>Reject</button></>}
      </div>}

      <h3>Readings</h3>
      <p className="quiet">The blue line is this approach. The gray band is the normal range. Dots mark the readings that the draft cites.</p>
      {Object.entries(item.traces).map(([v, values]) => (
        <Chart key={v} name={data.names[v][0]} unit={data.names[v][1]} values={values} low={data.bands[v][0]} high={data.bands[v][1]}
          cited={cited(v)} chosen={chosen?.variable === v ? chosen.second : null} />
      ))}
    </section>
  )
}

export default function App() {
  const [open, setOpen] = useState(0)
  const [decisions, setDecisions] = useState({})
  const item = data.cases[open]
  const state = c => decisions[c.id] ? { approve: 'Approved', reject: 'Rejected' }[decisions[c.id]] : ['Refused', 'Waiting for you', 'First draft blocked'][c.attempts.length]
  return (
    <>
      <header>
        <h1>Approach Review Analyst</h1>
        <p>This is a demo with synthetic sensor traces. They are not real flights. It is a research demo and not an operational aviation tool.</p>
      </header>
      <main>
        <nav aria-label="Review queue">
          <h2>Review queue</h2>
          <ol>{data.cases.map((c, i) => (
            <li key={c.id}><button type="button" aria-current={i === open ? 'true' : undefined} onClick={() => setOpen(i)}>
              <b>{c.class}</b><span>{c.id}. {state(c)}</span></button></li>
          ))}</ol>
        </nav>
        <Case key={item.id} item={item} decision={decisions[item.id]} decide={d => setDecisions({ ...decisions, [item.id]: d })} />
      </main>
      <footer>
        <p>The drafts here were written for this demo, and no AI model runs on this page. The number checker does run in your browser. Your decisions stay on this page and disappear when you close it.</p>
      </footer>
    </>
  )
}
