export const meta = {
  name: 'minute-draft',
  description: 'Write the picked stories for the Mini Beer Minute, fact-check them, edit for voice, and build a preview',
  whenToUse: 'After the editor has picked from minute-slate. args: {week: 12, picks: [{slot: "lead", headline, story, facts, form, notes}], notes: "overall notes"}',
  phases: [
    { title: 'Write', detail: 'one writer per picked story' },
    { title: 'Check', detail: 'a separate checker verifies every fact against Sleeper' },
    { title: 'Fix', detail: 'the writer corrects what failed' },
    { title: 'Voice', detail: 'one editor reads the whole issue against the house rules' },
    { title: 'Build', detail: 'the copy file and a preview page from the home build' },
  ],
}

const week = args && args.week
const picks = (args && args.picks) || []
if (!week || !picks.length) throw new Error('minute-draft needs args.week and args.picks')
const notes = (args && args.notes) || ''
const RULES = 'Read minute/STYLE.md first and follow it.'
const LEAGUE = '1388943652427943936'
const SLEEPER = `Sleeper is at https://api.sleeper.app (league ${LEAGUE}, season 2026); scoreboard/sleeper.py has a get() helper, scoreboard/week.json maps roster ids to owners, and minute/wk${week}/facts.md is the week's fact sheet. Records count head-to-head plus the weekly median game.`
const PIECE = { type: 'object', required: ['title', 'deck', 'short', 'text'], properties: { title: { type: 'string' }, deck: { type: 'string' }, short: { type: 'string' }, text: { type: 'string' }, art: { type: 'string' } } }
const VERDICTS = { type: 'object', required: ['results'], properties: { results: { type: 'array', items: { type: 'object', required: ['quote', 'verdict', 'evidence'], properties: {
  quote: { type: 'string' }, verdict: { type: 'string', enum: ['holds', 'wrong', 'cannot check'] }, evidence: { type: 'string' }, fix: { type: 'string' } } } } } }

const drafted = await pipeline(picks,
  p => agent(
    `Write one piece of the Mini Beer Minute for Week ${week}. ${RULES} Slot: ${p.slot}. Headline: ${p.headline}. The story: ${p.story}. Form: ${p.form}. Facts it stands on: ${JSON.stringify(p.facts || [])}. ${p.notes ? 'The editor says: ' + p.notes + '. ' : ''}${notes ? 'For the whole issue the editor says: ' + notes + '. ' : ''}Read the same slot in the last two files of home/data/editorial/ (fetch them from the home-build branch if the folder is empty: \`git fetch --depth 1 origin home-build && git archive FETCH_HEAD data/editorial | tar -x --skip-old-files -C home\`) for length and shape; the text is HTML with paragraphs broken by </p><p>. Use only facts from the fact sheet (minute/wk${week}/facts.md) or that you pull from Sleeper yourself. Return the title, a one-line deck, a three-to-five-word short title, the text, and one line describing the picture.`,
    { schema: PIECE, phase: 'Write', label: `write: ${p.slot}` }),
  (d, p) => !d ? null : agent(
    `You are a fact-checker. You did not write this and get no credit for agreeing with it. Check every checkable sentence in this piece for Week ${week} against the data: scores, records, counts, rankings, who played whom, Ices, transactions, firsts and mosts, claims about what someone usually does. ${SLEEPER} Pull the numbers yourself. "wrong" needs what the data says and a corrected sentence; "cannot check" for things the data cannot settle, such as a group chat quote (list those so the editor can confirm them). Flag any sentence that mixes fantasy points with a real NFL score.\n\nTitle: ${d.title}\nDeck: ${d.deck}\n\n${d.text}`,
    { schema: VERDICTS, phase: 'Check', label: `check: ${p.slot}` }).then(v => ({ draft: d, checks: (v && v.results) || [] })),
  (r, p) => {
    if (!r) return null
    const bad = r.checks.filter(c => c.verdict === 'wrong')
    if (!bad.length) return { slot: p.slot, piece: r.draft, unconfirmed: r.checks.filter(c => c.verdict === 'cannot check') }
    return agent(
      `A fact-checker found errors in this piece of the Mini Beer Minute (Week ${week}, ${p.slot}). ${RULES} Correct them, changing as little else as possible. If a correction kills the joke, rewrite the line around the true fact; if it kills the premise of the piece, say so in "art" beginning with "PREMISE:" and fix what can be fixed.\n\nErrors:\n${bad.map(b => `- "${b.quote}": ${b.evidence}${b.fix ? ' Suggested: ' + b.fix : ''}`).join('\n')}\n\nTitle: ${r.draft.title}\nDeck: ${r.draft.deck}\nShort: ${r.draft.short}\n\n${r.draft.text}`,
      { schema: PIECE, phase: 'Fix', label: `fix: ${p.slot}` })
      .then(f => ({ slot: p.slot, piece: f || r.draft, corrected: bad.map(b => b.quote), unconfirmed: r.checks.filter(c => c.verdict === 'cannot check') }))
  })

