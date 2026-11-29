"""Every owner measured on about seventy career stats, 2023 to now: scoring, luck, playoffs, waiver bids, projections,
roster habits, the auction. Used by owners.py (run_path) to pick each owner's role. Run directly to print each owner's outliers."""
import json, os, statistics, collections, sys
ROOT_ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT_)
H='data/raw/history'; P=json.load(open('data/raw/players.json')); S=json.load(open('data/season.json'))
src=open('build/season.py').read(); import re, ast
DISPLAY=ast.literal_eval(re.search(r'DISPLAY = (\{.*?\})', src, re.S).group(1))
FAV={'Brad':'Missouri','Hayden':'Illinois','John T':'Missouri','Pelan':'Nebraska','Will':'Indiana','Tanner':'Iowa','Ian':'Iowa','PJ':'Iowa','Craig':'Kansas','Sko':'Penn State','Ethan':'Kansas','Ty':'Oklahoma State'}
OWN=sorted(FAV)
def ppos(p): return 'DEF' if not str(p).isdigit() else (P.get(p,{}).get('position') or '?')
cur=json.load(open('data/raw/league.json')); REC=cur['scoring_settings'].get('rec',1); PK='pts_ppr' if REC>=1 else 'pts_half_ppr' if REC>=.5 else 'pts_std'
seasons=['2023','2024','2025']
rid={}; 
for sn in seasons:
    U={u['user_id']:DISPLAY.get(u['display_name'],u['display_name']) for u in json.load(open(f'{H}/users_{sn}.json'))}
    rid[sn]={r['roster_id']:U.get(r['owner_id']) for r in json.load(open(f'{H}/rosters_{sn}.json'))}
rid['2026']={int(k):v for k,v in S['owners'].items()}
# ---------- weekly rows with projections ----------
rows=[]
for sn in seasons+['2026']:
    L=json.load(open(f'{H}/league_{sn}.json')) if sn!='2026' else cur
    pstart=int(L['settings'].get('playoff_week_start') or 15)
    lastwk = 17 if sn!='2026' else S['league']['last_scored_week']
    for w in range(1,lastwk+1):
        mf=f'{H}/{sn}_m{w}.json' if sn!='2026' else f'data/raw/matchups_{w}.json'
        if not os.path.exists(mf): continue
        M=json.load(open(mf)); 
        pf=f'{H}/proj_{sn}_{w}.json' if sn!='2026' else f'data/raw/projections_{w}.json'
        PR=json.load(open(pf)) if os.path.exists(pf) else {}
        if isinstance(PR,list): PR={x.get('player_id'):x.get('stats',x) for x in PR}
        byid=collections.defaultdict(list)
        for t in M: byid[t.get('matchup_id')].append(t)
        for t in M:
            o=rid[sn].get(t['roster_id'])
            if not o or not t.get('starters'): continue
            opp=[x for x in byid[t.get('matchup_id')] if x is not t] if t.get('matchup_id') else []
            pp=t.get('players_points') or {}
            st=[(p,ppos(p),pp.get(p,0) or 0,(PR.get(p) or {}).get(PK)) for p in t['starters'] if p and p!='0']
            bn=[(p,ppos(p),pp.get(p,0) or 0,(PR.get(p) or {}).get(PK)) for p in (t.get('players') or []) if p not in t['starters']]
            rows.append({'sn':sn,'wk':w,'o':o,'pts':t.get('points') or 0,'opp':rid[sn].get(opp[0]['roster_id']) if opp else None,'opp_pts':(opp[0].get('points') or 0) if opp else None,'st':st,'bn':bn,'po':w>=pstart,'mid':t.get('matchup_id')})
reg=[r for r in rows if not r['po']]
bywk=collections.defaultdict(list)
for r in reg: bywk[(r['sn'],r['wk'])].append(r)
for rs in bywk.values():
    sc=sorted((x['pts'] for x in rs),reverse=True)
    for r in rs: r['rank']=sc.index(r['pts'])+1; r['apw']=sum(1 for x in rs if x is not r and r['pts']>x['pts']); r['n']=len(rs)
