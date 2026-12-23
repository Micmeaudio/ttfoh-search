import sys, re, json, math, html, os
from collections import Counter, defaultdict
import requests, feedparser

ID = 1435214503
FEED = "https://blakehillhouse.libsyn.com/rss"
NAME = "True Tales From Old Houses"

STOP = set("""a about above after again all also am an and any are as at be because been before being but by can could did do does doing down during each few for from further had has have having he her here him his how i if in into is it its just like me more most my no nor not now of off on once only or other our out over own really same she so some such than that the their them then there these they this those through to too under until up very was we were what when where which while who why will with would you your yeah okay one get got going know think want need make""".split())
SUF = sorted(["ations","ation","ating","ate","ators","ator","ings","ing","ions","ion","ments","ment","ness","ers","er","ed","es","e","s","ly","ship","ity","ies","y"], key=len, reverse=True)

GROUPS = [
 ["restore","restoration","renovate","renovation","rehab","rehabilitation","preserve","preservation","historic preservation","adaptive reuse","fixer upper"],
 ["paint","paint removal","lead paint","infrared paint remover","strip","stripping","refinish","refinishing","varnish","shellac","plaster","plastering","lime plaster"],
 ["window","windows","sash","storm window","glazing","window restoration","wood windows"],
 ["foundation","masonry","brick","mortar","lime mortar","stone","chimney","chimney repair","roof","roofing","slate","shingle"],
 ["plumbing","wiring","electrical","knob and tube","furnace","boiler","radiator","hvac","insulation","heating system"],
 ["ghost","haunted","haunting","paranormal","spooky","supernatural","ghost story","spirit","unexplained"],
 ["history","historic","house history","research","deed","archive","genealogy","national register","landmark","historic district"],
 ["craftsmanship","craftsperson","craftsman","artisan","skilled trades","woodworking","carpentry","joinery","stained glass"],
 ["buy","buying","house hunting","real estate","realtor","inspection","mortgage","first old house"],
 ["tool","tools","tool talk","diy","power tools","hand tools"],
 ["design","decor","wallpaper","interior design","color","historic colors","kitchen","bathroom"],
 ["garden","landscaping","barn","outbuilding","porch","front porch"],
 ["budget","cost","grant","tax credit","historic tax credit","insurance","funding"],
 ["listener","listener story","listener stories","q&a","mailbag"],
]

def tokens(s):
    return [w for w in re.findall(r"[a-z0-9]+", s.lower()) if len(w) > 1 and w not in STOP]

def stem(w):
    if len(w) < 4: return w
    for s in SUF:
        if s == "s" and w.endswith("ss"): continue
        if w.endswith(s) and len(w) - len(s) >= 3:
            w = w[:-len(s)]; break
    if w.endswith("at") and len(w) >= 5: w = w[:-2]
    return w

def clean(t):
    t = re.sub(r"<[^>]+>", " ", t or "")
    return re.sub(r"\s+", " ", html.unescape(t)).strip()

def build():
    if FEED:
        feed = FEED
    else:
        r = requests.get(f"https://itunes.apple.com/lookup?id={ID}", timeout=30).json()
        feed = r["results"][0]["feedUrl"]
    d = feedparser.parse(feed)
    eps = []
    for e in d.entries:
        parts = [e.get("summary", "")] + [c.get("value", "") for c in e.get("content", [])]
        desc = max((clean(p) for p in parts), key=len)
        m = re.search(r"episode\s+(\d+)", desc, re.I)
        tm = re.match(r"\s*(\d+)\s*:", e.get("title", ""))
        num = str(e.get("itunes_episode", "")) or (tm.group(1) if tm else (m.group(1) if m else ""))
        dt = e.get("published", "")[:16]
        ym = re.search(r"\d{4}", dt)
        eps.append({"t": e.get("title", ""), "dt": dt, "y": ym.group(0) if ym else "",
                    "n": num, "l": e.get("link", ""), "d": desc})
    json.dump(eps, open("episodes.json", "w", encoding="utf-8"), indent=1)
    short = sum(1 for e in eps if len(e["d"]) < 300)
    print(f"{len(eps)} episodes saved. {short} have notes under 300 characters.")

