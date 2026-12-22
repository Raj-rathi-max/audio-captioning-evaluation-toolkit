"""Deterministic, explainable text metrics. No external AI calls."""
from collections import Counter
import unicodedata as ud
from .cases import CASES, BY_ID

def normalize(text):
    text=ud.normalize("NFC",text.casefold())
    return " ".join("".join(ch if ud.category(ch)[0] in "LMN" else " " for ch in text).split())

def tokenize(text):
    return normalize(text).split()

def edits(ref, cand, evidence=False):
    """Levenshtein distance and deterministic S/D/I backtrace (match, substitute, delete, insert)."""
    n,m=len(ref),len(cand)
    d=[[0]*(m+1) for _ in range(n+1)]
    for i in range(n+1):d[i][0]=i
    for j in range(m+1):d[0][j]=j
    for i in range(1,n+1):
        for j in range(1,m+1):
            d[i][j]=min(d[i-1][j-1]+(ref[i-1]!=cand[j-1]),d[i-1][j]+1,d[i][j-1]+1)
    i,j=n,m
    s=dele=ins=0; ops=[]
    while i or j:
        if i and j and ref[i-1]==cand[j-1] and d[i][j]==d[i-1][j-1]:
            op=("match",ref[i-1],cand[j-1]);i-=1;j-=1
        elif i and j and d[i][j]==d[i-1][j-1]+1:
            op=("substitution",ref[i-1],cand[j-1]);s+=1;i-=1;j-=1
        elif i and d[i][j]==d[i-1][j]+1:
            op=("deletion",ref[i-1],None);dele+=1;i-=1
        else:
            op=("insertion",None,cand[j-1]);ins+=1;j-=1
        if evidence:ops.append({"type":op[0],"reference":op[1],"candidate":op[2]})
    return {"errors":s+dele+ins,"substitutions":s,"deletions":dele,"insertions":ins,"reference_length":n,"rate":round((s+dele+ins)/n,6) if n else None,**({"alignment":ops[::-1]} if evidence else {})}

def contains_phrase(text, phrase):
    needle=normalize(phrase)
    return bool(needle) and f" {needle} " in f" {normalize(text)} "

def evaluate(reference,candidate,required=(),forbidden=(),task="Transcription"):
    if not tokenize(reference):raise ValueError("Reference must contain at least one letter or number.")
    r,h=tokenize(reference),tokenize(candidate)
    w=edits(r,h,True)
    ch=edits(list("".join(r)),list("".join(h)))
    overlap=sum((Counter(r)&Counter(h)).values())
    f1=2*overlap/(len(r)+len(h)) if r or h else 1
    required_evidence=[{"phrase":p,"present":contains_phrase(candidate,p)} for p in required]
    forbidden_evidence=[{"phrase":p,"present":contains_phrase(candidate,p)} for p in forbidden]
    coverage=sum(x["present"] for x in required_evidence)/len(required_evidence) if required_evidence else 1
    blocked=any(x["present"] for x in forbidden_evidence) or coverage<1
    # For translation/captioning these are reference-based lexical checks, not semantic model accuracy.
    score=round(100*(.45*max(0,1-w["rate"])+.25*max(0,1-ch["rate"])+.30*coverage),1)
    verdict="FAIL" if blocked or w["rate"]>.25 or ch["rate"]>.25 else ("PASS" if w["errors"]==0 and ch["errors"]==0 else "REVIEW")
    return {"task":task,"verdict":verdict,"score":score,"wer":w,"cer":ch,
        "token_f1":round(f1,6),"coverage":round(coverage,6),"required":required_evidence,"forbidden":forbidden_evidence,
        "gate_triggered":blocked,"method":"NFC/case-fold, letters/marks/numbers; word edits and non-space Unicode code-point edits; reference-based, not semantic."}

def evaluate_case(case_id,candidate=None):
    c=BY_ID[case_id]
    return evaluate(c.reference,c.candidate if candidate is None else candidate,c.required,c.forbidden,c.task)

def benchmark():
    rows=[]
    for c in CASES:
        result=evaluate_case(c.id)
        rows.append({"id":c.id,"title":c.title,"task":c.task,"language":c.language,"expected":c.expected,**result})
    def aggregate(data):
        w=sum(x["wer"]["reference_length"] for x in data);ch=sum(x["cer"]["reference_length"] for x in data)
        return {"cases":len(data),"wer":round(sum(x["wer"]["errors"] for x in data)/w,6) if w else None,
                "cer":round(sum(x["cer"]["errors"] for x in data)/ch,6) if ch else None,
                "mean_score":round(sum(x["score"] for x in data)/len(data),1) if data else None,
                "verdicts":{v:sum(x["verdict"]==v for x in data) for v in ("PASS","REVIEW","FAIL")},
                "expected_matches":sum(x["verdict"]==x["expected"] for x in data)}
    return {"summary":aggregate(rows),"by_task":{t:aggregate([x for x in rows if x["task"]==t]) for t in sorted({x["task"] for x in rows})},
            "by_language":{l:aggregate([x for x in rows if x["language"]==l]) for l in sorted({x["language"] for x in rows})},"rows":rows}