M={}  # metric -> {owner: value}
def put(k,o,v): M.setdefault(k,{})[o]=v
for o in OWN:
    g=[r for r in reg if r['o']==o and r['opp_pts'] is not None]; n=len(g); pts=[r['pts'] for r in g]
    W=[r for r in g if r['pts']>r['opp_pts']]; Lz=[r for r in g if r['pts']<r['opp_pts']]
    put('avg',o,statistics.mean(pts)); put('sd',o,statistics.pstdev(pts)); put('allplay',o,sum(r['apw'] for r in g)/sum(r['n']-1 for r in g))
    put('winpct',o,len(W)/n); put('luck',o,len(W)-n*M['allplay'][o])
    put('pa_avg',o,statistics.mean(r['opp_pts'] for r in g))
    put('g150',o,sum(1 for p in pts if p>=150)); put('sub100',o,sum(1 for p in pts if p<100))
    put('top_wk',o,sum(1 for r in g if r['rank']==1)); put('low_wk',o,sum(1 for r in g if r['rank']==r['n']))
    put('mov_win',o,statistics.mean(r['pts']-r['opp_pts'] for r in W) if W else 0); put('mov_loss',o,statistics.mean(r['opp_pts']-r['pts'] for r in Lz) if Lz else 0)
    close=[r for r in g if abs(r['pts']-r['opp_pts'])<=5]; put('close_n',o,len(close)); put('close_pct',o,sum(1 for r in close if r['pts']>r['opp_pts'])/max(1,len(close)))
    put('blowout_w',o,sum(1 for r in W if r['pts']-r['opp_pts']>=40)); put('blowout_l',o,sum(1 for r in Lz if r['opp_pts']-r['pts']>=40))
    put('lost_as_top3',o,sum(1 for r in Lz if r['rank']<=3)); put('won_as_bot3',o,sum(1 for r in W if r['rank']>r['n']-3))
    h1=[r for r in g if r['wk']<=7]; h2=[r for r in g if r['wk']>7]
    put('split',o,sum(1 for r in h1 if r['pts']>r['opp_pts'])/len(h1)-sum(1 for r in h2 if r['pts']>r['opp_pts'])/len(h2))
    # streaks
    seq=[(r['sn'],r['wk'],r['pts']>r['opp_pts']) for r in sorted(g,key=lambda r:(r['sn'],r['wk']))]; bw=bl=cw=cl=0
    for _,_,w in seq:
        cw=cw+1 if w else 0; cl=cl+1 if not w else 0; bw=max(bw,cw); bl=max(bl,cl)
    put('win_streak',o,bw); put('lose_streak',o,bl)
    # projections
    pr=[(r['pts'], sum(x[3] or 0 for x in r['st'])) for r in g if sum(1 for x in r['st'] if x[3]) >= 7]
    put('vs_proj',o,statistics.mean(a-b for a,b in pr) if pr else 0); put('beat_proj_pct',o,sum(1 for a,b in pr if a>b)/max(1,len(pr)))
    # gut calls: started a FLEX-eligible/pos player projected lower than a same-position bench player
    gut=gutwin=0; chalkloss=0
    for r in g:
        for b in r['bn']:
            if b[3] is None or b[1] in ('K','DEF','?'): continue
            cands=[s_ for s_ in r['st'] if s_[1]==b[1] and s_[3] is not None and b[3]-s_[3]>=2]
            if cands:
                s_=min(cands,key=lambda x:x[3]); gut+=1; gutwin+= s_[2]>b[2]
    put('gut_calls',o,gut); put('gut_right',o,gutwin/max(1,gut))
    # roster composition
    starts=collections.Counter(); spts=collections.Counter(); 
    for r in g:
        for p,pos,v,_ in r['st']: starts[p]+=1; spts[p]+=v
    put('distinct_starters',o,len(starts)); put('max_starts',o,max(starts.values()))
    for pos in ('QB','K','DEF','TE'):
        put(f'distinct_{pos}',o,len([p for p in starts if ppos(p)==pos]))
    tot=sum(spts.values())
    for pos in ('QB','RB','WR','TE','K','DEF'): put(f'share_{pos}',o,sum(v for p,v in spts.items() if ppos(p)==pos)/tot)
    put('top_player_share',o,max(spts.values())/tot)
    fav=FAV[o]; put('fav_college_starts',o,sum(k for p,k in starts.items() if (P.get(p,{}).get('college') or '')==fav))
    ages=[(P.get(p,{}).get('age') or 0, k) for p,k in starts.items() if P.get(p,{}).get('age')]
    put('avg_age',o,sum(a*k for a,k in ages)/max(1,sum(k for a,k in ages)))
    put('bench_avg',o,statistics.mean(sum(x[2] for x in r['bn']) for r in g))
    put('zeros_started',o,sum(1 for r in g for x in r['st'] if x[2]<=0))
    put('k_avg',o,statistics.mean(sum(x[2] for x in r['st'] if x[1]=='K') for r in g)); put('def_avg',o,statistics.mean(sum(x[2] for x in r['st'] if x[1]=='DEF') for r in g))
    # playoffs
    po=[r for r in rows if r['o']==o and r['po'] and r['opp_pts'] is not None]
    put('po_games',o,len(po)); put('po_avg',o,statistics.mean(r['pts'] for r in po) if po else 0)