const pieces = drafted.filter(Boolean)
phase('Voice')
const edited = await agent(
  `You are the last editor before Tanner reads the Mini Beer Minute for Week ${week}. ${RULES} Read every piece below as one issue. Fix only voice: a joke explained, a line about how the piece was made, an invented label, a headline that is a label and not a headline, two pieces leaning on the same gag, anything a league member could not decipher. Do not change any fact, number or name, and do not add any. Return the same list, same slots, with your edits, and for each a "notes" line saying what you changed (or "no changes").\n\n${JSON.stringify(pieces.map(p => ({ slot: p.slot, ...p.piece })))}`,
  { schema: { type: 'object', required: ['pieces'], properties: { pieces: { type: 'array', items: { type: 'object', required: ['slot', 'title', 'deck', 'short', 'text'], properties: { slot: { type: 'string' }, title: { type: 'string' }, deck: { type: 'string' }, short: { type: 'string' }, text: { type: 'string' }, art: { type: 'string' }, notes: { type: 'string' } } } } } }, label: 'voice editor' })
const final = (edited && edited.pieces) || pieces.map(p => ({ slot: p.slot, ...p.piece }))

phase('Build')
const built = await agent(
  `Turn these edited pieces into the issue copy file the home build reads, and build a preview. (1) The home build is in home/build with inputs on the git branch home-build: \`git fetch --depth 1 origin home-build && git archive FETCH_HEAD data issues build/icons | tar -x --skip-old-files -C home\`. (2) Read the newest home/data/editorial/editorial_wk*.py and the EDITORIAL handling in home/build/gen3.py, then write home/data/editorial/editorial_wk${week}.py in exactly that shape: 'sub' (one sentence naming all the stories), then each slot with title, deck, short, photo (use 'placeholder:<the art line>' until real pictures exist), fallback and text. (3) From home/, with PATH="$PWD/bin:$PATH" TZ=America/Chicago and MBM_SEASON / MBM_SEASON_OUT pointed at a scratch season file built with MBM_LAST=${week} (pull.py then season.py), run gen3.py with MBM_OUT set to minute/wk${week}/preview.html if gen3 supports a preview path (read its header), otherwise let it write its issue file and copy that to minute/wk${week}/preview.html. (4) Publish nothing, commit nothing, and leave the tracked home/data/season.json as it was. Return: the path of the copy file, the path of the preview, and anything that failed, exactly.\n\nPieces:\n${JSON.stringify(final)}`,
  { label: 'build the copy file and preview' })

return {
  week, built,
  pieces: final.map(p => ({ slot: p.slot, title: p.title, deck: p.deck, art: p.art, notes: p.notes })),
  corrected: pieces.filter(p => p.corrected && p.corrected.length).map(p => ({ slot: p.slot, sentences: p.corrected })),
  for_the_editor_to_confirm: pieces.flatMap(p => (p.unconfirmed || []).map(u => ({ slot: p.slot, quote: u.quote, why: u.evidence }))),
}