def bc(x):
    return x.bit_count() if hasattr(x, "bit_count") else bin(x).count("1")

def analyze(eps):
    N = len(eps); idx = defaultdict(list); dl = []; disp = defaultdict(Counter); bits = defaultdict(int)
    for i, e in enumerate(eps):
        ws = tokens(e["t"]); wd = tokens(e["d"] + " " + e.get("text", ""))
        c = Counter(stem(w) for w in ws * 3 + wd)
        for w in set(ws + wd): disp[stem(w)][w] += 1
        for s, tf in c.items():
            idx[s].append([i, tf]); bits[s] |= 1 << i
        dl.append(sum(c.values()))
    elig = [s for s, p in idx.items() if 3 <= len(p) <= 0.2 * N and len(s) >= 3]
    B = [bits[s] for s in elig]; df = [len(idx[s]) for s in elig]
    nb = defaultdict(list)
    for a in range(len(elig)):
        Ba = B[a]
        for b in range(a + 1, len(elig)):
            co = bc(Ba & B[b])
            if co >= 3:
                cs = co / math.sqrt(df[a] * df[b])
                if cs >= 0.25:
                    nb[a].append((cs, b)); nb[b].append((cs, a))
    rel = {}
    for a, l in nb.items():
        l.sort(reverse=True)
        rel[elig[a]] = [[elig[b], round(cs, 2)] for cs, b in l[:6]]
    return idx, dl, rel, disp

def groups_prepared():
    return [{"stems": sorted({stem(x.lower()) for x in g if " " not in x}),
             "phrases": [x.lower() for x in g if " " in x]} for g in GROUPS]