# brackets
titles=collections.Counter(); finals=collections.Counter(); appear=collections.Counter(); pw=collections.Counter(); pl=collections.Counter(); toilet=collections.Counter()
for sn in seasons:
    for br,cnt_w,cnt_l in ((json.load(open(f'{H}/winners_{sn}.json')),pw,pl),):
        teams=set()
        for m in br:
            for k in ('t1','t2'):
                if isinstance(m.get(k),int): teams.add(m[k])
            if m.get('w') and m.get('l') and not m.get('p') or (m.get('p')==1):
                pass
        for t in teams: appear[rid[sn][t]]+=1
        for m in br:
            if m.get('p') in (None,1) and m.get('w') and m.get('l'):
                pw[rid[sn][m['w']]]+=1; pl[rid[sn][m['l']]]+=1
            if m.get('p')==1: titles[rid[sn][m['w']]]+=1; finals[rid[sn][m['w']]]+=1; finals[rid[sn][m['l']]]+=1
    for m in json.load(open(f'{H}/losers_{sn}.json')):
        if m.get('p')==1: toilet[rid[sn][m['w']]]+=1
for o in OWN:
    put('playoff_apps',o,appear[o]); put('playoff_w',o,pw[o]); put('playoff_l',o,pl[o]); put('titles',o,titles[o]); put('finals',o,finals[o]); put('finals_lost',o,finals[o]-titles[o])
# seeds: regular season finish each year
fin=collections.defaultdict(list)
for h in S['history']:
    for i,r in enumerate(h['standings']): fin[r['owner']].append(i+1)
for o in OWN: put('avg_finish',o,statistics.mean(fin[o])); put('best_finish',o,min(fin[o])); put('worst_finish',o,max(fin[o])); put('finish_range',o,max(fin[o])-min(fin[o]))
# transactions / bids
for o in OWN:
    for k in ('bids','bids_won','bids_lost','faab_spent','zero_bids','max_bid','fa_adds','overpay','trades','unspent','moves'): put(k,o,0)
