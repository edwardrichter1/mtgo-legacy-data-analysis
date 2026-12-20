r"""Build a self-contained HTML dashboard from classified matches.
Usage:
  python3 -I build.py <classified.json> --appfiles <AppFiles folder> [--carddb <CardDataSource folder>]
      [--since YYYY-MM-DD] [--until YYYY-MM-DD] [--format legacy|premodern|...] [--deck NAME --combine] [--events events.json]
      [--title TEXT] [--out dashboard.html] [--fragment]

The dashboard is made of panels: every panels/p*.py file is loaded in name order. Each panel
defines TITLE and build(ctx) -> list of blocks. To add an analysis, drop in a new panel file;
nothing else needs changing. A panel that raises an error shows the error instead of breaking
the dashboard.
--fragment writes the page without doctype/html/head/body wrappers, for hosts that add
their own (such as a claude.ai artifact).

Blocks:
  {'type': 'kpis', 'items': [{'label', 'value', 'sub'}]}
  {'type': 'bar', 'labels': [...], 'series': [{'name', 'values', 'color'}],
   'horizontal': bool, 'stacked': bool, 'title', 'x_label' / 'y_label', 'max'}
  {'type': 'line', 'labels': [...], 'series': [...], 'title', 'y_label', 'max'}
  {'type': 'table', 'columns': [...], 'rows': [[...]], 'title'}
  {'type': 'filter_bar', 'title', 'filter_label', 'groups': [...], 'buckets': [...],
   'rows': [[group, bucket_index, 1 for a win / 0 for a loss], ...], 'y_label'}
     -> a dropdown (All + groups) over a win % bar chart by bucket, recomputed in the page
  {'type': 'note', 'text': '...'}

ctx: matches (each with games, arch, confidence, deck), db (card database or None),
decks, fmt, since, until, events ([{name, start, end}] in the PC's local time, optional)."""
import sys, os, json, glob, importlib.util, html, datetime, traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, os.path.join(HERE, 'panels'))
import analyze

def load_panels():
    out = []
    for f in sorted(glob.glob(os.path.join(HERE, 'panels', 'p*.py'))):
        spec = importlib.util.spec_from_file_location(os.path.basename(f)[:-3], f)
        mod = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(mod); out.append((getattr(mod, 'TITLE', os.path.basename(f)), mod.build))
        except Exception:
            err = traceback.format_exc(limit=2)
            out.append((os.path.basename(f), lambda ctx, err=err: [{'type': 'error', 'text': err}]))
    return out

def main():
    argv = sys.argv[1:]
    a = lambda k, d=None: argv[argv.index(k)+1] if k in argv else d
    ctx = analyze.prepare(argv)
    ctx['events'] = json.load(open(a('--events'))) if a('--events') else []
    sections = []
    for title, fn in load_panels():
        try: blocks = fn(ctx)
        except Exception: blocks = [{'type': 'error', 'text': traceback.format_exc(limit=3)}]
        if blocks: sections.append({'title': title, 'blocks': blocks})  # a panel returning [] is skipped
    span = ' to '.join(x for x in [ctx['since'], ctx['until'] if ctx['until'] != '9999' else ''] if x) or 'all matches'
    meta = {'title': a('--title', 'MTGO ' + ctx['fmt'].capitalize() + ' dashboard'), 'span': span, 'built': datetime.datetime.now().strftime('%Y-%m-%d %H:%M'),
            'decks': sorted({m['deck']['name'] for m in ctx['matches']})}
    page = TEMPLATE.replace('__TITLE__', html.escape(meta['title'])).replace('__DATA__', json.dumps({'meta': meta, 'sections': sections}).replace('</', '<\\/'))
    if '--fragment' in argv:
        for t in ('<!doctype html>\n', '<html lang="en">', '<head>', '</head>', '<body>', '</body>', '</html>', '<meta charset="utf-8">',
                  '<meta name="viewport" content="width=device-width, initial-scale=1">'):
            page = page.replace(t, '')
        page = page.replace('</title>', '</title>\n<meta name="claude:search" content="A dashboard of Magic Online results built from game logs: match and game records, matchups by opponent archetype, game 1 vs sideboarded games, mulligans, play and draw, and sideboard cards. Charts and sortable tables, like a sports stats page.">', 1)
    out = a('--out', 'dashboard.html'); open(out, 'w', encoding='utf-8').write(page)
    print(f"{len(ctx['matches'])} matches, {len(sections)} panels -> {out}")

