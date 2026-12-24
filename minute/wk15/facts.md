# Fact sheet, Week 15 (playoffs, round one)

Blood, Sweat & Mini Beers, 2026. Pulled from Sleeper (league 1388943652427943936) on 2026-12-24; Sleeper shows Week 15
scored (`last_scored_leg` 15) and the league in `post_season`. Times are Central.

## Read this first

- **Week 15 is a playoff week.** Six teams made it; seeds 1 and 2 had byes. Only four real games were played: two in the
  winners bracket, two in the losers bracket. Ian, Tanner, Craig and Sko had no opponent.
- **Records are frozen at the regular season.** Sleeper's records still add to 28 results a team (14 head-to-head plus 14
  median). There is no median game in the playoffs. The Week 15 median below is for reference only.
- **The home build's slate is a Week 14 slate, not a Week 15 one.** `season.py` holds the season file to the regular
  season (`last = min(last, REG_WEEKS)`), so with `MBM_LAST=15` it wrote "14 weeks, preview week 15" and `stories.py`
  produced "Story slate, Week 14". It is kept beside this file as `slate_wk14.md` and copied at the bottom. Everything
  about Week 15 itself on this sheet is computed straight from Sleeper, not from the home build.
- **Not confirmed here:** whether an Ice counts for a team on a bye or in a playoff week (the sheet lists every starter at
  zero or below and leaves the ruling to the editor), and anything from the group chat (none was available).

## The games

Winners bracket, round one:

| Game | Winner | | Loser | | Margin |
| --- | --- | --- | --- | --- | --- |
| 4 seed v 5 seed | Hayden (5) | 111.38 | John T (4) | 109.84 | 1.54 |
| 3 seed v 6 seed | Pelan (6) | 168.28 | Brad (3) | 156.94 | 11.34 |

Both lower seeds won. Byes: Ian (1) scored 95.70, Tanner (2) scored 117.86.

Losers bracket, round one (Sleeper advances the loser of each game toward the bottom; it lists Ethan and Ty as the ones
moving on):

| Game | Higher score | | Lower score | | Margin |
| --- | --- | --- | --- | --- | --- |
| PJ v Ethan | PJ | 132.38 | Ethan | 119.80 | 12.58 |
| Will v Ty | Will | 127.96 | Ty | 106.50 | 21.46 |

No game: Sko 147.16, Craig 109.70.

All twelve scores, high to low: Pelan 168.28, Brad 156.94, Sko 147.16, PJ 132.38, Will 127.96, Ethan 119.80,
Tanner 117.86, Hayden 111.38, John T 109.84, Craig 109.70, Ty 106.50, Ian 95.70.

**Median of the twelve: 118.83** (between Ethan 119.80 and Tanner 117.86). Above it: Pelan, Brad, Sko, PJ, Will, Ethan.
Below it: Tanner (by 0.97), Hayden, John T, Craig, Ty, Ian. Reference only; no median result was recorded.

Week 16 as Sleeper has it: Ian v Hayden and Tanner v Pelan (semifinals); Brad v John T (fifth place); Sko v Ethan and
Craig v Ty (losers bracket); Will v PJ.

## Standings (final regular season; nothing changed in Week 15)

| Seed | Owner | Record | Head to head | Median | PF | PA | All-play | FAAB used |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Ian | 21-7 | 10-4 | 11-3 | 1954.46 | 1712.12 | 101-53 | $2 |
| 2 | Tanner | 20-8 | 9-5 | 11-3 | 2149.86 | 1800.40 | 114-40 | $100 |
| 3 | Brad | 18-10 | 9-5 | 9-5 | 1923.00 | 1790.02 | 96-58 | $88 |
| 4 | John T | 17-11 | 8-6 | 9-5 | 1865.92 | 1928.86 | 90-64 | $74 |
| 5 | Hayden | 15-13 | 8-6 | 7-7 | 1669.70 | 1758.02 | 68-86 | $6 |
| 6 | Pelan | 13-15 | 8-6 | 5-9 | 1811.10 | 1668.58 | 74-80 | $85 |
| 7 | Ty | 13-15 | 7-7 | 6-8 | 1781.78 | 1743.84 | 71-83 | $61 |
| 8 | PJ | 13-15 | 6-8 | 7-7 | 1764.34 | 1807.72 | 69-85 | $86 |
| 9 | Ethan | 12-16 | 6-8 | 6-8 | 1746.72 | 1858.60 | 71-83 | $50 |
| 10 | Will | 11-17 | 6-8 | 5-9 | 1676.72 | 1822.78 | 61-93 | $100 |
| 11 | Craig | 8-20 | 3-11 | 5-9 | 1719.06 | 1948.42 | 63-91 | $91 |
| 12 | Sko | 7-21 | 4-10 | 3-11 | 1548.40 | 1771.70 | 46-108 | $78 |

