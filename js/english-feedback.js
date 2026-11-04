/* Word alignment is separate from acoustic assessment. Also usable by Node tests. */
"use strict";
const EnglishFeedback = (() => {
  const contractions={"i'm":"i am","you're":"you are","we're":"we are","they're":"they are","he's":"he is","she's":"she is","it's":"it is","that's":"that is","what's":"what is","how's":"how is","where's":"where is","there's":"there is","don't":"do not","doesn't":"does not","didn't":"did not","isn't":"is not","aren't":"are not","wasn't":"was not","weren't":"were not","can't":"can not","won't":"will not","wouldn't":"would not","shouldn't":"should not","couldn't":"could not","i've":"i have","we've":"we have","they've":"they have","you've":"you have","i'll":"i will","we'll":"we will","you'll":"you will","let's":"let us"};
  const ones="zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(" ");
  const tens={twenty:20,thirty:30,forty:40,fifty:50,sixty:60,seventy:70,eighty:80,ninety:90};
  function tokens(text) {
    let value=String(text).normalize("NFKC").toLowerCase().replace(/[’‘]/g,"'");
    value=value.replace(/\b([ap])\s*\.\s*m\.?/g,"$1m").replace(/\b([ap])\s+m\b/g,"$1m").replace(/\bcannot\b/g,"can not").replace(/\bo[' ]clock\b/g,"");
    value=value.replace(/\b\d{1,2}:\d{2}\b/g,x=>{const [h,m]=x.split(":");return Number(h)+(Number(m)?" "+Number(m):"");});
    value=value.replace(/\b(\d+)\s*[-–]\s*(\d+)\b/g,"$1 to $2");
    value=value.replace(/[a-z]+(?:'[a-z]+)?/g,w=>contractions[w]||w);
    const words=value.match(/[a-z]+(?:'[a-z]+)?|\d+/g)||[];const out=[];
    for(let i=0;i<words.length;i++) {
      let w=words[i],n=ones.indexOf(w);
      if(n>=0||tens[w]) {
        n=n>=0?n:tens[w];
        if(n>0&&n<10&&words[i+1]==="hundred") {n*=100;i++;if(words[i+1]==="and")i++;const t=tens[words[i+1]];const o=ones.indexOf(words[i+1]);if(t){n+=t;i++;const u=ones.indexOf(words[i+1]);if(u>0&&u<10){n+=u;i++;}}else if(o>0){n+=o;i++;}}
        else if(tens[w]) {const u=ones.indexOf(words[i+1]);if(u>0&&u<10){n+=u;i++;}}
        out.push(String(n));
      } else out.push(/^\d+$/.test(w)?String(Number(w)):w);
    }
    return out;
  }
  function align(expected,heard) {
    const a=tokens(expected),b=tokens(heard);const dp=Array.from({length:a.length+1},()=>Array(b.length+1).fill(0));
    for(let i=0;i<=a.length;i++)dp[i][0]=i;for(let j=0;j<=b.length;j++)dp[0][j]=j;
    for(let i=1;i<=a.length;i++)for(let j=1;j<=b.length;j++)dp[i][j]=Math.min(dp[i-1][j-1]+Number(a[i-1]!==b[j-1]),dp[i-1][j]+1,dp[i][j-1]+1);
    let i=a.length,j=b.length;const changes=[];let matched=0;
    while(i||j) {
      if(i&&j&&a[i-1]===b[j-1]&&dp[i][j]===dp[i-1][j-1]){matched++;i--;j--;}
      else if(i&&j&&dp[i][j]===dp[i-1][j-1]+1){changes.push({type:"different",expected:a[--i],heard:b[--j]});}
      else if(i&&dp[i][j]===dp[i-1][j]+1){changes.push({type:"missing",expected:a[--i],heard:""});}
      else {changes.push({type:"extra",expected:"",heard:b[--j]});}
    }
    const reordered=a.length===b.length&&a.slice().sort().join(" ")===b.slice().sort().join(" ")&&a.join(" ")!==b.join(" ");
    return {changes:changes.reverse(),reordered,matched,expectedCount:a.length};
  }
  function suggestions(result,expected) {
    const acoustic=(result.words||[]).filter(w=>w.errorType==="Mispronunciation" || (w.phonemes||[]).some(p=>typeof p.accuracy==="number"&&p.accuracy<60)).sort((a,b)=>(a.accuracy??100)-(b.accuracy??100)).map(w=>({kind:"sound",word:w.word,phones:(w.phonemes||[]).slice().sort((a,b)=>(a.accuracy??100)-(b.accuracy??100)).slice(0,2)}));
    const diff=align(expected,result.transcript||"");
    const text=diff.changes.map(c=>({kind:"text",...c,word:c.expected||c.heard}));
    const seen=new Set();const combined=[];
    for(const s of [...acoustic,...text]) {const k=s.word.toLowerCase();if(!seen.has(k)){seen.add(k);combined.push(s);}if(combined.length===2)break;}
    return {suggestions:combined,diff};
  }
  return {tokens,align,suggestions};
})();
if(typeof module!=="undefined") module.exports=EnglishFeedback;
