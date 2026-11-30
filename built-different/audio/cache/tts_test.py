import json, html
def ssml(voice, body, lang="en-IN"):
    return (f'<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="{lang}">'
            f'<voice name="{voice}">{body}</voice></speak>')
jobs=[]
for v,tag in (("Microsoft Ravi","ravi"),("Microsoft Heera","heera")):
    jobs.append(dict(id=f"t_{tag}_doctor_plain",voice=v,ssml=ssml(v,"Doctor.")))
    jobs.append(dict(id=f"t_{tag}_engineer_slow",voice=v,ssml=ssml(v,'<prosody rate="-15%" pitch="+10%">Engineer.</prosody>')))
    jobs.append(dict(id=f"t_{tag}_lkk_plain",voice=v,ssml=ssml(v,'log kya kahenge?')))
    jobs.append(dict(id=f"t_{tag}_lkk_ipa",voice=v,ssml=ssml(v,'<phoneme alphabet="ipa" ph="loːɡ">log</phoneme> <phoneme alphabet="ipa" ph="kjɑː">kya</phoneme> <phoneme alphabet="ipa" ph="kəheːŋɡeː">kahenge</phoneme>')))
    jobs.append(dict(id=f"t_{tag}_waah_ipa",voice=v,ssml=ssml(v,'<phoneme alphabet="ipa" ph="wɑː">waah</phoneme>!')))
    jobs.append(dict(id=f"t_{tag}_built",voice=v,ssml=ssml(v,'<prosody volume="x-loud" pitch="+25%">Built different!</prosody>')))
json.dump(jobs,open("tts_test.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
print(len(jobs))