TEMPLATE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
:root{color-scheme:light;--bg:#fafaf9;--card:#fff;--ink:#1a1a1a;--ink2:#666;--muted:#878787;--line:#e7e7e7;--axis:#c2c2c2;--soft:#f1f1ef}
@media (prefers-color-scheme: dark){:root:not([data-theme=light]){color-scheme:dark;--bg:#141414;--card:#1e1e1e;--ink:#efefef;--ink2:#9c9c9c;--muted:#878787;--line:#303030;--axis:#474747;--soft:#262626}}
:root[data-theme=dark]{color-scheme:dark;--bg:#141414;--card:#1e1e1e;--ink:#efefef;--ink2:#9c9c9c;--muted:#878787;--line:#303030;--axis:#474747;--soft:#262626}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:1080px;margin:0 auto;padding-block:28px 64px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}*{min-width:0}
header h1{font-size:24px;font-weight:600;margin:0}header p{color:var(--ink2);margin:4px 0 0;font-size:13px}
nav{display:flex;flex-wrap:wrap;gap:6px;margin:18px 0 8px}nav a{font-size:13px;color:var(--ink2);text-decoration:none;padding:4px 10px;border:1px solid var(--line);border-radius:999px}nav a:hover{color:var(--ink)}
section{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:20px;margin-top:18px}
section h2{font-size:17px;font-weight:600;margin:0 0 14px}h3{font-size:14px;font-weight:600;margin:18px 0 8px;color:var(--ink2)}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;margin-bottom:6px}
.kpi{background:var(--soft);border-radius:10px;padding:14px}.kpi .l{font-size:12px;color:var(--ink2)}.kpi .v{font-size:26px;font-weight:600;font-variant-numeric:tabular-nums}.kpi .s{font-size:12px;color:var(--muted)}
.legend{display:flex;gap:14px;font-size:12px;color:var(--ink2);margin:6px 0}.legend i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px;vertical-align:-1px}
.chart{position:relative;width:100%}.note{font-size:12px;color:var(--muted);margin:8px 0 0}
.tw{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:13px}th,td{text-align:left;padding:7px 10px;border-bottom:1px solid var(--line);white-space:nowrap}th{color:var(--ink2);font-weight:500;cursor:pointer;user-select:none}td{font-variant-numeric:tabular-nums}
pre.err{background:#fcebeb;color:#791f1f;padding:10px;border-radius:8px;font-size:12px;white-space:pre-wrap}
</style></head><body><main>
<header><h1 id="t"></h1><p id="m"></p></header><nav id="nav"></nav><div id="root"></div></main>
<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.js"></script>
<script>
const D=__DATA__;
const css=k=>getComputedStyle(document.documentElement).getPropertyValue(k).trim();
const el=(t,c,txt)=>{const e=document.createElement(t);if(c)e.className=c;if(txt!=null)e.textContent=txt;return e};
document.getElementById('t').textContent=D.meta.title;
document.getElementById('m').textContent=`${D.meta.span} · ${D.meta.decks.join(', ')} · built ${D.meta.built}`;
const root=document.getElementById('root'),nav=document.getElementById('nav');let n=0;
function chart(b,box){
  const horiz=!!b.horizontal,h=horiz?Math.max(160,b.labels.length*(b.series.length>1&&!b.stacked?34:28)+60):280;
  const wrap=el('div','chart');wrap.style.height=h+'px';const cv=el('canvas');wrap.appendChild(cv);
  cv.setAttribute('role','img');cv.setAttribute('aria-label',(b.title||'Chart')+': '+b.labels.map((l,i)=>l+' '+b.series.map(s=>s.name+' '+(s.values[i]??'n/a')).join(', ')).join('; '));
  if(b.series.length>1){const lg=el('div','legend');b.series.forEach(s=>{const sp=el('span');const i=el('i');i.style.background=s.color;sp.appendChild(i);sp.append(s.name);lg.appendChild(sp)});box.appendChild(lg)}
  box.appendChild(wrap);
  const grid=css('--line'),ink2=css('--ink2'),ink=css('--ink'),card=css('--card');
  const val={stacked:!!b.stacked,max:b.max,beginAtZero:true,ticks:{color:ink2,precision:0},grid:{color:grid},border:{color:css('--axis')},title:{display:!!(b.x_label||b.y_label),text:horiz?b.x_label:b.y_label,color:ink2}};
  const cat={stacked:!!b.stacked,ticks:{color:ink,autoSkip:false,font:{size:12}},grid:{display:false},border:{display:false}};
  return new Chart(cv,{type:b.type==='line'?'line':'bar',data:{labels:b.labels,datasets:b.series.map(s=>({label:s.name,data:s.values,backgroundColor:s.color,borderColor:b.type==='line'?s.color:card,borderWidth:b.type==='line'?2:1,borderRadius:4,maxBarThickness:22,tension:.25}))},
    options:{animation:false,indexAxis:horiz?'y':'x',responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false}},scales:horiz?{x:val,y:cat}:{x:cat,y:val}}});
}
function filterBar(b,box,id){
  const row=el('div');row.style.cssText='display:flex;gap:10px;align-items:center;margin:4px 0 8px;font-size:13px;color:var(--ink2)';
  const lab=el('label',null,b.filter_label||'Filter');lab.htmlFor=id;const sel=el('select');sel.id=id;
  sel.style.cssText='font:inherit;padding:6px 10px;border-radius:8px;border:1px solid var(--line);background:var(--card);color:var(--ink);min-height:36px';
  ['All'].concat(b.groups).forEach(g=>{const o=el('option',null,g);o.value=g;sel.appendChild(o)});
  const sum=el('span');row.appendChild(lab);row.appendChild(sel);row.appendChild(sum);box.appendChild(row);
  const calc=g=>{const w=b.buckets.map(()=>0),n=b.buckets.map(()=>0);b.rows.forEach(r=>{if(g==='All'||r[0]===g){n[r[1]]++;w[r[1]]+=r[2]}});return{w,n}};
  const spec=g=>{const {w,n}=calc(g);return{labels:b.buckets.map((x,i)=>x+'  '+w[i]+'-'+(n[i]-w[i])),values:n.map((k,i)=>k?Math.round(100*w[i]/k):null),games:n.reduce((a,c)=>a+c,0),wins:w.reduce((a,c)=>a+c,0)}};
  let s0=spec('All');
  const ch=chart({type:'bar',labels:s0.labels,series:[{name:'Win %',values:s0.values,color:'#257de0'}],y_label:b.y_label,max:100,title:b.title},box);
  const upd=()=>{const s1=spec(sel.value);ch.data.labels=s1.labels;ch.data.datasets[0].data=s1.values;ch.update();
    sum.textContent=s1.games+' games, '+s1.wins+'-'+(s1.games-s1.wins);ch.canvas.setAttribute('aria-label',(b.title||'Chart')+', '+sel.value+': '+s1.labels.map((l,i)=>l+' '+(s1.values[i]??'n/a')+'%').join('; '))};
  sel.onchange=upd;upd();
}
function table(b,box){
  const tw=el('div','tw'),t=el('table'),th=el('thead'),tr=el('tr'),tb=el('tbody');
  let rows=b.rows.slice(),dir={};
  const draw=()=>{tb.innerHTML='';rows.forEach(r=>{const x=el('tr');r.forEach(c=>x.appendChild(el('td',null,c)));tb.appendChild(x)})};
  b.columns.forEach((c,i)=>{const h=el('th',null,c);h.onclick=()=>{dir[i]=-(dir[i]||-1);const num=v=>typeof v==='number'?v:parseFloat(v);rows.sort((a,z)=>{const p=num(a[i]),q=num(z[i]);return(isNaN(p)||isNaN(q)?String(a[i]).localeCompare(String(z[i])):p-q)*dir[i]});draw()};tr.appendChild(h)});
  th.appendChild(tr);t.appendChild(th);t.appendChild(tb);tw.appendChild(t);box.appendChild(tw);draw();
}
D.sections.forEach(s=>{
  const sec=el('section');sec.id='s'+(n++);sec.appendChild(el('h2',null,s.title));
  const a=el('a',null,s.title);a.href='#'+sec.id;nav.appendChild(a);
  s.blocks.forEach(b=>{
    if(b.title&&b.type!=='kpis')sec.appendChild(el('h3',null,b.title));
    if(b.type==='kpis'){const g=el('div','kpis');b.items.forEach(k=>{const c=el('div','kpi');c.appendChild(el('div','l',k.label));c.appendChild(el('div','v',k.value));if(k.sub)c.appendChild(el('div','s',k.sub));g.appendChild(c)});sec.appendChild(g)}
    else if(b.type==='bar'||b.type==='line')chart(b,sec);
    else if(b.type==='table')table(b,sec);
    else if(b.type==='filter_bar')filterBar(b,sec,'f'+n+'_'+Math.random().toString(36).slice(2,7));
    else if(b.type==='note')sec.appendChild(el('p','note',b.text));
    else if(b.type==='error')sec.appendChild(el('pre','err',b.text));
  });
  root.appendChild(sec);
});
</script></body></html>"""

if __name__ == '__main__':
    main()