HTML = r"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>__NAME__: Search</title>
<style>
:root{--bg:#f5f6fa;--card:#fff;--text:#1f2430;--muted:#6b7280;--accent:#2f5bea;--line:#e5e7ee;--mark:#ffe58f;--dtag:#d9f5e1;--dtxt:#146c2e;--xtag:#eceef3}
@media (prefers-color-scheme:dark){:root{--bg:#12141a;--card:#1b1e27;--text:#e8eaf0;--muted:#98a0b3;--accent:#7b9bff;--line:#2a2e3a;--mark:#6b5a12;--dtag:#173a24;--dtxt:#7fe0a0;--xtag:#2a2e3a}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--text);font:16px/1.5 "Segoe UI",system-ui,sans-serif}
header{background:linear-gradient(135deg,#1f3fae,#2f5bea 60%,#5b86ff);color:#fff;padding:38px 20px 70px;text-align:center}
header h1{margin:0;font-size:30px;letter-spacing:-.5px}
header p{margin:6px 0 0;opacity:.85}
main{max-width:860px;margin:-42px auto 60px;padding:0 16px}
.panel{background:var(--card);border-radius:16px;padding:18px;box-shadow:0 8px 28px rgba(20,30,70,.14)}
#q{width:100%;font-size:19px;padding:15px 18px;border:2px solid var(--line);border-radius:12px;background:var(--bg);color:var(--text);outline:none}
#q:focus{border-color:var(--accent)}
.ctl{display:flex;gap:16px;align-items:center;flex-wrap:wrap;margin-top:12px;color:var(--muted);font-size:14px}
select{font-size:14px;padding:7px 10px;border-radius:8px;border:1px solid var(--line);background:var(--card);color:var(--text)}
#c{margin:22px 4px 4px;font-weight:600}
#x{margin:0 4px 12px;color:var(--muted);font-size:13px}
.r{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px 18px;margin:12px 0;transition:.15s}
.r:hover{transform:translateY(-2px);box-shadow:0 6px 18px rgba(20,30,70,.12);border-color:var(--accent)}
.r a{color:var(--text);text-decoration:none;font-size:18px}
.r a:hover{color:var(--accent)}
.m{color:var(--muted);font-size:13px;margin:4px 0 8px}
.r div:last-child{opacity:.88;font-size:15px}
mark{background:var(--mark);color:inherit;border-radius:3px;padding:0 2px}
.tag{font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.5px;padding:2px 9px;border-radius:99px;margin-left:8px;vertical-align:middle}
.d{background:var(--dtag);color:var(--dtxt)}.x{background:var(--xtag);color:var(--muted)}
#more{display:block;margin:20px auto;padding:12px 28px;font-size:15px;font-weight:600;color:#fff;background:var(--accent);border:0;border-radius:10px;cursor:pointer}
#more:hover{opacity:.9}
</style>
<header><h1>__NAME__</h1><p>Search every episode by topic</p></header>
<main>
<div class="panel">
<input type="text" id="q" placeholder="Search a topic, e.g. plaster, windows, ghost stories" autofocus>
<div class="ctl">
<select id="y"><option value="">All years</option></select>
<label><input type="checkbox" id="r" checked> Include related terms</label>
</div></div>
<div id="c"></div><div id="x"></div><div id="out"></div><button id="more" hidden>Show more</button>
</main>
<script>
const D=__DATA__,SUF=__SUF__,STOP=new Set(__STOP__),$=id=>document.getElementById(id);
const E=D.eps,N=E.length,avg=D.dl.reduce((a,b)=>a+b,0)/N;
function stem(w){if(w.length<4)return w;for(const s of SUF){if(s==="s"&&w.endsWith("ss"))continue;if(w.endsWith(s)&&w.length-s.length>=3){w=w.slice(0,-s.length);break}}if(w.endsWith("at")&&w.length>=5)w=w.slice(0,-2);return w}
const toks=s=>(s.toLowerCase().match(/[a-z0-9]+/g)||[]).filter(w=>w.length>1&&!STOP.has(w));
const esc=s=>s.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
[...new Set(E.map(e=>e.y).filter(Boolean))].sort().reverse().forEach(y=>$("y").add(new Option(y,y)));
let res=[],shown=30,P=null;
function plan(q){
 const ql=q.toLowerCase(),direct=new Map(),rel=new Map(),phrases=new Set();
 toks(q).map(stem).forEach(s=>direct.set(s,1));
 D.groups.forEach(g=>{
  if(g.stems.some(s=>direct.has(s))||g.phrases.some(p=>ql.includes(p))){
   g.stems.forEach(s=>{if(!direct.has(s))rel.set(s,Math.max(rel.get(s)||0,.7))});
   g.phrases.forEach(p=>phrases.add(p))}});
 [...direct.keys()].forEach(s=>(D.rel[s]||[]).forEach(([t,c])=>{if(!direct.has(t))rel.set(t,Math.max(rel.get(t)||0,.5*c))}));
 return {ql,direct,rel,phrases}}
const hit=w=>{const s=stem(w);return P.direct.has(s)||P.rel.has(s)};
function snip(e){
 const b=e.d;let p=-1,m;const re=/[A-Za-z0-9]+/g;
 while((m=re.exec(b))){if(hit(m[0].toLowerCase())){p=m.index;break}}
 if(p<0){const bl=b.toLowerCase();for(const ph of P.phrases){const k=bl.indexOf(ph);if(k>=0&&(p<0||k<p))p=k}}
 const a=Math.max(0,p-120),t=b.slice(a,a+360);
 return (a>0?"...":"")+t.replace(/([A-Za-z0-9]+)|([^A-Za-z0-9]+)/g,(s,w,o)=>w?(hit(w.toLowerCase())?"<mark>"+w+"</mark>":w):esc(o))+"..."}
function run(){
 const q=$("q").value.trim();shown=30;
 if(!q){$("out").innerHTML="";$("c").textContent="";$("x").textContent="";$("more").hidden=true;return}
 P=plan(q);if(!$("r").checked){P.rel.clear();P.phrases.clear()}
 const yr=$("y").value,sc=new Float64Array(N),dir=new Uint8Array(N),cnt=new Uint8Array(N);
 const add=(s,w,isD)=>{const p=D.idx[s];if(!p)return;const idf=Math.log(1+(N-p.length+.5)/(p.length+.5));
  p.forEach(([i,tf])=>{sc[i]+=w*idf*tf*2.2/(tf+1.2*(.25+.75*D.dl[i]/avg));if(isD){dir[i]=1;cnt[i]++}})};
 P.direct.forEach((w,s)=>add(s,w,true));P.rel.forEach((w,s)=>add(s,w,false));
 res=[];
 E.forEach((e,i)=>{
  const b=(e.t+" "+e.d).toLowerCase();
  P.phrases.forEach(p=>{if(b.includes(p))sc[i]+=1.4});
  if(P.direct.size>1){if(cnt[i]===P.direct.size)sc[i]*=1.5;if(b.includes(P.ql)){sc[i]+=3;dir[i]=1}}
  if(sc[i]>0&&(!yr||e.y===yr))res.push([sc[i],i,dir[i]])});
 res.sort((a,b)=>b[0]-a[0]);
 const chips=[...P.rel.keys()].map(s=>D.disp[s]||s).concat([...P.phrases]);
 $("x").textContent=chips.length?"Also searching: "+chips.slice(0,40).join(", "):"";
 render()}
function render(){
 const nd=res.filter(r=>r[2]).length;
 $("c").textContent=res.length+" episodes matched ("+nd+" direct, "+(res.length-nd)+" related)";
 $("out").innerHTML=res.slice(0,shown).map(([s,i,d])=>{const e=E[i];
  return `<div class="r"><a href="${e.l}" target="_blank"><b>${esc(e.t)}</b></a> <span class="tag ${d?"d":"x"}">${d?"Direct":"Related"}</span><div class="m">Ep ${e.n||"?"} | ${e.dt}</div><div>${snip(e)}</div></div>`}).join("");
 $("more").hidden=res.length<=shown}
$("q").oninput=run;$("y").onchange=run;$("r").onchange=run;
$("more").onclick=()=>{shown+=30;render()};
</script>"""

def site():
    eps = json.load(open("episodes.json", encoding="utf-8"))
    idx, dl, rel, disp = analyze(eps)
    groups = groups_prepared()
    need = {t for l in rel.values() for t, _ in l} | {s for g in groups for s in g["stems"]}
    dsp = {s: disp[s].most_common(1)[0][0] for s in need if s in disp}
    data = {"eps": eps, "idx": idx, "dl": dl, "rel": rel, "groups": groups, "disp": dsp}
    out = (HTML.replace("__DATA__", json.dumps(data).replace("</", "<\\/"))
               .replace("__SUF__", json.dumps(SUF)).replace("__STOP__", json.dumps(sorted(STOP)))
               .replace("__NAME__", NAME))
    open("index.html", "w", encoding="utf-8").write(out)
    print(f"index.html written: {len(eps)} episodes, {len(idx)} stems, {len(rel)} stems with related terms.")

def related(word):
    eps = json.load(open("episodes.json", encoding="utf-8"))
    idx, dl, rel, disp = analyze(eps)
    s = stem(word.lower())
    print(f"stem: {s} | in {len(idx.get(s, []))} episodes")
    for t, c in rel.get(s, []):
        print(f"  corpus-related: {disp[t].most_common(1)[0][0]} ({c})")
    for g in groups_prepared():
        if s in g["stems"]:
            print("  curated group:", [disp[x].most_common(1)[0][0] if x in disp else x for x in g["stems"]], g["phrases"])

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "build": build()
    elif cmd == "site": site()
    elif cmd == "related": related(sys.argv[2])
