# Week 4 editorial. Three stories: lead, mid, closer. 'photo' is an owner's first name, a file in build/photos, player:<sleeper id>,
# or placeholder:<label> until a photo is chosen. 'stat' is one number and its label. Numbers in the text must not appear elsewhere in the issue.
EDITORIAL = {
    'sub': 'Four Ices, three season highs, and the case for the kicker',
    'lead': {
        'title': 'Injury Plagued Season Worsens; Three Receivers Exit Early',
        'deck': 'Twenty starters have now left a game early, the most through four weeks in league history',
        'photo': 'headline-injuries-wk4.jpg',
        'text': ("Twenty starters have left a game early this season, the most through four weeks since the league began, and Sunday was the worst day of it. "
                 "Rashee Rice lasted six snaps. Jalen Nailor lasted nineteen. Ladd McConkey lasted twenty-four. None of them scored, and Hayden and Ethan are drinking three Ices between them for lineups that were fine at kickoff.</p><p>"
                 "The bug had been working up to this. DJ Moore walked off in Week 2 and handed Pelan an Ice at -0.1. Achane tore his ACL four snaps into Week 3 and finished at 1.7. "
                 "Price, Goedert and Barkley have all left early and finished within two points of a bottle. As of this morning eleven rostered players are listed Out, three are on IR and ten more are Questionable."),
        'note': "Editor's Note: The Mini Beer Minute recognizes there were four Ices due to injury this week. Scary Terry was injured pre-game, Sko was too busy bragging about his shitty collard greens the night before to notice.",
        'note_photo': 'collard-greens-wk4.jpg',
        'stat': ('20', 'Starters who have left a game early this season. At this point in the last three years: 15, 11, 15.'),
    },
    'mid': {
        'title': 'Former Jacket Winners Finally Show Signs Of Life',
        'deck': 'Ty, Pelan and Will were a combined 3-15 through three weeks; on Sunday they posted three of the four best scores in the league',
        'photo': 'chart:Ty,Pelan,Will', 'wide': True,
        'text': ("Ty, Pelan and Will came into Sunday a combined 3-15. Ty put up the second-best week of his career, Will had his best week since Week 14 of last year, and Pelan set his own season high, "
                 "launching the former champions into three of the top four spots of the week. Together they had been averaging 107 a week. On Sunday they averaged 172.</p><p>"
                 "It came from big games, not deep ones. Five of the ten best individual scores in the league on Sunday belonged to these three teams: McMillan's 45.2 for Will was the biggest week by any player this season, "
                 "Ty had four starters clear 26, Kyren and Javonte Williams at the top of the list, and Pelan got 20 or more out of four different guys, Nacua first among them.</p><p>"
                 "Unfortunately for Pelan it wasn't enough, as he faced Ty, the leading scorer of the week. Craig, who left the draft with the tenth-best roster on paper, now rounds out the bottom, "
                 "his only win of the year coming from the median in Week 3."),
    },
    'closer': {
        'title': 'The Case For The Kicker',
        'deck': 'He was saved by a kicker. Now he wants yours gone.',
        'photo': 'remember-jake-bates.jpg', 'wide': True,
        'text': ("There is a man in this league who wants to abolish the kicker. He will tell you kickers are random. He will tell you nobody has ever won anything with one. "
                 "He will tell you this with a straight face, because he has forgotten the name Jake Bates, and he would prefer that you never learn it.</p><p>"
                 "In Week 4 of last year, Ty beat PJ by five points. Play that game under Ty's own rule, no kickers for anybody, and PJ wins by three. Ty finishes the year alone in last place and spends this past August "
                 "in a white jumpsuit carrying Will's clubs while golf balls with his phone number on them roll down the fairway. Sko did the time instead, and Ty has never once said thank you.</p><p>"
                 "So when Ty tells you kickers don't matter, understand what he is asking. He is asking you to forget the one afternoon his own rule would have put him in the jumpsuit, and he is asking because he was the one it saved."),
        'facts_head': ('Ty says', 'The record says'),
        'facts': [
            ('Kickers are random.', 'A kicker has decided 15 head-to-head games since 2023, one every 18.'),
            ("They don't affect the standings.", 'The playoff field was different in 2024, 2025 and, as it stands, 2026.'),
            ("It's not a real position.", '12 Ices have been served by kickers. Sko drank one at -2.0 last year.'),
            ("There's no edge in it.", 'The gap between the best and worst kicker in an average week is 15.4 points.'),
            ("I've never needed one.", 'He needed exactly one. Jake Bates, Week 4, 2025. See above.'),
        ],
        'bottom': 'The Mini Beer Minute remembers Jake Bates. Vote no.',
    },
}
PHOTOS = {('Hayden', 'Nailor'): 'ice-hayden-wk4-a.jpg', ('Hayden', 'Rice'): 'ice-hayden-wk4-b.jpg', ('Ethan', 'McConkey'): 'ice-ethan-wk4.jpg', ('Sko', 'McLaurin'): 'ice-sko-wk4.jpg'}