ov=collections.defaultdict(list)
for sn in seasons + ['2026']:
    if sn == '2026':
        T = []
        for _w in range(1, 19):
            _f = f'data/raw/transactions_{_w}.json'
            if os.path.exists(_f): T += json.load(open(_f))
    else: T=json.load(open(f'{H}/tx_{sn}.json'))
    bybid=collections.defaultdict(list)
    for t in T:
        if t['type']=='waiver' and t.get('adds'):
            pid=list(t['adds'])[0]; bybid[(t.get('leg'),pid)].append(t)
    for t in T:
        o=rid[sn].get((t.get('roster_ids') or [None])[0])
        if t['type']=='trade' and t['status']=='complete':
            for r_ in t.get('roster_ids') or []:
                if rid[sn].get(r_) in M['trades']: M['trades'][rid[sn][r_]]+=1
            continue
        if o not in M['bids']: continue
        b=int((t.get('settings') or {}).get('waiver_bid') or 0)
        if t['type']=='waiver':
            M['bids'][o]+=1
            if t['status']=='complete':
                M['bids_won'][o]+=1; M['faab_spent'][o]+=b; M['max_bid'][o]=max(M['max_bid'][o],b); M['zero_bids'][o]+= b==0
                others=[int((x.get('settings') or {}).get('waiver_bid') or 0) for x in bybid[(t.get('leg'),list(t['adds'])[0])] if x is not t]
                if others: ov[o].append(b-max(others))
            else: M['bids_lost'][o]+=1
        elif t['type']=='free_agent' and t['status']=='complete' and t.get('adds'): M['fa_adds'][o]+=1
    for r in (json.load(open(f'{H}/rosters_{sn}.json')) if sn != '2026' else []):
        o=rid[sn].get(r['roster_id'])
        if o in M['unspent']: M['unspent'][o]+=100-(r['settings'].get('waiver_budget_used') or 0); M['moves'][o]+=r['settings'].get('total_moves') or 0
for o in OWN: put('overpay',o,statistics.mean(ov[o]) if ov[o] else 0); put('contested_wins',o,len(ov[o])); put('bid_winpct',o,M['bids_won'][o]/max(1,M['bids'][o]))
# drafts
for o in OWN:
    for k in ('top2_share','rb_spend','wr_spend','qb_spend','te_spend','kdef_spend','dollar_players','max_pick'): put(k,o,0)
dn=collections.Counter()
for sn in seasons:
    D=json.load(open(f'{H}/draft_{sn}.json')); U={u['user_id']:DISPLAY.get(u['display_name'],u['display_name']) for u in json.load(open(f'{H}/users_{sn}.json'))}
    by=collections.defaultdict(list)
    for p in D['picks']: by[U.get(p.get('picked_by')) or rid[sn].get(p.get('roster_id'))].append((int(p['metadata'].get('amount') or 0), ppos(p['player_id'])))
    for o,ps in by.items():
        if o not in FAV: continue
        tot=sum(a for a,_ in ps) or 1; dn[o]+=1; srt=sorted(a for a,_ in ps)
        M['top2_share'][o]+=sum(srt[-2:])/tot; M['max_pick'][o]=max(M['max_pick'][o],srt[-1]); M['dollar_players'][o]+=sum(1 for a,_ in ps if a<=1)
        for pos,k in (('RB','rb_spend'),('WR','wr_spend'),('QB','qb_spend'),('TE','te_spend')): M[k][o]+=sum(a for a,q in ps if q==pos)/tot
        M['kdef_spend'][o]+=sum(a for a,q in ps if q in ('K','DEF'))
for o in OWN:
    for k in ('top2_share','rb_spend','wr_spend','qb_spend','te_spend'): M[k][o]/=max(1,dn[o])
# ices
ic=collections.Counter(); 
for r in reg:
    for x in r['st']:
        if x[2]<=0: ic[r['o']]+=1
for o in OWN: put('ices',o,ic[o])
X = {o: {} for o in OWN}
for h in S['history']:
    for i, r in enumerate(h['standings']):
        if r['owner'] in X: X[r['owner']].setdefault('fin', {})[str(h['season'])] = i + 1
for o in OWN:
    X[o]['seasons'] = len(X[o].get('fin', {})); X[o]['school'] = FAV[o]
if __name__ == '__main__':
    # ---------- report: each owner's most extreme traits ----------
    Z={}
    for k,v in M.items():
        xs=list(v.values()); mu=statistics.mean(xs); sd=statistics.pstdev(xs) or 1
        Z[k]={o:(v[o]-mu)/sd for o in v}
    for o in OWN:
        ex=sorted(((abs(Z[k][o]),k) for k in M), reverse=True)[:9]
        print(f'\n== {o}')
        for a,k in ex:
            order=sorted(M[k],key=lambda x:-M[k][x]); print(f'   {k:20s} {M[k][o]:9.2f}  z {Z[k][o]:+.2f}  rank {order.index(o)+1}/12')
