"""Instruction costs for each ordered table record in the ten all-item sequences."""
from analyse import traces,sizes,write,Counter,defaultdict,campaign
from statistics import mean
labels=['Health bonus','Armour bonus','Stimpack','Medikit','Soul sphere','Green armour','Blue armour',
        'Blue key','Yellow key','Red key','Invisibility','Radiation suit','Map','Light visor',
        'Clip','Box of bullets','Shells','Box of shells','Rocket','Box of rockets','Shotgun','Chaingun',
        'Rocket launcher','Chainsaw','Backpack']
counts=defaultdict(list)
ids={}
actual=Counter()
for t in traces:
    if t['group']=='items':
        j=int(t['index'])%25
        if j in ids:assert ids[j]==t['kind']
        ids[j]=t['kind']
        counts[j,t['name']].append(int(t['instructions']))
    elif t['name']=='astra' and t['group']=='near' and t['taken']=='1':
        actual[t['kind']]+=1
table=[]
for j,label in enumerate(labels):
    assert all(len(counts[j,n])==10 for n in sizes)
    table.append(dict(row=j+1,type=ids[j],item=label,route_collections=actual[ids[j]],
                      **{n:mean(counts[j,n]) for n in sizes}))
assert sum(r['route_collections'] for r in table)==157
if __name__=='__main__':write(campaign+'items.csv',table)
