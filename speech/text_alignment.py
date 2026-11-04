"""Conservative English equivalences for word coverage, never acoustic scoring."""
import re, unicodedata
from difflib import SequenceMatcher

CONTRACTIONS={"i'm":"i am","you're":"you are","we're":"we are","they're":"they are","he's":"he is","she's":"she is","it's":"it is","that's":"that is","what's":"what is","how's":"how is","where's":"where is","there's":"there is","don't":"do not","doesn't":"does not","didn't":"did not","isn't":"is not","aren't":"are not","wasn't":"was not","weren't":"were not","can't":"can not","won't":"will not","wouldn't":"would not","shouldn't":"should not","couldn't":"could not","i've":"i have","we've":"we have","they've":"they have","you've":"you have","i'll":"i will","we'll":"we will","you'll":"you will","let's":"let us"}
ONES='zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split()
TENS=dict(zip('twenty thirty forty fifty sixty seventy eighty ninety'.split(),range(20,100,10)))

def tokens(text):
    value=unicodedata.normalize('NFKC',text).lower().replace('’',"'").replace('‘',"'")
    value=re.sub(r'\b([ap])\s*\.\s*m\.?',r'\1m',value)
    value=re.sub(r'\b([ap])\s+m\b',r'\1m',value)
    value=re.sub(r'\bcannot\b','can not',value)
    value=re.sub(r"\bo[' ]clock\b",'',value)
    value=re.sub(r'\b(\d{1,2}):(\d{2})\b',lambda m:str(int(m[1]))+(' '+str(int(m[2])) if int(m[2]) else ''),value)
    value=re.sub(r'\b(\d+)\s*[-–]\s*(\d+)\b',r'\1 to \2',value)
    value=re.sub(r"[a-z]+(?:'[a-z]+)?",lambda m:CONTRACTIONS.get(m[0],m[0]),value)
    words=re.findall(r"[a-z]+(?:'[a-z]+)?|\d+",value);out=[];i=0
    while i<len(words):
        w=words[i];n=ONES.index(w) if w in ONES else TENS.get(w)
        if n is not None:
            if 0<n<10 and i+1<len(words) and words[i+1]=='hundred':
                n*=100;i+=1
                if i+1<len(words) and words[i+1]=='and':i+=1
                if i+1<len(words) and words[i+1] in TENS:
                    n+=TENS[words[i+1]];i+=1
                    if i+1<len(words) and words[i+1] in ONES[1:10]:n+=ONES.index(words[i+1]);i+=1
                elif i+1<len(words) and words[i+1] in ONES[1:]:n+=ONES.index(words[i+1]);i+=1
            elif w in TENS and i+1<len(words) and words[i+1] in ONES[1:10]:n+=ONES.index(words[i+1]);i+=1
            out.append(str(n))
        else:out.append(str(int(w)) if w.isdigit() else w)
        i+=1
    return out

def coverage(reference,transcript):
    expected=tokens(reference);heard=tokens(transcript)
    equal=sum(x.size for x in SequenceMatcher(None,expected,heard,autojunk=False).get_matching_blocks())
    return round(100*equal/max(1,len(expected)),1)
