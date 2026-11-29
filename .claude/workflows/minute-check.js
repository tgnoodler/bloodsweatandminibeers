export const meta = {
  name: 'minute-check',
  description: 'Fact-check an issue of the Mini Beer Minute (or a draft) against Sleeper',
  whenToUse: 'Before publishing an issue, or to audit one already published. args: {file: "issues/012.html", week: 11}',
  phases: [
    { title: 'Read', detail: 'split the issue into its pieces and list every checkable claim' },
    { title: 'Check', detail: 'one checker per piece, against Sleeper' },
    { title: 'Second look', detail: 'a skeptic tries to clear each failed claim' },
  ],
}

const file = (args && args.file) || 'issues/012.html'
const week = (args && args.week) || 11
const LEAGUE = '1388943652427943936'
const SLEEPER = `Sleeper is at https://api.sleeper.app (league ${LEAGUE}, season 2026): /v1/league/${LEAGUE}/matchups/<week>, /rosters, /users, /transactions/<week>, /v1/state/nfl, /scores/nfl/regular/2026/<week>, /stats/nfl/2026/<week>?season_type=regular&position[]=QB&position[]=RB&position[]=WR&position[]=TE&position[]=K&position[]=DEF, /v1/players/nfl/<id>. scoreboard/sleeper.py has a get() helper and scoreboard/week.json maps roster ids to owners. Records in this league count head-to-head games plus a weekly median game (top six scores win it), two results a week. A starter at zero or below is an Ice.`

const CLAIMS = { type: 'object', required: ['pieces'], properties: { pieces: { type: 'array', items: { type: 'object', required: ['title', 'claims'], properties: {
  title: { type: 'string' },
  claims: { type: 'array', items: { type: 'object', required: ['quote', 'claim'], properties: { quote: { type: 'string' }, claim: { type: 'string' } } } } } } } } }
const VERDICTS = { type: 'object', required: ['results'], properties: { results: { type: 'array', items: { type: 'object', required: ['quote', 'verdict', 'evidence'], properties: {
  quote: { type: 'string' }, verdict: { type: 'string', enum: ['holds', 'wrong', 'cannot check'] }, evidence: { type: 'string' }, fix: { type: 'string' } } } } } }
const SECOND = { type: 'object', required: ['verdict', 'evidence'], properties: { verdict: { type: 'string', enum: ['wrong', 'holds after all', 'cannot check'] }, evidence: { type: 'string' }, fix: { type: 'string' } } }

phase('Read')
const read = await agent(
  `Read ${file} in this repo (the Mini Beer Minute, covering Week ${week} of the 2026 season; it is HTML, read its text). Split it into its pieces (lead, special, blotter, box scores, each article) and for each list every sentence that states something checkable: a score, a record, a count, a ranking, who played whom, who was Iced, a transaction, a streak, a "first" or "most", a claim about what someone usually does. Quote the sentence exactly. Skip jokes, opinions, invented characters and anything about the real world outside the league (college football results and the like go in as claims marked "outside Sleeper"). Do not check anything yet.`,
  { schema: CLAIMS, label: 'list the claims', effort: 'medium' })

const pieces = (read && read.pieces || []).filter(p => p.claims && p.claims.length)
log(`${pieces.length} pieces, ${pieces.reduce((n, p) => n + p.claims.length, 0)} checkable claims`)

const checked = await pipeline(pieces,
  p => agent(
    `You are a fact-checker for a fantasy league newsletter. You did not write it and you get no credit for agreeing with it. Check each claim below, from the piece "${p.title}" in ${file} (Week ${week}), against the data. ${SLEEPER}\n\nFor each: pull the numbers yourself and compare. "holds" only if you verified it; "wrong" with what the data says and a corrected sentence in "fix"; "cannot check" if the data cannot settle it (say what would). A claim marked outside Sleeper is "cannot check" unless the repo holds the answer. Fantasy points and real NFL scores are different things: flag any sentence that mixes them.\n\nClaims:\n${p.claims.map((c, i) => `${i + 1}. "${c.quote}" — ${c.claim}`).join('\n')}`,
    { schema: VERDICTS, phase: 'Check', label: `check: ${p.title}`.slice(0, 60) }),
  (r, p) => parallel(((r && r.results) || []).filter(x => x.verdict === 'wrong').map(x => () =>
    agent(
      `A fact-checker says this sentence in a fantasy league newsletter (Week ${week}, piece "${p.title}") is wrong:\n"${x.quote}"\nTheir evidence: ${x.evidence}\n\nTry to clear the sentence: pull the data yourself and see whether a fair reading of it is true (a different week meant, median games counted, a rounding). ${SLEEPER}\nAnswer "holds after all" only if you verified a reading under which it is true; otherwise "wrong", with the corrected sentence in "fix".`,
      { schema: SECOND, phase: 'Second look', label: `second look: ${x.quote}`.slice(0, 60) })
      .then(s => ({ piece: p.title, quote: x.quote, first: x.evidence, second: s })))
  ).then(second => ({ piece: p.title, results: (r && r.results) || [], second: second.filter(Boolean) })))

const out = { file, week, wrong: [], unchecked: [], held: 0 }
for (const c of checked.filter(Boolean)) {
  for (const x of c.results) {
    if (x.verdict === 'holds') out.held++
    else if (x.verdict === 'cannot check') out.unchecked.push({ piece: c.piece, quote: x.quote, why: x.evidence })
  }
  for (const s of c.second) {
    if (!s.second || s.second.verdict === 'wrong') out.wrong.push({ piece: s.piece, quote: s.quote, evidence: (s.second && s.second.evidence) || s.first, fix: s.second && s.second.fix })
    else if (s.second.verdict === 'holds after all') out.held++
    else out.unchecked.push({ piece: s.piece, quote: s.quote, why: s.second.evidence })
  }
}
return out
