// Motor 2D "peluche" de FRESCO: todo dibujado por código
const W=1080,H=1920,TAU=Math.PI*2;
const cl=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)), lp=(a,b,k)=>a+(b-a)*k;
const sm=(t,a,b)=>{const k=cl((t-a)/(b-a));return k*k*(3-2*k)};
const back=(t,a,b)=>{const k=cl((t-a)/(b-a))-1;return 1+2.7*k*k*k+1.7*k*k};
const bounce=k=>{k=cl(k);const n=7.5625,d=2.75;if(k<1/d)return n*k*k;if(k<2/d)return n*(k-=1.5/d)*k+.75;if(k<2.5/d)return n*(k-=2.25/d)*k+.9375;return n*(k-=2.625/d)*k+.984375};
function rng(s){return()=>{s|=0;s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
const mk=(w,h)=>{const c=document.createElement('canvas');c.width=w;c.height=h;return c};
const rgb=(a,al=1)=>`rgba(${a[0]|0},${a[1]|0},${a[2]|0},${al})`;
const mix=(a,b,k)=>[lp(a[0],b[0],k),lp(a[1],b[1],k),lp(a[2],b[2],k)];
const hx=h=>[parseInt(h.slice(1,3),16),parseInt(h.slice(3,5),16),parseInt(h.slice(5,7),16)];
const P3=(a,b,c)=>[hx(a),hx(b),hx(c)];
const PAL={cold:[P3('#8A5426','#D4964F','#F7CF8F'),P3('#C9A98A','#F6E6CF','#FFFDF6'),P3('#54301A','#8A5529','#B87B41')],
 hot:[P3('#A81F08','#EC4A17','#FF9440'),P3('#D65A1E','#FF9C55','#FFD09A'),P3('#7A1206','#B92A0C','#E2541F')],
 coat:[P3('#5E3417','#A9692F','#E3AE68'),P3('#5E3417','#A9692F','#E3AE68'),P3('#3d210f','#6d4120','#9a6433')]};
const PERROS={caramelo:PAL.cold,
 negro:[P3('#0F1016','#2E313C','#5A6070'),P3('#B9A690','#EFE2D0','#FFFBF2'),P3('#08080C','#1C1E27','#3B3F4C')],
 gris:[P3('#4A5160','#8D97A8','#CFD8E3'),P3('#B8C0CC','#EEF2F7','#FFFFFF'),P3('#2C323E','#5B6576','#8E9AAC')],
 blanco:[P3('#B9A88F','#EBDFCB','#FFFDF6'),P3('#D8CBB8','#FBF4E8','#FFFFFF'),P3('#8A5A30','#C08A50','#E3B57C')],
 chocolate:[P3('#331A10','#6B3A22','#A4653E'),P3('#C9A98A','#F0DCC2','#FFF8EC'),P3('#22100A','#4A2616','#7A4529')]};
const SS=1.5;
function fur(b,shape,o,pal){ // b=[x0,y0,x1,y1]
  const m=60,w=b[2]-b[0]+2*m,h=b[3]-b[1]+2*m,c=mk(w*SS,h*SS),x=c.getContext('2d');
  x.scale(SS,SS);x.translate(m-b[0],m-b[1]);const p=new Path2D();shape(p);
  const R=rng(o.seed||7),cx=(b[0]+b[2])/2,cy=(b[1]+b[3])/2;
  const zone=o.zone||(()=>0),dir=o.dir||((X,Y)=>Math.atan2((Y-cy)*.5+h*.28,(X-cx)*1.15)),L=o.len||26;
  const light=o.light||((X,Y)=>.62-.5*((Y-b[1])/(b[3]-b[1]))-.22*((X-cx)/(b[2]-b[0])));
  const col=(z,k)=>{k=cl(k);const q=pal[z];return k<.5?mix(q[0],q[1],k*2):mix(q[1],q[2],k*2-1)};
  x.save();x.clip(p);x.fillStyle=rgb(col(zone(cx,cy),.3));x.fillRect(b[0],b[1],w,h);x.restore();
  const n=(b[2]-b[0])*(b[3]-b[1])/(o.den||13);const pts=[];
  for(let i=0;i<n;i++){const X=lp(b[0],b[2],R()),Y=lp(b[1],b[3],R());if(x.isPointInPath(p,(X+m-b[0])*SS,(Y+m-b[1])*SS))pts.push([X,Y,R(),R(),R()])}
  pts.sort((a,b)=>b[1]-a[1]);x.lineCap='round';
  for(const[X,Y,r1,r2,r3]of pts){const a=dir(X,Y)+(r1-.5)*.7,l=L*(.6+r2*.75),k=.5+light(X,Y)*.75+(r3-.5)*.42;
    const ex=X+Math.cos(a)*l,ey=Y+Math.sin(a)*l,bx=X+Math.cos(a-.35*(r1-.5))*l*.5+(r2-.5)*5,by=Y+Math.sin(a)*l*.5;
    x.strokeStyle=rgb(col(zone(X,Y),k),.9);x.lineWidth=1.3+r2*1.7;x.beginPath();x.moveTo(X,Y);x.quadraticCurveTo(bx,by,ex,ey);x.stroke()}
  for(const[e,a,z]of[['t',o.fadeT,1],['b',o.fadeB,-1]])if(a){x.globalCompositeOperation='destination-out';const y0=e==='t'?b[1]-10:b[3]+10,q=x.createLinearGradient(0,y0,0,y0+a*z);q.addColorStop(0,'#000');q.addColorStop(1,'transparent');x.fillStyle=q;x.fillRect(b[0]-m,e==='t'?b[1]-m:y0-a,w,e==='t'?m-10+a:a+m)}
  return{c,x:b[0]-m,y:b[1]-m,w,h}}
const put=(g,s)=>g.drawImage(s.c,s.x,s.y,s.w,s.h);
const el=(p,x,y,a,b,r=0)=>{p.moveTo(x+a*Math.cos(r),y+a*Math.sin(r));p.ellipse(x,y,a,b,r,0,TAU)};
// ---------- perro ----------
const DOG={};
function buildDog(){for(const v of['cold','hot']){const q=PAL[v],d=DOG[v]={};
  d.tail=fur([-40,-190,120,30],p=>{p.moveTo(-30,20);p.bezierCurveTo(70,25,120,-60,80,-165);p.bezierCurveTo(60,-200,10,-150,25,-110);p.bezierCurveTo(30,-60,0,-30,-35,-25);p.closePath()},{seed:3,len:38,dir:(x,y)=>-1.2+x*.002,zone:(x,y)=>y<-125?1:0},q);
  d.hau=fur([-255,-245,255,10],p=>{el(p,-125,-112,122,122);el(p,125,-112,122,122)},{seed:4,len:32,light:(x,y)=>.35-.6*((y+245)/255)-(Math.abs(x)<60?.4:0)},q);
  d.torso=fur([-150,-470,150,0],p=>{p.moveTo(-95,-465);p.bezierCurveTo(-150,-330,-165,-180,-130,-10);p.lineTo(130,-10);p.bezierCurveTo(165,-180,150,-330,95,-465);p.closePath()},{seed:5,len:34,zone:(x,y)=>Math.abs(x+Math.sin(y*.03)*8)<78-Math.abs(y+300)*.18?1:0,light:(x,y)=>.35-.55*((y+470)/470)-Math.abs(x)*.0014},q);
  d.leg=fur([-58,-300,58,5],p=>{p.moveTo(-50,-280);p.bezierCurveTo(-52,-180,-44,-80,-52,-30);p.bezierCurveTo(-56,8,56,8,52,-30);p.bezierCurveTo(44,-80,52,-180,50,-280);p.closePath()},{seed:6,len:22,fadeT:110,dir:(x,y)=>y>-45?Math.PI/2+x*-.012:Math.PI/2-x*.004,zone:(x,y)=>y>-95+Math.sin(x*.2)*10?1:0,light:(x,y)=>.5-.35*((y+300)/300)-Math.abs(x)*.007},q);
  d.head=fur([-185,-165,185,165],p=>{p.moveTo(0,-155);p.bezierCurveTo(120,-160,172,-70,166,10);p.bezierCurveTo(168,90,110,152,0,155);p.bezierCurveTo(-110,152,-168,90,-166,10);p.bezierCurveTo(-172,-70,-120,-160,0,-155);p.closePath()},{seed:8,len:30,den:10,
    dir:(x,y)=>Math.atan2(y-20+(y<-90?-60:18),x*1.1+(y<-90?20:0)),zone:(x,y)=>((x/98)**2+((y-62)/84)**2<1||(Math.abs(x-6)<22-(y+150)*.06&&y<10&&y>-150))?1:0,light:(x,y)=>.5-.5*((y+165)/330)-(((Math.abs(x)-66)/44)**2+((y+18)/46)**2<1?.35:0)},q);
  d.tuft=fur([-60,-60,60,20],p=>{p.moveTo(-50,18);p.quadraticCurveTo(-20,-60,48,-46);p.quadraticCurveTo(30,-10,45,18);p.closePath()},{seed:9,len:44,fadeB:46,dir:(x,y)=>-1.1+x*.012},q);
  d.earL=fur([-90,-40,60,235],p=>{p.moveTo(40,-28);p.bezierCurveTo(-40,-55,-95,40,-78,150);p.bezierCurveTo(-72,215,-10,240,12,190);p.bezierCurveTo(40,120,62,60,40,-28);p.closePath()},{seed:10,len:34,zone:()=>2,dir:(x,y)=>Math.PI/2-(x+15)*.006},q);
  d.earR=fur([-70,-190,95,45],p=>{p.moveTo(-60,35);p.bezierCurveTo(-60,-60,-20,-160,25,-180);p.bezierCurveTo(75,-150,90,-40,70,40);p.closePath()},{seed:11,len:26,zone:()=>2,dir:(x,y)=>-Math.PI/2+(x-10)*.014},q);
  d.earRf=fur([-10,-190,125,-60],p=>{p.moveTo(2,-168);p.bezierCurveTo(60,-215,120,-140,104,-78);p.bezierCurveTo(80,-95,45,-110,2,-168);p.closePath()},{seed:12,len:26,zone:()=>2,light:()=>.5,dir:(x,y)=>.95},q);
  d.loaf=fur([-300,-255,300,0],p=>{p.moveTo(-285,-15);p.bezierCurveTo(-320,-170,-170,-255,0,-250);p.bezierCurveTo(170,-255,320,-170,285,-15);p.quadraticCurveTo(0,12,-285,-15);p.closePath()},{seed:13,len:36,zone:(x,y)=>Math.abs(x)<120&&y>-130?1:0},q);
  d.paw=fur([-75,-70,75,8],p=>{p.moveTo(-60,-60);p.bezierCurveTo(-85,-10,-60,8,0,6);p.bezierCurveTo(60,8,85,-10,60,-60);p.closePath()},{seed:14,len:18,zone:()=>1,dir:(x,y)=>Math.PI/2-x*.012,light:(x,y)=>.45-.5*((y+70)/80)},q);
 }}
const BW=1500,BH=1400,BO=[750,1280];let bA,bB;
function dogParts(g,d,o){const br=Math.sin(o.t*(o.pant?11:2.4)),b=o.pant?.012:.014;
  const hd=(y)=>{g.save();g.translate(o.hx||0,y+(o.pant?br*5:br*3));g.rotate((o.tilt||0)+(o.pant?Math.sin(o.t*5.5)*.012:0));
    const e=Math.sin(o.t*(o.pant?11:2.4)-.8)*(o.pant?.07:.03)+(o.ear||0);
    g.save();g.translate(112,-105);g.rotate(.18-e*.6);put(g,d.earR);
    g.fillStyle='rgba(255,150,140,.55)';g.beginPath();g.moveTo(-22,15);g.quadraticCurveTo(-8,-80,20,-118);g.quadraticCurveTo(45,-60,38,18);g.fill();put(g,d.earRf);g.restore();
    put(g,d.head);g.save();g.translate(4,-140);g.rotate(e*.8);put(g,d.tuft);g.restore();
    g.save();g.translate(-128,-92);g.rotate(.12+e);put(g,d.earL);g.restore();g.restore()};
  if(o.pose==='loaf'){g.save();g.translate(235,-60);g.rotate(.5+Math.sin(o.t*3)*.12);put(g,d.tail);g.restore();
    g.save();g.scale(1+b*br*.6,1+b*br);put(g,d.loaf);g.restore();
    for(const s of[-1,1]){g.save();g.translate(s*118,4);put(g,d.paw);g.restore()}
    hd(-178+(o.hy||0));
  }else{g.save();g.translate(185,-45);g.rotate(.25+Math.sin(o.t*(o.wag||3))*(o.wag?.28:.12));put(g,d.tail);g.restore();
    put(g,d.hau);g.save();g.scale(1+b*br,1+b*br*.5);put(g,d.torso);g.restore();
    for(const s of[-1,1]){g.save();g.translate(s*66,0);if(s<0&&o.lift){g.translate(-10,-250);g.rotate(o.lift);g.translate(0,250)}put(g,d.leg);g.restore()}
    bandana(g,o);hd(-545+(o.hy||0))}}
function dog(g,o){if(!bA){bA=mk(BW,BH);bB=mk(BW,BH)}
  const run=(c,d)=>{const x=c.getContext('2d');x.setTransform(1,0,0,1,0,0);x.globalCompositeOperation='source-over';x.clearRect(0,0,BW,BH);x.translate(...BO);x.scale(1.2,1.2);dogParts(x,d,o);return x};
  const top=o.pose==='loaf'?-420:-790,h=o.heat;run(bA,DOG.cold);
  if(h>0){const x=run(bB,DOG.hot);if(h<1){x.globalCompositeOperation='destination-in';const L=o.cool?lp(top-90,90,1-h):lp(90,top-90,h),gr=x.createLinearGradient(0,L-80,0,L+80);
      // cool: queda caliente lo de arriba; si no, lo caliente sube desde abajo
      if(o.cool){const L2=lp(top-90,90,h);const g2=x.createLinearGradient(0,L2-80,0,L2+80);g2.addColorStop(0,'#000');g2.addColorStop(1,'transparent');x.fillStyle=g2}else{gr.addColorStop(0,'transparent');gr.addColorStop(1,'#000');x.fillStyle=gr}
      x.fillRect(-2000,-2000,4000,4000)}bA.getContext('2d').setTransform(1,0,0,1,0,0);bA.getContext('2d').drawImage(bB,0,0)}
  g.save();g.translate(o.x,o.y);g.scale(o.s*(o.sx||1),o.s*(o.sy||1));if(o.rot)g.rotate(o.rot);
  const loaf=o.pose==='loaf';
  if(!o.noShadow){g.save();g.scale(1,.2);const r=loaf?350:300,s=g.createRadialGradient(0,0,20,0,0,r);s.addColorStop(0,`rgba(25,10,30,${.55*(o.sh??1)})`);s.addColorStop(1,'rgba(25,10,30,0)');g.fillStyle=s;g.beginPath();g.arc(0,0,r,0,TAU);g.fill();g.restore()}
  g.drawImage(bA,-BO[0]/1.2,-BO[1]/1.2,BW/1.2,BH/1.2);
  // cara
  const br=Math.sin(o.t*(o.pant?11:2.4));g.translate(o.hx||0,(loaf?-178:-545)+(o.hy||0)+(o.pant?br*5:br*3));g.rotate((o.tilt||0)+(o.pant?Math.sin(o.t*5.5)*.012:0));face(g,o,br);g.restore()}
function bandana(g,o){g.save();g.translate(0,-425);const w=Math.sin(o.t*3)*4;let q=g.createLinearGradient(0,-20,0,110);q.addColorStop(0,'#1C6FE0');q.addColorStop(1,'#0B47B0');g.fillStyle='rgba(20,10,30,.25)';g.beginPath();g.moveTo(-112,8);g.quadraticCurveTo(0,60,112,8);g.lineTo(w+4,128);g.closePath();g.fill();
  g.fillStyle=q;g.beginPath();g.moveTo(-116,-24);g.quadraticCurveTo(0,38,116,-24);g.quadraticCurveTo(122,8,104,16);g.lineTo(w,116);g.lineTo(-104,16);g.quadraticCurveTo(-122,8,-116,-24);g.fill();
  g.fillStyle='#fff';for(const[a,b]of[[-60,18],[-22,34],[22,34],[60,18],[0,70]]){g.beginPath();g.arc(a+w*.3,b,6.5,0,TAU);g.fill()}g.restore()}
function face(g,o,br){const lk=o.look||[0,0],h=o.heat;
  // ojos
  const bl=o.eyes==='closed'?0:(Math.sin(o.t*1.7+1)>.985?.1:1);
  for(const s of[-1,1]){g.save();g.translate(s*66,-20);
    if(o.eyes==='closed'||o.eyes==='happy'){g.strokeStyle='#2a1408';g.lineWidth=8;g.lineCap='round';g.beginPath();if(o.eyes==='happy')g.arc(0,14,25,Math.PI*1.12,Math.PI*1.88);else g.arc(0,-12,26,Math.PI*.15,Math.PI*.85);g.stroke()}
    else{g.scale(1,bl);g.fillStyle='#24120a';g.beginPath();g.ellipse(0,0,37,39,0,0,TAU);g.fill();g.fillStyle='#fff';g.beginPath();g.ellipse(0,1,32,34,0,0,TAU);g.fill();
      const px=lk[0]*8,py=lk[1]*8+2;let q=g.createRadialGradient(px,py+6,3,px,py,26);q.addColorStop(0,'#B4702E');q.addColorStop(1,'#4A2410');g.fillStyle=q;g.beginPath();g.arc(px,py,25,0,TAU);g.fill();g.fillStyle='#120804';g.beginPath();g.arc(px,py,14,0,TAU);g.fill();
      g.fillStyle='#fff';g.beginPath();g.arc(px-8,py-10,7.5,0,TAU);g.arc(px+8,py+9,3.5,0,TAU);g.fill();
      if(o.eyes==='tired'){g.fillStyle=h>.5?'#D8430F':'#C08443';g.beginPath();g.ellipse(0,-22,42,24,s*.16,0,TAU);g.fill();g.strokeStyle='#24120a';g.lineWidth=5;g.beginPath();g.moveTo(-35,-4+s*-5);g.quadraticCurveTo(0,4,35,-4+s*5);g.stroke()}}
    g.restore();
    // cejas
    g.strokeStyle=h>.5?'rgba(110,15,5,.75)':'rgba(90,48,18,.7)';g.lineWidth=9;g.lineCap='round';g.beginPath();const sad=o.eyes==='tired'||o.sad;g.moveTo(s*42,-76+(sad?-10:0));g.quadraticCurveTo(s*68,-88,s*94,-72+(sad?10:0));g.stroke()}
  // boca
  g.lineCap='round';const op=o.mouth==='pant'?.8+.2*br:o.mouth==='smile'?.45:0;
  if(op){g.save();g.fillStyle='#4a0f10';g.strokeStyle='#24120a';g.lineWidth=6;g.beginPath();g.moveTo(-54,84);g.quadraticCurveTo(0,96,54,84);g.quadraticCurveTo(44,88+62*op,0,90+66*op);g.quadraticCurveTo(-44,88+62*op,-54,84);g.fill();g.stroke();
    const tl=o.mouth==='pant'?74+14*br+(o.tong||0):26;let q=g.createLinearGradient(0,95,0,110+tl);q.addColorStop(0,'#E3475A');q.addColorStop(1,'#FF8B95');g.fillStyle=q;g.beginPath();g.moveTo(-27,104);g.bezierCurveTo(-34,110+tl*.8,-24,112+tl,0,113+tl);g.bezierCurveTo(24,112+tl,34,110+tl*.8,27,104);g.quadraticCurveTo(0,92,-27,104);g.fill();g.strokeStyle='rgba(170,30,50,.55)';g.lineWidth=4;g.beginPath();g.moveTo(0,108);g.lineTo(0,96+tl*.8);g.stroke();
    if(o.mouth==='pant'){const k=(o.t*.9)%1;g.fillStyle=`rgba(225,245,255,${.95*(1-k*k)})`;g.beginPath();g.ellipse(10,116+tl+k*k*170,6,9+k*6,0,0,TAU);g.fill()}
    g.restore()}
  g.strokeStyle='#24120a';g.lineWidth=6;g.beginPath();g.moveTo(0,58);g.lineTo(0,80);g.moveTo(-54,82);g.quadraticCurveTo(-28,104,0,80);g.quadraticCurveTo(28,104,54,82);g.stroke();
  // nariz
  let n=g.createLinearGradient(0,18,0,66);n.addColorStop(0,'#4b3a3a');n.addColorStop(.5,'#1a1012');n.addColorStop(1,'#0b0607');g.fillStyle=n;g.beginPath();g.moveTo(-36,30);g.quadraticCurveTo(0,8,36,30);g.quadraticCurveTo(38,50,8,64);g.quadraticCurveTo(0,68,-8,64);g.quadraticCurveTo(-38,50,-36,30);g.fill();
  g.fillStyle='rgba(255,255,255,.65)';g.beginPath();g.ellipse(-8,27,15,5,-.1,0,TAU);g.fill();
  g.fillStyle='rgba(80,40,20,.45)';for(const s of[-1,1])for(const[a,b]of[[44,62],[58,54],[60,70]]){g.beginPath();g.arc(s*a,b,3,0,TAU);g.fill()}}
// ---------- señor ----------
const COAT={};
function buildCoat(){const q=PAL.coat;
  COAT.body=fur([-330,-560,330,620],p=>{p.moveTo(-150,-540);p.bezierCurveTo(-330,-500,-300,-100,-330,600);p.lineTo(330,600);p.bezierCurveTo(300,-100,330,-500,150,-540);p.closePath()},{seed:21,len:50,den:22,light:(x,y)=>.4-.35*((y+560)/1180)-Math.abs(x)*.0009-(Math.abs(x)<16?.5:0)},q);
  COAT.slv=fur([-105,-40,105,520],p=>{p.moveTo(-70,-20);p.bezierCurveTo(-105,150,-90,350,-98,500);p.lineTo(98,500);p.bezierCurveTo(90,350,105,150,70,-20);p.quadraticCurveTo(0,-60,-70,-20);p.closePath()},{seed:22,len:44,den:18,light:(x,y)=>.4-.3*(y/520)-Math.abs(x)*.003},q);
  COAT.col=fur([-300,-110,300,130],p=>{p.moveTo(-250,-60);p.bezierCurveTo(-320,60,-160,130,0,118);p.bezierCurveTo(160,130,320,60,250,-60);p.bezierCurveTo(160,20,-160,20,-250,-60);p.closePath()},{seed:23,len:60,den:9,light:(x,y)=>.65-.4*((y+110)/240),dir:(x,y)=>Math.atan2(y+50,x*.7)},q)}
const sk={c:hx('#F0B48A'),h:hx('#F2512A')};
function hand(g,c){g.fillStyle=c;g.strokeStyle='rgba(120,40,20,.35)';g.lineWidth=4;g.beginPath();g.ellipse(0,38,46,52,0,0,TAU);g.fill();for(let i=0;i<4;i++){g.beginPath();g.ellipse(-31+i*21,84,13,30,(1.5-i)*.09,0,TAU);g.fill();g.stroke()}g.beginPath();g.ellipse(48,36,14,32,-.55,0,TAU);g.fill();g.stroke()}
function man(g,o){const c=mix(sk.c,sk.h,o.heat||0),C=rgb(c),D=rgb(mix(c,[90,20,20],.25)),b=Math.sin(o.t*(o.pant?9:2.2));
  g.save();g.translate(o.x,o.y);g.scale(o.s,o.s);if(o.rot)g.rotate(o.rot);
  const sh=o.shake?Math.sin(o.t*46)*o.shake:0;g.translate(sh,0);
  if(o.coat){put(g,COAT.body);
    g.fillStyle='#2b180b';for(const y of[-250,-60,130]){g.beginPath();g.arc(0,y,19,0,TAU);g.fill();g.strokeStyle='rgba(255,220,170,.5)';g.lineWidth=4;g.beginPath();g.arc(-3,y-3,11,2.6,5);g.stroke()}
  }else{let q=g.createLinearGradient(-250,-500,250,400);q.addColorStop(0,'#fff');q.addColorStop(1,'#C8D6EA');g.fillStyle=q;g.beginPath();g.moveTo(-105,-520);g.bezierCurveTo(-290,-480,-300,-330,-285,-180);g.lineTo(-205,-190);g.lineTo(-215,620);g.lineTo(215,620);g.lineTo(205,-190);g.lineTo(285,-180);g.bezierCurveTo(300,-330,290,-480,105,-520);g.closePath();g.fill();
    // camiseta celeste y blanca
    g.save();g.clip();g.fillStyle='#74B9F2';for(let i=-3;i<4;i++)g.fillRect(i*92-23,-560,46,1300);g.fillStyle=`rgba(60,110,170,${.28*(o.sweat||0)})`;g.beginPath();g.ellipse(0,-330,130*(o.sweat||0),190*(o.sweat||0),0,0,TAU);g.fill();g.restore()}
  // cuello
  g.fillStyle=D;g.beginPath();g.moveTo(-62,-640);g.lineTo(-74,-500);g.quadraticCurveTo(0,-450,74,-500);g.lineTo(62,-640);g.fill();
  // brazos
  for(const s of[-1,1]){const a=o.arm?.[s<0?0:1]??.1;g.save();g.translate(s*(o.coat?238:236),o.coat?-440:-420);g.scale(s,1);g.rotate(-a);
    if(!o.coat){g.strokeStyle=C;g.lineWidth=84;g.lineCap='round';g.beginPath();g.moveTo(0,150);g.lineTo(0,440);g.stroke();g.lineWidth=132;g.strokeStyle='#fff';g.beginPath();g.moveTo(0,30);g.lineTo(0,170);g.stroke();g.fillStyle='#74B9F2';g.fillRect(-23,-30,46,262)}
    g.save();g.translate(0,o.coat?490:450);hand(g,C);g.restore();if(o.coat)put(g,COAT.slv);g.restore()}
  // cabeza
  g.save();g.translate(0,-760+b*4+(o.hy||0));g.rotate(o.tilt||0);
  g.fillStyle=D;for(const s of[-1,1]){g.beginPath();g.ellipse(s*158,18,32,44,0,0,TAU);g.fill()}
  let q=g.createRadialGradient(-50,-60,30,0,0,230);q.addColorStop(0,rgb(mix(c,[255,235,210],.35)));q.addColorStop(1,C);g.fillStyle=q;g.beginPath();g.moveTo(0,-175);g.bezierCurveTo(140,-175,165,-60,155,30);g.bezierCurveTo(150,130,80,180,0,182);g.bezierCurveTo(-80,180,-150,130,-155,30);g.bezierCurveTo(-165,-60,-140,-175,0,-175);g.fill();
  // rulos
  const R=rng(5);for(let i=0;i<46;i++){const a=Math.PI+R()*Math.PI,r=140+R()*50,X=Math.cos(a)*r*1.02,Y=Math.sin(a)*r-22;g.fillStyle=['#2a1a18','#3b2622','#4a312b'][i%3];g.beginPath();g.arc(X,Y,30+R()*18,0,TAU);g.fill();g.strokeStyle='rgba(255,220,200,.14)';g.lineWidth=5;g.beginPath();g.arc(X-4,Y-4,18,3,5.4);g.stroke()}
  // ojos
  for(const s of[-1,1]){g.save();g.translate(s*60,-8);if(o.eyes==='closed'){g.strokeStyle='#2a1a18';g.lineWidth=9;g.lineCap='round';g.beginPath();g.arc(0,-10,27,.5,Math.PI-.5);g.stroke()}else{g.fillStyle='#fff';g.beginPath();g.ellipse(0,0,36,o.eyes==='tired'?24:40,0,0,TAU);g.fill();const l=o.look||[0,0];g.fillStyle='#2a1a18';g.beginPath();g.arc(l[0]*12,l[1]*10,19,0,TAU);g.fill();g.fillStyle='#fff';g.beginPath();g.arc(l[0]*12-6,l[1]*10-7,6,0,TAU);g.fill();if(o.eyes==='tired'){g.fillStyle=D;g.beginPath();g.ellipse(0,-24,42,20,0,0,TAU);g.fill()}}g.restore();
    g.strokeStyle='#2a1a18';g.lineWidth=17;g.lineCap='round';g.beginPath();const w=o.worry?16:0;g.moveTo(s*28,-68-w);g.quadraticCurveTo(s*62,-84,s*98,-62+w*.6);g.stroke()}
  g.fillStyle=D;g.beginPath();g.ellipse(0,38,27,23,0,0,TAU);g.fill();
  // boca + bigote
  if(o.mouth==='open'){g.fillStyle='#5a1515';g.beginPath();g.ellipse(0,116,40,26+b*5,0,0,TAU);g.fill();g.fillStyle='#F0707A';g.beginPath();g.ellipse(0,132,26,12,0,0,TAU);g.fill()}else{g.strokeStyle='#7a2c22';g.lineWidth=8;g.beginPath();if(o.mouth==='smile')g.arc(0,82,42,.4,Math.PI-.4);else g.arc(0,150,36,Math.PI+.5,-.5);g.stroke()}
  g.fillStyle='#2f1d1a';g.beginPath();g.moveTo(0,68);g.bezierCurveTo(40,54,88,70,104,108);g.bezierCurveTo(70,104,30,108,0,92);g.bezierCurveTo(-30,108,-70,104,-104,108);g.bezierCurveTo(-88,70,-40,54,0,68);g.fill();
  if(o.sweat)drops(g,o.t,o.sweat,[[-120,-60],[-90,70],[118,-40],[92,80],[-30,-110],[40,-100],[0,150],[-140,40],[138,50]],o.coat?1.2:1);
  g.restore();
  if(o.coat){g.save();g.translate(0,-505);put(g,COAT.col);g.restore()}
  if(o.sweat&&!o.coat){drops(g,o.t+.4,o.sweat,[[-150,-430],[-60,-400],[60,-420],[150,-380],[-120,-250],[0,-260],[110,-220],[-60,-120],[70,-80],[-140,-40],[150,-20],[0,30]],1.25);
    for(const s of[-1,1])drops(g,o.t+s,o.sweat,[[s*262,-200],[s*285,-90],[s*276,-20],[s*300,60]],1.1)}
  g.restore()}
function drop(g,x,y,r){g.beginPath();g.moveTo(x,y-r*1.9);g.bezierCurveTo(x+r*.5,y-r,x+r,y-r*.3,x+r,y+r*.1);g.arc(x,y+r*.1,r,0,Math.PI);g.bezierCurveTo(x-r,y-r*.3,x-r*.5,y-r,x,y-r*1.9);g.fill()}
function drops(g,t,am,pts,s=1){t+=20;pts.forEach(([x,y],i)=>{if(i/pts.length>am)return;const k=(t*(.55+(i%4)*.12)+i*.37)%1,r=(8+(i%3)*4)*s*Math.min(1,k*5);const Y=y+k*k*95;g.globalAlpha=1-Math.max(0,k-.75)*4;g.fillStyle='#8FD8FF';drop(g,x,Y,r);g.fillStyle='rgba(255,255,255,.9)';g.beginPath();g.arc(x-r*.3,Y-r*.1,r*.3,0,TAU);g.fill();g.globalAlpha=1})}
// ---------- manta ----------
let MT;function buildMat(){const w=1200,h=800;MT=mk(w,h);const x=MT.getContext('2d'),im=x.createImageData(w/2,h/2),R=rng(9),pt=[];for(let i=0;i<150;i++)pt.push([R()*w/2,R()*h/2]);
  for(let j=0;j<h/2;j++)for(let i=0;i<w/2;i++){const u=i+9*Math.sin(j*.06)+4*Math.sin(j*.17+i*.05),v=j+9*Math.sin(i*.05)+4*Math.sin(i*.15);let a=1e9,b=1e9;for(const p of pt){const d=(p[0]-u)**2+(p[1]-v)**2;if(d<a){b=a;a=d}else if(d<b)b=d}const e=Math.sqrt(b)-Math.sqrt(a),k=Math.pow(cl(1-e/9),2.2),n=(j*w/2+i)*4,q=mix(mix([22,104,214],[64,166,242],cl(e/26)),[214,247,255],k*.92);im.data[n]=q[0];im.data[n+1]=q[1];im.data[n+2]=q[2];im.data[n+3]=255}
  const c=mk(w/2,h/2);c.getContext('2d').putImageData(im,0,0);x.beginPath();x.roundRect(0,0,w,h,70);x.clip();x.drawImage(c,0,0,w,h);x.lineWidth=74;x.strokeStyle='#0F4FBF';x.beginPath();x.roundRect(0,0,w,h,70);x.stroke();x.lineWidth=5;x.setLineDash([16,12]);x.strokeStyle='rgba(190,225,255,.8)';x.beginPath();x.roundRect(22,22,w-44,h-44,52);x.stroke();x.setLineDash([])}
// cuadrilátero en perspectiva: ancho arriba wt, abajo wb, alto h, centrado en (x,y=borde de abajo)
function mat(g,x,y,wt,wb,h,o={}){const n=70,th=o.th??12,part=o.unroll??1;g.save();
  if(!o.noShadow){const s=g.createRadialGradient(0,0,wb*.2,0,0,wb*.62);s.addColorStop(0,'rgba(20,10,40,.5)');s.addColorStop(1,'rgba(20,10,40,0)');g.save();g.translate(x,y-h*.4+(o.lift||0));g.scale(1,h/wb*1.15);g.fillStyle=s;g.beginPath();g.arc(0,0,wb*.62,0,TAU);g.fill();g.restore()}
  const wob=k=>o.wave?Math.sin(k*5+o.wave*9)*o.waveA:0;
  for(let p=1;p>=0;p--)for(let i=0;i<n;i++){const k=i/n;if(k<1-part)continue;const f=k/(1+(1-k)*(wb/wt-1)),w=lp(wt,wb,k),yy=y-h+h*k+wob(k);
    if(p){g.fillStyle='#0A3A94';g.fillRect(x-w/2+(k<.1?(0.1-k)*200:0),yy+th,w-(k<.1?(0.1-k)*400:0),h/n+2);if(k>.93)g.fillRect(x-w/2+(k-.93)*300,yy,w-(k-.93)*600,th)}
    else g.drawImage(MT,0,Math.min(799,f*800),1200,Math.max(1,800/n*1.3),x-w/2,yy,w,h/n+1.5)}
  if(part<1){const k=1-part,w=lp(wt,wb,k),yy=y-h+h*k,r=26+74*(1-part);const q=g.createLinearGradient(0,yy-r*1.7,0,yy+r*.3);q.addColorStop(0,'#2A78E4');q.addColorStop(.35,'#7CC4FF');q.addColorStop(1,'#0A3A94');g.fillStyle=q;g.beginPath();g.roundRect(x-w/2-6,yy-r*1.7,w+12,r*2,r);g.fill()}
  if(o.glow){g.globalCompositeOperation='lighter';const R=rng(4);for(let i=0;i<26;i++){const kx=R(),ky=R(),ph=R()*6,al=Math.max(0,Math.sin(o.t*2.6+ph))**4*o.glow,w=lp(wt,wb,ky)*.9;spark(g,x-w/2+w*kx,y-h+h*ky,16+R()*20,al)}}
  g.restore()}
function spark(g,x,y,r,a,c='200,245,255'){if(a<.02)return;const q=g.createRadialGradient(x,y,0,x,y,r);q.addColorStop(0,`rgba(${c},${a})`);q.addColorStop(1,`rgba(${c},0)`);g.fillStyle=q;g.beginPath();g.arc(x,y,r,0,TAU);g.fill();g.fillStyle=`rgba(255,255,255,${a})`;g.beginPath();g.moveTo(x,y-r*.9);g.quadraticCurveTo(x,y,x+r*.9,y);g.quadraticCurveTo(x,y,x,y+r*.9);g.quadraticCurveTo(x,y,x-r*.9,y);g.quadraticCurveTo(x,y,x,y-r*.9);g.fill()}
function steam(g,x,y,w,h,t,a,n=7,c='255,225,150'){if(a<=0)return;g.lineCap='round';for(let i=0;i<n;i++){const k=(t*.42+i*.291)%1,X=x+(i/(n-1)-.5)*w,Y=y-k*h;g.strokeStyle=`rgba(${c},${a*Math.sin(k*Math.PI)})`;g.lineWidth=9;g.beginPath();for(let j=0;j<=12;j++){const yy=Y-j*11,xx=X+Math.sin(j*.7+t*4+i)*13;j?g.lineTo(xx,yy):g.moveTo(xx,yy)}g.stroke()}}

let SOLE;function buildSole(){SOLE=fur([-250,-260,250,250],p=>{p.moveTo(0,-240);p.bezierCurveTo(190,-250,250,-60,225,60);p.bezierCurveTo(210,220,90,240,0,240);p.bezierCurveTo(-90,240,-210,220,-225,60);p.bezierCurveTo(-250,-60,-190,-250,0,-240);p.closePath()},{seed:31,len:40,den:11,zone:()=>0,dir:(x,y)=>Math.atan2(y,x)},PAL.hot)}
const PADS=[[-140,-50,46,62,-.35],[-52,-140,48,66,-.1],[52,-140,48,66,.1],[140,-50,46,62,.35]];
function sole(g,t,am){put(g,SOLE);const pad=()=>{let q=g.createLinearGradient(0,-200,0,200);q.addColorStop(0,'#7a4a4a');q.addColorStop(1,'#35191d');return q};g.fillStyle=pad();for(const[x,y,a,b,r]of PADS){g.beginPath();g.ellipse(x,y,a,b,r,0,TAU);g.fill()}
 g.beginPath();g.moveTo(0,-20);g.bezierCurveTo(80,-30,140,70,125,130);g.bezierCurveTo(110,185,50,150,0,152);g.bezierCurveTo(-50,150,-110,185,-125,130);g.bezierCurveTo(-140,70,-80,-30,0,-20);g.fill();
 g.fillStyle='rgba(255,220,220,.28)';for(const[x,y,a,b,r]of PADS){g.beginPath();g.ellipse(x-10,y-22,a*.45,b*.25,r,0,TAU);g.fill()}g.beginPath();g.ellipse(-30,22,44,16,-.3,0,TAU);g.fill();
 drops(g,t,am,[[-145,-40],[-50,-130],[55,-140],[140,-45],[-50,70],[40,50],[0,115],[80,110],[-85,120]],2.1)}
