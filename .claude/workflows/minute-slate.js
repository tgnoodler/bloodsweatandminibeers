export const meta = {
  name: 'minute-slate',
  description: 'The story desk: pull the week and pitch the Mini Beer Minute, for the editor to pick from',
  whenToUse: 'Start of an issue, once the week is final. args: {week: 12, notes: "anything the editor already wants in"}',
  phases: [
    { title: 'Pull', detail: 'the week from Sleeper and the home build story slate' },
    { title: 'Pitch', detail: 'three reporters, three angles' },
    { title: 'Desk', detail: 'one editor merges the pitches into a slate' },
  ],
}

const week = args && args.week
if (!week) throw new Error('minute-slate needs args.week')
const notes = (args && args.notes) || ''
const RULES = 'Read minute/STYLE.md first and follow it.'
const PITCHES = { type: 'object', required: ['pitches'], properties: { pitches: { type: 'array', items: { type: 'object', required: ['headline', 'story', 'facts', 'form'], properties: {
  headline: { type: 'string' }, alt_headlines: { type: 'array', items: { type: 'string' } },
  story: { type: 'string' }, facts: { type: 'array', items: { type: 'string' } }, form: { type: 'string' }, slot: { type: 'string' }, art: { type: 'string' } } } } } }

phase('Pull')
const sheet = await agent(
  `Build the fact sheet for Week ${week} of the Blood, Sweat & Mini Beers league and save it to minute/wk${week}/facts.md. Steps: (1) the home build's own tools live in home/build and read home/data; their bulky inputs are on the git branch home-build: run \`git fetch --depth 1 origin home-build && git archive FETCH_HEAD data issues build/icons | tar -x --skip-old-files -C home\`. (2) From home/, with PATH="$PWD/bin:$PATH" and TZ=America/Chicago, run \`MBM_SEASON_OUT=data/season_desk.json MBM_SEASON=data/season_desk.json MBM_LAST=${week} python3 build/pull.py && ... python3 build/season.py\` (same env on both) and then stories.py against that season file (it reads data/season.json: point it at the desk copy with a temporary copy, do not overwrite the tracked home/data/season.json), and keep its slate. (3) Add what the slate does not have, straight from Sleeper (scoreboard/sleeper.py has get(); league 1388943652427943936): every matchup with scores and the median, standings with records (head-to-head plus median), this week's Ices (scoreboard/wire.json if it is this week, else starters at zero or below), waiver claims and trades with bids, bench points left behind, streaks, anything that is a first or a most this season. (4) Do not commit raw data: git status must show only minute/wk${week}/. Return the fact sheet text. If a step fails, say exactly which and carry on with Sleeper alone.`,
  { label: `facts for week ${week}` })

const ANGLES = [
  ['the numbers', 'records, firsts, collapses, the standings and the playoff race, a score that should not have happened'],
  ['the people', 'rivalries, grudges, what an owner did or failed to do with their lineup, bets, the commissioner, the defending champion, the editor himself'],
  ['the Ice and the bib', 'Smirnoff Ices owed and paid, who is headed for the bib, the absurd and the unlucky, running bits from earlier issues (read the last three in issues/ for what is already running)'],
]
const pitched = await parallel(ANGLES.map(([name, what]) => () => agent(
  `You are a reporter pitching the Mini Beer Minute for Week ${week}. ${RULES} Your beat is ${name}: ${what}. Here is the week's fact sheet:\n\n${sheet}\n\n${notes ? 'The editor has said: ' + notes + '\n\n' : ''}Pitch five stories. Each: a newspaper headline (and two alternates), two sentences on what the story is and why it is funny or sore, the exact facts from the sheet it stands on, the form it should take (wire story, blotter, Bubble Watch, a named real-world format), which slot it suits (lead, middle, closer, special, blotter item), and one line on what the picture could be. Pitch only what the facts support.`,
  { schema: PITCHES, phase: 'Pitch', label: `reporter: ${name}` })))

phase('Desk')
const all = pitched.filter(Boolean).flatMap(p => p.pitches)
const slate = await agent(
  `You run the desk of the Mini Beer Minute. ${RULES} Below are ${all.length} pitches for Week ${week} from three reporters. Merge duplicates, drop anything thin or that breaks the house rules, and return the twelve strongest, best first, keeping each pitch's facts. Make sure the slate has at least three that could lead, and that the editor (Tanner) is not spared if his week earned it.\n\n${JSON.stringify(all)}`,
  { schema: PITCHES, label: 'desk editor' })
return { week, facts: `minute/wk${week}/facts.md`, slate: (slate && slate.pitches) || all }