Record, PF, PA and FAAB are Sleeper's. The head-to-head/median split and all-play come from the home build's season file
(regular season). Pelan, Ty and PJ all finished 13-15; Pelan took the last playoff seat on points. Hayden made the
playoffs with the second-fewest points in the league (only Sko scored fewer). Sko finished last in the regular season.

## Game notes

**Hayden 111.38, John T 109.84**
- Second-closest game of the 2026 season (closest: Pelan over PJ by 0.30, Week 1).
- John T started Drake London at WR: 0.0. Sleeper's stat line has London playing 22 offensive snaps with one target.
  London had scored 16.8, 22.8 and 26.6 for John T in Weeks 12 to 14.
- Every one of John T's five bench players scored more than the 1.54 he lost by: Saints DEF 15.0, Rico Dowdle 6.8,
  Ted Hurst III 3.9, Caleb Douglas 3.6, Emmett Johnson 1.9. He started Broncos DEF (6.0) over Saints DEF (15.0); that
  swap alone is 9 points. He had claimed the Saints for $2 on that week's waivers (Dec 16).
- John T's best lineup: 125.64 (15.80 left behind). Josh Allen had 33.54 for him.
- Hayden's 111.38 was his 10th-best score in 15 weeks. He also left points behind (best lineup 120.08; Rams DEF 7.0 on
  the bench behind Chiefs DEF 6.0, which he picked up Dec 16).
- John T's 109.84 was his second-lowest score of the season (low: 96.76).

