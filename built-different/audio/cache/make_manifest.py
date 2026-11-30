# builds the voice-recording manifest -> cache/vox_manifest.json
import json, os
HERE=os.path.dirname(os.path.abspath(__file__))
V={'ravi':'Microsoft Ravi','heera':'Microsoft Heera','david':'Microsoft David','zira':'Microsoft Zira','mark':'Microsoft Mark'}
LANG={'ravi':'en-IN','heera':'en-IN','david':'en-US','zira':'en-US','mark':'en-US'}
jobs=[]
def esc(t): return t.replace('&','&amp;')
def add(id_, v, text, rate=1.0, pitch=1.0, pros=''):
    body=text if text.lstrip().startswith('<') else esc(text)
    if pros: body=f'<prosody {pros}>{body}</prosody>'
    ssml=(f'<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="{LANG[v]}">'
          f'<voice name="{V[v]}">{body}</voice></speak>')
    jobs.append(dict(id=id_, voice=V[v], ssml=ssml, rate=rate, pitch=pitch))
def ph(ipa,t): return f'<phoneme alphabet="ipa" ph="{ipa}">{t}</phoneme>'

# --- THEN, factory PA -------------------------------------------------------------------------
PA={'doctor':'Doctor.','engineer':'Engineer.','girls':'Girls.','kitchen':'Kitchen.','boys_dont_cry':"Boys don't cry.",
    'boys':'Boys.','dont':"Don't.",'cry':'Cry.','girls_kitchen':'Girls. Kitchen.'}
for k,t in PA.items():
    for v in ('ravi','heera'):
        for i,(rt,pt) in enumerate(((0.75,0.85),(0.85,1.0),(1.0,0.9),(1.0,1.0),(1.15,1.0),(1.3,1.0),(1.0,1.2),(1.5,1.1))):
            add(f'{k}_{v}_{i}',v,t,rt,pt)
        add(f'{k}_{v}_x',v,t.replace('.','!'),1.0,1.15,'volume="x-loud"')
# --- NOW, careers -----------------------------------------------------------------------------
CAREER={'rockstar':'Rockstar!','cricketer':'Cricketer!','painter':'Painter!','filmmaker':'Filmmaker!',
        'coder':'Coder!','doctorj':'Doctor!','dancer':'Dancer!','anything':'Anything!'}
for k,t in CAREER.items():
    for v in V:
        takes=((1.0,1.2),(1.25,1.25),(1.5,1.3),(1.75,1.35),(1.25,1.45),(1.0,1.0)) if v in('ravi','heera') else ((1.0,1.2),(1.4,1.3))
        for i,(rt,pt) in enumerate(takes):
            add(f'{k}_{v}_{i}',v,t,rt,pt)
# --- finale -----------------------------------------------------------------------------------
for v in V:
    for i,(rt,pt) in enumerate(((1.0,1.0),(1.0,1.25),(0.85,1.2),(1.2,1.35),(1.0,1.45))):
        add(f'class81_{v}_{i}',v,'Class eighty-one!',rt,pt)
        add(f'builtdiff_{v}_{i}',v,'Built different!',rt,pt)
        add(f'built_{v}_{i}',v,'Built!',rt,pt)
        add(f'different_{v}_{i}',v,'Different!',rt,pt)
    for i,w in enumerate(('Class!','Eighty!','One!','Eighty one!')):
        add(f'c81w{i}_{v}',v,w,1.0,1.25)
# --- WAAH and crowd vocabulary ----------------------------------------------------------------
for v in V:
    waah={'a':ph('wɑː','waah')+'!','b':'Wah!','c':'Waah!','d':'Wow!','e':ph('wɑː','wah')+' '+ph('wɑː','wah')+'!'}
    if v in('ravi','heera'): waah['f']=ph('ʋɑːɦ','vaah')+'!'
    for k,t in waah.items():
        add(f'waah{k}_{v}_0',v,t,0.8,1.25); add(f'waah{k}_{v}_1',v,t,1.0,1.5)
    for k,t in {'hey':'Hey!','yay':'Yay!','woo':'Woo!','oh':'Oh!','yeah':'Yeah!','aww':'Aww.','haha':'Ha ha ha ha!','hoi':'Hoy!','oye':'Oye!','bravo':'Bravo!','ah':'Aah!'}.items():
        add(f'{k}_{v}_0',v,t,0.9,1.15); add(f'{k}_{v}_1',v,t,1.1,1.4)
# --- log kya kahenge ---------------------------------------------------------------------------
IP={'ipa1':' '.join((ph('loːɡ','log'),ph('kjɑː','kya'),ph('kəheːŋɡeː','kahenge'))),
    'ipa2':' '.join((ph('loːɡ','log'),ph('kjɑː','kya'),ph('kəˈɦeːn.ɡeː','kahenge'))),
    'txt1':'log kya kahenge','txt2':'loag kya kahengay?','txt3':'loge kyaa kahenge?'}
US={'ipa1':' '.join((ph('loʊɡ','log'),ph('kjɑ','kya'),ph('kəˈheɪŋɡeɪ','kahenge'))),'txt2':'lohg kyah kuh-heng-gay'}
for v in V:
    for k,t in (IP if v in('ravi','heera') else US).items():
        for i,(rt,pt) in enumerate(((0.8,1.0),(1.0,1.0),(1.2,1.1))):
            add(f'lkk_{k}_{v}_{i}',v,t,rt,pt)
# --- walla: neutral chatter to be chopped into an unintelligible crowd murmur -------------------
W=["Good morning everybody, how are you today? I am very happy to see all of you here. Please come and sit down.",
   "Did you see that? It was so beautiful, I could not believe my eyes. Come here, look at this one, quickly.",
   "Where is your brother? He went to get some tea and samosas. Tell him to bring some for me also, please.",
   "What a lovely evening it is. The lights are wonderful, the music is wonderful, and everybody is dancing together."]
for v in V:
    for i,t in enumerate(W):
        add(f'walla_{v}_{i}',v,t,1.1,1.0+0.12*i)
json.dump(jobs,open(os.path.join(HERE,'vox_manifest.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=0)
print(len(jobs),'jobs')
