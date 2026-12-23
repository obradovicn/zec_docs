"use strict";
/* ---------------- syntax highlighting & snippets ---------------- */
<<<<<<< Updated upstream
const KW=new Set("alignas alignof auto bool break case char class const constexpr continue default delete do else enum explicit false for friend if inline namespace new noexcept nullptr operator override private protected public return sizeof static static_assert static_cast reinterpret_cast const_cast struct switch template this true typename using virtual void volatile while final package topic sequence string".split(" "));
const TY=new Set("std uint8_t uint16_t uint32_t uint64_t int64_t size_t int unsigned long float double Mask Desc UsedElem Taken Returned Sample Loan Layout Publisher Subscriber Traits Channel PublisherBlock Pool SubscriberBlock Mailbox Tag Header Offer Wiring Options ProofOfDeath LocalDomain TopicServer TopicClient Arena SampleView Seq Str Span TypedPublisher TypedSubscriber Snapshot Delivery Integrity OnMisuse Misuse SubscriberState Refusal Handshake PublishResult PublishStatus ChannelStats atomic optional array Fd Mapping TxRing RxRing u8 u16 u32 u64 i8 i16 i32 i64 f32 f64".split(" "));
=======
const KW=new Set("alignas alignof auto bool break case char class const constexpr continue default delete do else enum explicit false for friend if inline namespace new noexcept nullptr operator override private protected public return sizeof static static_assert static_cast reinterpret_cast const_cast struct switch template this true typename using virtual void volatile while final".split(" "));
const TY=new Set("std uint8_t uint16_t uint32_t uint64_t int64_t size_t int unsigned long float double Mask Desc UsedElem Taken Returned Sample Loan Layout Publisher Subscriber Traits Slot PublisherBlock Pool SubscriberBlock Mailbox Tag Header Offer Wiring Options ProofOfDeath LocalDomain TopicServer TopicClient Writer Reader Setup Channel View Span List Region Verdict Take SlotByUid Rejected CopyInfo Delivery Integrity OnMisuse Misuse SubscriberState Refusal Handshake PublishResult PublishStatus SlotStats atomic optional array Fd Mapping TxRing RxRing u8 u16 u32 u64 i8 i16 i32 i64 f32 f64".split(" "));
>>>>>>> Stashed changes
const esc=s=>String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
function hlLine(line){
  const re=/(\/\/[^\n]*)|("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])')|(\b0x[0-9A-Fa-f']+(?:ull|u)?\b|\b\d[\w']*\b)|(#\s*\w+)|([A-Za-z_]\w*)|([\s\S])/g;
  let out="",m;
  while((m=re.exec(line))){
    if(m[1])out+=`<span class="t-c">${esc(m[1])}</span>`;
    else if(m[2])out+=`<span class="t-s">${esc(m[2])}</span>`;
    else if(m[3])out+=`<span class="t-n">${esc(m[3])}</span>`;
    else if(m[4])out+=`<span class="t-p">${esc(m[4])}</span>`;
    else if(m[5])out+=KW.has(m[5])?`<span class="t-k">${m[5]}</span>`:TY.has(m[5])?`<span class="t-t">${m[5]}</span>`:m[5];
    else out+=esc(m[6]);
  }
  return out;
}
function dedent(t){
  const lines=t.replace(/^\n+|\s+$/g,"").split("\n");
  const ind=Math.min(...lines.filter(l=>l.trim()).map(l=>l.match(/^ */)[0].length));
  return lines.map(l=>l.slice(ind));
}
function codeHTML(id){
  const el=document.getElementById(id);
  if(!el)return `<div class="code"><div class="code-h">missing snippet ${esc(id)}</div></div>`;
  const hl=el.dataset.hl?new RegExp(el.dataset.hl):null;
  const body=dedent(el.textContent).map(l=>`<span class="ln${hl&&hl.test(l)?" hl":""}">${hlLine(l)||" "}</span>`).join("");
  const src=el.dataset.src||"",href=el.dataset.href;
  const where=href?`<a href="${href}">${esc(src)}</a>`:esc(src);
  return `<div class="code"><div class="code-h">${esc(el.dataset.title||id)}<span>${where}</span></div><pre><code>${body}</code></pre></div>`;
}
function fillSnippets(root){
  (root||document).querySelectorAll("div.snip[data-ref]").forEach(d=>{d.innerHTML=d.dataset.ref.split(/\s+/).map(codeHTML).join("");});
}

/* ---------------- interference hazards: link to the hazard table ---------------- */
const SEV={"ZC-01":"Critical","ZC-02":"High","ZC-03":"Critical","ZC-04":"Critical","ZC-05":"High","ZC-06":"High","ZC-07":"High",
  "ZC-08":"Medium","ZC-09":"Medium","ZC-10":"Medium","ZC-11":"Low","ZC-12":"Low","ZC-13":"Medium","ZC-14":"High","ZC-15":"Medium","ZC-16":"Low"};
function openFinding(id){
  const r=document.getElementById("ffi-"+id);if(!r)return;
  r.scrollIntoView({behavior:"smooth",block:"center"});
  r.classList.remove("flash");void r.offsetWidth;r.classList.add("flash");
}
function issuePills(list){
  return (list||[]).map(i=>`<a href="#ffi-${i}" onclick="openFinding('${i}');return false" class="sev ${SEV[i]||"Low"}" style="margin-right:4px">${i}</a>`).join("");
}

/* ---------------- block diagrams ---------------- */
const KIND={
  pub:["#e3eefc","#1c69d4","publisher (owns the topic)"],
  sub:["#fff1e0","#ef6c00","subscriber (untrusted)"],
  bad:["#ffebee","#b00020","faulty subscriber"],
  pobj:["#e8eaf6","#3949ab","written by the publisher only"],
  sobj:["#fff8e1","#b28704","written by one subscriber only"],
  mbox:["#e0f4f5","#00838f","one word, publisher and one subscriber"],
  priv:["#eceff1","#455a64","private memory"],
  rdv:["#e7f4e8","#2e7d32","rendezvous / kernel"],
  data:["#f3e5f5","#8e24aa","sample bytes"],
  tool:["#efebe9","#6d4c41","tooling / generated"]};
const ACOL={norm:"#4a5468",ro:"#1c69d4",rw:"#2e7d32",bad:"#b00020",ctl:"#8e24aa"};
const SVGNS="http://www.w3.org/2000/svg";
function el(tag,attrs,parent){const e=document.createElementNS(SVGNS,tag);for(const k in attrs)e.setAttribute(k,attrs[k]);if(parent)parent.appendChild(e);return e;}
function textLines(g,x,y,lines,size,weight,fill,anchor){
  const t=el("text",{x,y,"font-size":size,"font-weight":weight,fill,"text-anchor":anchor||"middle"},g);
  lines.forEach((l,i)=>{const s=el("tspan",{x,dy:i?size*1.2:0},t);s.textContent=l;});return t;}
function clipRect(b,px,py){
  const cx=b.x+b.w/2,cy=b.y+b.h/2,dx=px-cx,dy=py-cy;
  if(!dx&&!dy)return[cx,cy];
  const t=Math.min(dx?(b.w/2+4)/Math.abs(dx):1e9,dy?(b.h/2+4)/Math.abs(dy):1e9);
  return[cx+dx*t,cy+dy*t];
}
function legend(host,kinds){
  host.innerHTML=kinds.map(k=>`<span><i style="background:${KIND[k][0]};border-color:${KIND[k][1]}"></i>${KIND[k][2]}</span>`).join("")+
    `<span><i style="background:${ACOL.rw}"></i>writes</span><span><i style="background:${ACOL.ro}"></i>reads (read-only mapping)</span><span><i style="background:${ACOL.bad}"></i>refused / cut off</span><span><i style="background:${ACOL.ctl}"></i>control (socket, fd, pidfd)</span>`;
}
// The nav wraps on narrow screens; sticky offsets and scroll targets follow its height (--navh).
(()=>{const nav=document.querySelector("nav");if(!nav)return;
  const set=()=>document.documentElement.style.setProperty("--navh",nav.offsetHeight+"px");
  set();if(window.ResizeObserver)new ResizeObserver(set).observe(nav);else addEventListener("resize",set);})();
function legendItems(host,items){
  host.innerHTML=items.map(([c,t])=>`<span><i style="background:${c}"></i>${t}</span>`).join("");
}
function renderDiagram(host,model){
  host.innerHTML="";
  const canvas=document.createElement("div");canvas.className="canvas";
  const panel=document.createElement("div");panel.className="panel";
  const code=document.createElement("div");code.className="dcode";
  // Diagram and panel get a grid of their own: the sticky panel stops where the
  // diagram ends and never covers the full-width code below it.
  const row=document.createElement("div");row.className="dtop";
  row.append(canvas,panel);host.append(row,code);
  const VW=model.w||1060;const svg=el("svg",{viewBox:`0 0 ${VW} ${model.h}`},canvas);
  const defs=el("defs",{},svg);
  for(const k in ACOL){const m=el("marker",{id:`ah-${model.id}-${k}`,viewBox:"0 0 10 10",refX:9,refY:5,markerWidth:7,markerHeight:7,orient:"auto-start-reverse"},defs);
    el("path",{d:"M0,0 L10,5 L0,10 z",fill:ACOL[k]},m);}
  const B={};model.blocks.forEach(b=>{b.w=b.w||150;b.h=b.h||60;B[b.id]=b;});
  (model.frames||[]).forEach(f=>{el("rect",{x:f.x,y:f.y,width:f.w,height:f.h,rx:12,fill:f.fill||"none",stroke:f.color||"#7b8794","stroke-dasharray":"6 4","stroke-width":1.4},svg);
    const t=el("text",{x:f.x+10,y:f.y+16,"font-size":11.5,fill:f.color||"#5d6678","font-weight":700},svg);t.textContent=f.label;});
  const sel={cur:null};
  const arrowNodes=[];
  // The panel explains the selection; its code opens below the diagram, at full width.
  const select=(node,html,ids,title)=>{svg.querySelectorAll(".sel").forEach(x=>x.classList.remove("sel"));sel.cur=node;if(node)node.classList.add("sel");
    const n=(ids||[]).length;
    panel.innerHTML=html+(n?`<p class="tocode"><a href="#">&darr; ${n} code snippet${n>1?"s":""} below the diagram</a></p>`:"");panel.scrollTop=0;
    code.innerHTML=n?`<div class="dcode-h"><span>Code: <b>${esc(title)}</b></span><a href="#">&uarr; back to the diagram</a></div>`+ids.map(codeHTML).join(""):"";
    code.classList.toggle("on",n>0);
    const down=panel.querySelector(".tocode a");if(down)down.onclick=e=>{e.preventDefault();code.scrollIntoView({behavior:"smooth",block:"start"});};
    const up=code.querySelector(".dcode-h a");if(up)up.onclick=e=>{e.preventDefault();host.scrollIntoView({behavior:"smooth",block:"start"});};
    panel.querySelectorAll("li[data-a]").forEach(li=>li.onclick=()=>arrowNodes[+li.dataset.a].dispatchEvent(new Event("click")));};
  const agroup=el("g",{},svg);const blayer=el("g",{},svg);const llayer=el("g",{},svg);
  model.arrows.forEach((a)=>{
    const f=B[a.from],t=B[a.to];const kind=a.kind||"norm";
    const fc=[f.x+f.w/2+(a.fdx||0),f.y+f.h/2+(a.fdy||0)],tc=[t.x+t.w/2+(a.tdx||0),t.y+t.h/2+(a.tdy||0)];
    const mx=(fc[0]+tc[0])/2,my=(fc[1]+tc[1])/2,dx=tc[0]-fc[0],dy=tc[1]-fc[1],len=Math.hypot(dx,dy)||1;
    const bend=a.bend||0;const cxp=mx-dy/len*bend,cyp=my+dx/len*bend;
    const p0=clipRect({x:f.x+(a.fdx||0),y:f.y+(a.fdy||0),w:f.w,h:f.h},cxp,cyp),p2=clipRect({x:t.x+(a.tdx||0),y:t.y+(a.tdy||0),w:t.w,h:t.h},cxp,cyp);
    const d=`M${p0[0]},${p0[1]} Q${cxp},${cyp} ${p2[0]},${p2[1]}`;
    const g=el("g",{class:"arr"},agroup);
    el("path",{d,class:"hit"},g);
    el("path",{d,class:"line",fill:"none",stroke:ACOL[kind],"stroke-width":kind==="bad"?2.4:1.8,"stroke-dasharray":(kind==="ro"||a.dashed)?"6 4":"0","marker-end":`url(#ah-${model.id}-${kind})`,"marker-start":a.both?`url(#ah-${model.id}-${kind})`:""},g);
    const tt=a.lt===undefined?.5:a.lt,u=1-tt;const lx=u*u*p0[0]+2*u*tt*cxp+tt*tt*p2[0]+(a.ldx||0),ly=u*u*p0[1]+2*u*tt*cyp+tt*tt*p2[1]+(a.ldy||0);const lg=el("g",{class:"arr"},llayer);
    let tx=lx+11,anc="start",ty=ly+4;
    if(a.step!==undefined){el("circle",{cx:lx,cy:ly,r:9,fill:ACOL[kind],stroke:"#fff","stroke-width":1.5},lg);
      const st=el("text",{x:lx,y:ly+3.5,"font-size":10,"font-weight":700,fill:"#fff","text-anchor":"middle"},lg);st.textContent=a.step;}
    else tx=lx+3;
    const la=a.la||model.la;
    if(la==="left"){tx=lx-(a.step!==undefined?11:3);anc="end";}
    if(la==="mid"){tx=lx;anc="middle";ty=ly-7;}
    if(a.label){const lt=el("text",{x:tx,y:ty,"text-anchor":anc,"font-size":12,fill:ACOL[kind]==="#4a5468"?"#222":ACOL[kind],"paint-order":"stroke",stroke:"#fff","stroke-width":4,"stroke-linejoin":"round"},lg);lt.textContent=a.label;}
    const html=`<h4>${a.step!==undefined?`Step ${a.step}: `:""}${esc(a.label||"")}</h4><div><span class="tag">${esc(f.label.replace(/\n/g," "))} → ${esc(t.label.replace(/\n/g," "))}</span>${kind==="bad"?' <span class="tag no">refused</span>':kind==="ro"?' <span class="tag prop">read-only</span>':kind==="rw"?' <span class="tag ok">writes</span>':""}</div>`+
      `<p>${a.html||""}</p>${a.issues?`<p><b>Hazards handled here:</b> ${issuePills(a.issues)}</p>`:""}`;
    const pick=()=>{select(g,html,a.code,(a.step!==undefined?`Step ${a.step}: `:"")+(a.label||""));lg.classList.add("sel");};g.addEventListener("click",pick);lg.addEventListener("click",()=>g.dispatchEvent(new Event("click")));arrowNodes.push(g);
  });
  model.blocks.forEach(b=>{
    const [fill,stroke,kname]=KIND[b.kind];
    const g=el("g",{class:"blk"},blayer);
    el("rect",{x:b.x,y:b.y,width:b.w,height:b.h,rx:9,fill,stroke,class:"body","stroke-dasharray":b.dashed?"5 3":"0"},g);
    const ll=b.label.split("\n"),sl=(b.sub||"").split("\n").filter(Boolean);
    const total=ll.length*16.5+sl.length*13.8;let y0=b.y+b.h/2-total/2+13;
    textLines(g,b.x+b.w/2,y0,ll,14,700,"#1d2330");
    if(sl.length)textLines(g,b.x+b.w/2,y0+ll.length*16.5+1,sl,11.5,400,"#4c566a");
    let bx=b.x+b.w;
    (b.issues||[]).slice().reverse().forEach(id=>{
      const w=40;bx-=w+3;const bg=el("g",{class:"badge"},llayer);
      el("rect",{x:bx,y:b.y-9,width:w,height:16,rx:8,fill:"#2e7d32"},bg);
      const t=el("text",{x:bx+w/2,y:b.y+3,"font-size":9.5,"font-weight":700,fill:"#fff","text-anchor":"middle"},bg);t.textContent=id;
      bg.addEventListener("click",e=>{e.stopPropagation();openFinding(id);});
    });
    const html=`<h4>${esc(b.label.replace(/\n/g," "))}</h4><div><span class="tag" style="border-color:${stroke};color:${stroke}">${kname}</span></div><p>${b.html||""}</p>`+
      `${b.issues&&b.issues.length?`<p><b>Hazards handled here:</b> ${issuePills(b.issues)}</p>`:""}`;
    g.addEventListener("click",()=>select(g,html,b.code,b.label.replace(/\n/g," ")));
  });
  const steps=model.arrows.map((a,i)=>[a,i]).filter(([a])=>a.step!==undefined).sort((x,y)=>String(x[0].step).localeCompare(String(y[0].step),undefined,{numeric:true}));
  const home=`<h4>${esc(model.title)}</h4><p>${model.intro}</p><p class="hint">Click a block, an arrow${steps.length?", or a step below":""}.</p>`+
    (steps.length?`<ol class="steps">${steps.map(([a,i])=>`<li data-a="${i}"><span class="sev" style="background:${ACOL[a.kind||"norm"]}">${a.step}</span> ${esc(a.label)}</li>`).join("")}</ol>`:"")+
    (model.issues?`<p><b>Hazards handled here:</b> ${issuePills(model.issues)}</p>`:"");
  select(null,home,model.code,model.title);
  svg.addEventListener("click",e=>{if(e.target===svg)select(null,home,model.code,model.title);});
}

/* ---------------- sequence diagrams ---------------- */
function renderSeq(host,m){
  host.innerHTML="";
  const W=1000,top=52,step=m.step||40,H=top+m.msgs.length*step+24;const n=m.lanes.length;
  const X=i=>100+i*(W-200)/(n-1);
  const svg=el("svg",{viewBox:`0 0 ${W} ${H}`});host.appendChild(svg);
  const note=document.createElement("div");note.className="seqnote";host.appendChild(note);
  const intro=`<b>${esc(m.title)}</b> — ${m.intro||""} <i class="mute">Click a message.</i>`;note.innerHTML=intro;
  const defs=el("defs",{},svg);
  Object.keys(ACOL).forEach(k=>{const mk=el("marker",{id:`sq-${m.id}-${k}`,viewBox:"0 0 10 10",refX:9,refY:5,markerWidth:7,markerHeight:7,orient:"auto"},defs);el("path",{d:"M0,0 L10,5 L0,10 z",fill:ACOL[k]},mk);});
  m.lanes.forEach((l,i)=>{el("line",{x1:X(i),y1:top-8,x2:X(i),y2:H-8,stroke:"#c5cbd6","stroke-dasharray":"4 4"},svg);
    const [fill,stroke]=KIND[l.kind];el("rect",{x:X(i)-88,y:6,width:176,height:32,rx:7,fill,stroke},svg);
    const t=el("text",{x:X(i),y:26,"font-size":12,"font-weight":700,"text-anchor":"middle"},svg);t.textContent=l.name;});
  let cur=null;
  m.msgs.forEach((g0,k)=>{
    const y=top+18+k*step,kind=g0.kind||"norm",g=el("g",{class:"msg"},svg);
    const a=X(g0.from),b=X(g0.to);
    const col=ACOL[kind]==="#4a5468"?"#222":ACOL[kind];
    if(g0.from===g0.to){el("path",{d:`M${a},${y-6} h38 v14 h-36`,fill:"none",stroke:ACOL[kind],"stroke-width":2,"marker-end":`url(#sq-${m.id}-${kind})`},g);
      el("rect",{x:a,y:y-14,width:420,height:24,fill:"transparent"},g);
      const t=el("text",{x:a+46,y:y+5,"font-size":11.5,fill:col,"paint-order":"stroke",stroke:"#fff","stroke-width":4},g);t.textContent=`${k+1}. ${g0.label}`;}
    else{el("line",{x1:a,y1:y,x2:b,y2:y,stroke:ACOL[kind],"stroke-width":kind==="bad"?2.6:1.8,"stroke-dasharray":kind==="ro"?"6 4":"0","marker-end":`url(#sq-${m.id}-${kind})`},g);
      el("rect",{x:Math.min(a,b),y:y-16,width:Math.abs(b-a),height:22,fill:"transparent"},g);
      const t=el("text",{x:(a+b)/2,y:y-7,"font-size":11.5,"text-anchor":"middle",fill:col,"paint-order":"stroke",stroke:"#fff","stroke-width":4},g);t.textContent=`${k+1}. ${g0.label}`;}
    g.addEventListener("click",()=>{if(cur)cur.classList.remove("sel");cur=g;g.classList.add("sel");
      note.innerHTML=`<b>${k+1}. ${esc(g0.label)}</b> — ${g0.note}${g0.issues?` <span>${issuePills(g0.issues)}</span>`:""}${(g0.code||[]).map(codeHTML).join("")}`;});
  });
}

/* ---------------- tabs ---------------- */
function buildTabs(tabsHost,panesHost,items,render){
  items.forEach((it,i)=>{
    const b=document.createElement("button");b.textContent=it.tab;tabsHost.appendChild(b);
    const pane=document.createElement("div");pane.className="tabpane";panesHost.appendChild(pane);
    pane.innerHTML=(it.lead?`<div class="card info">${it.lead}</div>`:"")+`<div class="seq"></div>`+(it.after?`<div>${it.after}</div>`:"");
    let done=false;
    b.onclick=()=>{tabsHost.querySelectorAll("button").forEach(x=>x.classList.toggle("on",x===b));
      panesHost.querySelectorAll(".tabpane").forEach(x=>x.classList.toggle("on",x===pane));
      if(!done){render(pane.querySelector(".seq"),it);fillSnippets(pane);done=true;}};
    if(i===0)b.onclick();
  });
}

/* ---------------- timeline: what a slow subscriber gets ---------------- */
function renderTimeline(host){
  const W=1000,H=250,n=24,x0=120,dx=(W-x0-30)/n,work=4.3;
  const svg=el("svg",{viewBox:`0 0 ${W} ${H}`},host);
  const row=(y,label)=>{const t=el("text",{x:10,y:y+4,"font-size":12,"font-weight":700,fill:"#1d2330"},svg);t.textContent=label;};
  row(40,"publisher");row(120,"queue, grant 2");row(205,"latest");
  for(let i=0;i<n;i++){const x=x0+i*dx;el("circle",{cx:x,cy:40,r:9,fill:"#1c69d4"},svg);
    const t=el("text",{x,y:44,"font-size":9.5,"font-weight":700,fill:"#fff","text-anchor":"middle"},svg);t.textContent=i+1;}
  const draw=(y,taken,color)=>{taken.forEach(([at,s])=>{const x=x0+at*dx;
      el("rect",{x,y:y-14,width:work*dx-6,height:28,rx:6,fill:color,opacity:.18,stroke:color},svg);
      const age=at-(s-1);const t=el("text",{x:x+8,y:y+4,"font-size":11.5,fill:"#1d2330"},svg);t.textContent=`#${s}: ${age.toFixed(1)} periods old`;
      el("line",{x1:x0+(s-1)*dx,y1:52,x2:x,y2:y-14,stroke:color,"stroke-width":1,"stroke-dasharray":"3 3",opacity:.7},svg);});};
  // Sample k is published at time k-1. Queue, grant 2: while the subscriber works
  // on one sample, the first one published after it started is posted and the
  // rest are dropped, so it always works one work period behind. Latest: at
  // every take the newest sample is waiting.
  const q=[],l=[];
  for(let t=0.3,s=1;t<=n-work;){q.push([t,s]);s=Math.floor(t)+2;t+=work;}
  for(let t=0.3;t<=n-work;t+=work)l.push([t,Math.floor(t)+1]);
  draw(120,q,"#e65100");
  draw(205,l,"#2e7d32");
}