**Pelan 168.28, Brad 156.94**
- Brad's 156.94 was the second-highest score of the week and would have beaten every other team. It is the
  second-highest losing score of the 2026 season (highest: Pelan 157.58 in Week 4, against Ty's 198.18).
- Combined 325.22, the fourth-highest game of the season.
- Pelan's 168.28 was his second-best of the season (best: 169.14).
- Pelan started Jared Goff (6.58) with Dak Prescott (28.04) on the bench, the highest bench score in the league this
  week. Best lineup 189.74.
- Pelan claimed Tommy Tremble for $4 on Dec 16 (dropping Alvin Kamara), started him at FLEX, and got 17.0.
- Pelan's starters: DJ Moore 29.3, Blake Corum 23.4, Brock Bowers 20.0, Christian Watson 17.6, Josh Jacobs 17.5,
  Tremble 17.0, Konata Mumpfield 16.9, Jason Myers 15.0, Goff 6.58, Texans DEF 5.0.
- Brad's bench scored 65.50, his most of the season and the fifth-most by anyone this season. Harrison Wallace III 19.4,
  Antonio Williams 14.6, Emanuel Wilson 11.6, Makai Lemon 10.4, Tre Tucker 9.5 all sat. Starters Nico Collins 8.7,
  Dylan Sampson 8.2, Deebo Samuel Sr. 9.5.
- Brad's best lineup was 176.14, which beats 168.28. Wallace for Collins alone is 10.7 points; he lost by 11.34.
  (Wallace is the $6 claim the Week 14 slate graded F.)
- Brad's starters: Caleb Williams 32.54, Chuba Hubbard 26.0, Kenneth Walker III 24.8, Chris Olave 19.4.

**Byes**
- Ian's 95.70 was the lowest score in the league this week and his lowest of the season. His Bengals DEF scored -3.0.
  He plays Hayden next.
- Tanner (the editor) scored 117.86, his 12th-best of 15, below the week's median. Patrick Mahomes 6.46, Drew Stevens
  (K) 2.0, Vikings DEF 1.0. Bench 57.70, his most of the season. He plays Pelan next.
- Sko, last in the regular season with eight straight head-to-head losses to end it (the home build has that as the
  longest losing streak in league history), scored 147.16 with no opponent: third-highest in the league this week and
  his second-best of the season (best: 148.78 in Week 7, a loss). It would have beaten nine of the other eleven teams (all but Pelan and Brad).
  He left Audric Estime (21.3) on the bench; Estime is the Week 13 claim he paid $50 for.
- Craig 109.70, with 60.58 on the bench: Jordan Addison 23.6, Kirk Cousins 20.78, Kyle Monangai 12.9. Best lineup
  136.30.

**Losers bracket**
- Will 127.96 over Ty 106.50. Will has won two straight head to head (Weeks 14 and 15). Tetairoa McMillan 34.1 was
  the top player score in the league this week. Will left 30.20 behind, the most this week (Braelon Allen 20.6 and
  Hunter Henry 15.0 on the bench; started Jacory Croskey-Merritt 1.4 and Brenton Strange 4.0).
- Ty has lost three straight head to head. He started Trevor Lawrence (0.0, no stat line in Sleeper for the week) and
  Tucker Kraft (0.0, listed inactive; Sleeper now shows him on IR). No other quarterback on his roster. His last
  transaction was Dec 9.
- PJ 132.38 over Ethan 119.80. PJ left only 2.40 behind, the least in the league this week. Ethan's Bryce Young had
  30.5.

## Ices (starters at zero or below)

`scoreboard/wire.json` has already rolled to Week 16 and is empty, so these come from Week 15 starters' points.

| Owner | Player | Slot | Points | Note |
| --- | --- | --- | --- | --- |
| Ian | Cincinnati Bengals | DEF | -3.0 | on a bye |
| John T | Drake London | WR | 0.0 | winners bracket; lost by 1.54 |
| Ty | Trevor Lawrence | QB | 0.0 | losers bracket |
| Ty | Tucker Kraft | TE | 0.0 | losers bracket |
| Craig | Jake Ferguson | TE | 0.0 | no game; see below |

- Five in the week, across four owners. Ty took two.
- Craig picked up Jake Ferguson on Wed Dec 16 (dropping AJ Barner), started him, got 0.0 with no stat line, and dropped
  him on Wed Dec 23. Sleeper now lists Ferguson on IR.
- No empty lineup slots this week.
- Season count through Week 14 (home build): 43. With these five it would be 48 if playoff weeks and byes count.
- Season totals if these count: Sko 9, Pelan 6, Ethan 5, Ian 5, Will 4, PJ 3, Hayden 3, John T 3, Ty 3, Tanner 3,
  Brad 2, Craig 2. (Ian's Week 6 entry is an empty lineup slot, which the home build counts as an Ice.)
- Near misses: Vikings DEF 1.0 (Tanner), Croskey-Merritt 1.4 (Will), Josh Downs 1.6 (Ethan), Dalton Kincaid 1.6 (Ian),
  Spencer Shrader 2.0 (Sko), Drew Stevens 2.0 (Tanner).

## Waivers and trades

Waiver run of Wed Dec 16, 2:16 AM (after Week 14, before Week 15; Sleeper files it under leg 14):

| Owner | Added | Bid | Dropped | Week 15 |
| --- | --- | --- | --- | --- |
| Tanner | Sean Tucker | $100 | Germie Bernard | 21.3, on the bench |
| John T | Ted Hurst III | $18 | Chig Okonkwo | 3.9, on the bench |
| John T | New Orleans Saints DEF | $2 | Jordyn Tyson | 15.0, on the bench |
| Pelan | Tommy Tremble | $4 | Alvin Kamara | 17.0, started at FLEX |

- Failed: John T bid $28 on Sean Tucker and lost him to Tanner's $100. John T also had a $3 claim on Quentin Johnston
  and a first $2 claim on the Saints fail for roster room.
- Tanner's $100 is the largest bid of the season (next: Pelan's $60 for Ollie Gordon II in Week 3, Sko's $50 for
  Estime in Week 13). It was his whole budget in one claim: his only other successful claims all season were for $0
  (Weeks 5 and 9). He was on a bye and did not start Tucker.
- Six teams in the playoffs, three made claims; those four claims are the last of the year so far.

Free-agent moves during Week 15 (no bids):

- Wed Dec 16: Tanner added Josh Williams, dropped Keon Coleman. Hayden added Chiefs DEF, dropped Panthers DEF
  (Chiefs DEF scored 6.0 for him). Craig added Jake Ferguson, dropped AJ Barner.
- Thu Dec 17: Ian added Jawhar Jordan, dropped Malik Washington. Brad added Jason Sanders (K, 9.0), dropped Tyler Bass.

Since the week ended (Wed Dec 23): Tanner added Tyler Bass, dropped Drew Stevens. Craig added Juwan Johnson and
Panthers DEF, dropped Jake Ferguson and Eagles DEF.

**Trades:** none this week. The deadline was Week 11. One trade all season (Brad and Craig, Week 9).

## Bench points left behind

"Left behind" is the best legal lineup minus the actual score.

| Owner | Score | Best lineup | Left behind | Bench total |
| --- | --- | --- | --- | --- |
| Will | 127.96 | 158.16 | 30.20 | 62.90 |
| Craig | 109.70 | 136.30 | 26.60 | 60.58 |
| Pelan | 168.28 | 189.74 | 21.46 | 43.84 |
| Brad | 156.94 | 176.14 | 19.20 | 65.50 |
| Sko | 147.16 | 166.06 | 18.90 | 21.30 |
| John T | 109.84 | 125.64 | 15.80 | 31.20 |
| Tanner | 117.86 | 130.76 | 12.90 | 57.70 |
| Hayden | 111.38 | 120.08 | 8.70 | 27.30 |
| Ian | 95.70 | 103.50 | 7.80 | 15.20 |
| Ethan | 119.80 | 126.50 | 6.70 | 26.68 |
| Ty | 106.50 | 109.80 | 3.30 | 14.60 |
| PJ | 132.38 | 134.78 | 2.40 | 21.00 |

- Results the bench would have flipped: John T (best 125.64 beats Hayden's 111.38) and Brad (best 176.14 beats Pelan's
  168.28). Both losers of the winners bracket had the points on the roster.
- Top bench scores: Dak Prescott 28.04 (Pelan), Jordan Addison 23.6 (Craig), Sean Tucker 21.3 (Tanner), Audric Estime
  21.3 (Sko), Kirk Cousins 20.78 (Craig), Braelon Allen 20.6 (Will), Harrison Wallace III 19.4 (Brad).

## Streaks

- Head to head, including Week 15: Will has won two straight; Ty has lost three straight; Hayden and Pelan each won
  after losing in Week 14; John T and Brad each lost after winning in Week 14.
- Sko ended the regular season on eight straight head-to-head losses (14 straight results counting the median, per
  Sleeper's streak field) and had no game this week.
- Ian's four-game head-to-head winning streak (Weeks 11 to 14) is intact; he had the bye.
- Brad has lost a Week 15 game four years running: 135.92 to Ty's 138.56 (2023), 118.22 to Sko's 168.60 (2024), 150.10
  to John T's 188.30 (2025), 156.94 to Pelan's 168.28 (2026). The history file does not say which bracket the earlier
  games were in; check before calling them all playoff exits.

## Firsts and mosts

This season (Weeks 1 to 15):
- Largest waiver bid: Tanner, $100, Sean Tucker.
- Ian's lowest score: 95.70.
- Brad's biggest bench: 65.50. Tanner's biggest bench: 57.70.
- Second-closest game: Hayden over John T, 1.54.
- Second-highest losing score: Brad, 156.94.
- Second-best scores of the season for Pelan (168.28) and Sko (147.16).
- Both winners-bracket games went to the lower seed; a 13-15 team (Pelan) is in the semifinals.

Against the league's postseason weeks since 2023 (Weeks 15 to 17, both brackets, from the home build's history file;
84 team-games, brackets not distinguished):
- Hayden's 111.38 is the lowest winning score (previous: Hayden, 113.00, Week 17 of 2023).
- 1.54 is the closest game (previous: Ty over Sko by 2.12, Week 17 of 2025).
- Brad's 156.94 is the third-highest losing score (Ty 158.62 in 2024, Tanner 158.60 in 2024).

Top player scores of the week: Tetairoa McMillan 34.1 (Will), Josh Allen 33.54 (John T), Caleb Williams 32.54 (Brad),
Bryce Young 30.5 (Ethan), Jahmyr Gibbs 30.2 (Ian), DJ Moore 29.3 (Pelan). None is in the season's top twelve.

## The home build's slate (Week 14, the end of the regular season; not Week 15)

- **Record**: closest game ever: Pelan vs PJ, Week 1, 133.9
- **Record**: lowest score ever: Will vs Sko, Week 3, 68.06
- **High score**: Tanner 188.72, 11-0 against the field
- **Low score**: Ty 84.70
- **Closest game**: John T over Pelan by 8.80
- **Blowout**: Ethan over Hayden by 72.80
- **Lineup call that cost a result**: Will started Fernando Mendoza (10.34) over Anthony Richardson Sr. (26.5), flipped median
- **Ice**: Will, Brenton Strange 0.0
- **Ice**: Sko, DeVonta Smith 0.0
- **Ice**: Sko, Darren Waller 0.0
- **Multiple Ices**: Sko took 2 this week
- **Luckiest**: Ian +2.6, all-play 101-53, record 21-7
- **Unluckiest**: Craig -3.5, all-play 63-91, record 8-20
- **Streak**: Ian has won 4 straight head to head
- **Streak**: Sko has lost 8 straight head to head
- **Biggest spender**: Tanner $100 used
- **Overbid**: Sko left $50 on the table for Audric Estime
- **Waiver grade F**: Brad paid $6 for Harrison Wallace III, 0.0
- **Worst draft so far**: Sko -85.3 points against what his money should have bought
- **Best draft so far**: Tanner +87.4
- **Worst buy**: PJ paid $42 for De'Von Achane, 24.6 points
- **Best buy**: Tanner paid $2 for Matthew Golden, 231.8 points
- **Best free pickup**: Tanner, Raheim Sanders 22.7
- **Worst drop**: Will cut Sam Darnold, who scored 29.36
- **Cr-ICE-is averted**: Ethan, Josh Downs: on the board from 12:17 PM (Q1 7:08), finished 1.8, low 0
- **Title favorite**: Tanner 40.41%
- **Bib favorite**: Sko 100.0%