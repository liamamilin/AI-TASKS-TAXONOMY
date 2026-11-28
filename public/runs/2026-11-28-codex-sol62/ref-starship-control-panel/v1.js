/* Paste into sketch.js in the p5.js web editor. Click a bright echo to lock;
   press SPACE to fold space, R to reset, or drag the radar to tune the drive. */
let echoes = [], motes = [], lock = -1, tuning = .56, jump = 0, wave = 0, pulse = -1000;
const W = 980, H = 620;
function setup() {
 createCanvas(min(windowWidth-12,W),min(windowHeight-12,H));
 pixelDensity(1);textFont('monospace');randomSeed(86);
 for(let i=0;i<5;i++) echoes.push({name:['KESTREL','NOCTILUCA','MIRROR 7','CAPELLA','ASH TRANSIT'][i],a:random(TAU),r:random(45,173),speed:random(-.17,.19),phase:random(TAU),tone:[136,151,173,117,160][i]});
 for(let i=0;i<180;i++)motes.push([random(W),random(H),random(.25,2)]);
}
function windowResized(){resizeCanvas(min(windowWidth-12,W),min(windowHeight-12,H))}
function layout(){const s=min(width/W,height/H);return{s,x:(width-W*s)/2,y:(height-H*s)/2}}
function point(e){let a=e.a+millis()*.0006*e.speed;return [288+cos(a)*e.r,310+sin(a)*e.r]}
function ink(a=255){return color(128,229,220,a)}
function textAt(txt,x,y,size=13,col=ink()){noStroke();fill(col);textSize(size);text(txt,x,y)}
function outline(x,y,w,h){noFill();stroke(60,117,127);rect(x,y,w,h,7)}
function px(){const l=layout();return[(mouseX-l.x)/l.s,(mouseY-l.y)/l.s]}
function draw(){
 const l=layout();background(5,15,24);translate(l.x,l.y);scale(l.s);
 const time=millis()/1000;const folding=jump>0;const intensity=folding?sin(PI*jump):0;
 for(const [x,y,r] of motes){stroke(138,237,235,65+r*45);const tx=width*.5+(x-width*.5)*(1+intensity*.55),ty=310+(y-310)*(1+intensity*.55);line(tx,ty,tx+(tx-490)*intensity*.12+r,ty+(ty-310)*intensity*.15)}
 noStroke();fill(6,23,32,236);rect(22,19,936,582,9);
 outline(22,19,936,582);outline(46,114,484,400);outline(547,114,385,400);outline(46,533,886,44);
 textAt('VESPER  /  DEEP TRANSIT',46,57,24);textAt('FTL ARRAY  /  FLIGHT CONSOLE',48,84,12,color(126,172,183));textAt('VESPER SHIPTIME  '+nf(floor(time/60),2)+':'+nf(floor(time)%60,2),685,57,13);
 textAt('SUBSPACE INTERFEROMETER',63,140);textAt('DRIVE TELEMETRY',564,140);
 const cx=288,cy=310,rr=172;
 push();translate(cx,cy);noFill();
 for(let r=43;r<=rr;r+=43){stroke(66,143,152,110);circle(0,0,r*2)}
 for(let a=0;a<TAU;a+=PI/12){stroke(82,166,170,105);line(cos(a)*155,sin(a)*155,cos(a)*172,sin(a)*172)}
 stroke(63,141,153);line(-rr,0,rr,0);line(0,-rr,0,rr);
 let heading=time*.85;
 for(let i=0;i<20;i++){const a=heading-.024*i;stroke(113,242,222,185-i*8);line(0,0,cos(a)*rr,sin(a)*rr)}
 if(intensity){stroke(255,185,126,200);circle(0,0,rr*2*jump)}
 pop();
 for(let i=0;i<echoes.length;i++){const e=echoes[i],[x,y]=point(e);noStroke();fill(lock===i?color(255,186,107):ink(180+60*sin(time*3+e.phase)));circle(x,y,lock===i?10:6);textAt(e.name,x+9,y-7,10);if(lock===i){noFill();stroke(255,186,107);rect(x-12,y-12,24,24,3);line(x+12,y,y<310?510:490,y)}}
 const target=echoes[lock], power=abs(tuning-(target?target.tone/240:.56));
 textAt(target?'TARGET  '+target.name:'TARGET  · NO LOCK',565,181,17,target?color(255,186,107):ink());
 textAt('FIELD TUNING',565,218);stroke(45,94,112);line(570,241,906,241);stroke(137,243,228);line(570,241,570+tuning*336,241);noStroke();fill(252,182,113);circle(570+tuning*336,241,11);
 if(target){stroke(252,182,113);line(570+target.tone/240*336,251,570+target.tone/240*336,263)}
 textAt('COHERENCE  '+nf(100*(1-min(1,power*3)),2,1)+'%',565,286);
 stroke(38,80,95);for(let x=570;x<908;x+=18)line(x,313,x,423);for(let y=313;y<=423;y+=22)line(570,y,904,y);
 stroke(134,232,220);noFill();beginShape();for(let i=0;i<336;i++){const envelope=sin(i*.026+time*1.3);vertex(570+i,371+envelope*sin(i*.15+time*5)*34*(.55+power)+sin(i*.03+time*3)*13*intensity)}endShape();
 const msg=jump>0?'SPACE FOLD IN PROGRESS':millis()-pulse<2500?(wave?'TRANSIT COMPLETE  /  AXIS '+wave:'ALIGN TUNING WITH TARGET MARK'):target&&power<.065?'READY  /  SPACE TO FOLD':'SELECT ECHO  /  DRAG TUNER';
 textAt(msg,565,468,12,color(255,186,107));textAt('CLICK AN ECHO  ·  DRAG TUNING BAR  ·  SPACE FOLD  ·  R RESET',63,561,13);
 if(jump>0){jump-=min(.04,deltaTime/1000)*.36;if(jump<=0){wave++;pulse=millis();for(const e of echoes)e.a+=.8+random(1.7)}}
}
function mousePressed(){const [x,y]=px();for(let i=0;i<echoes.length;i++){const p=point(echoes[i]);if(dist(x,y,...p)<22){lock=i;return}}if(x>=562&&x<=914&&y>215&&y<265)tuning=constrain((x-570)/336,0,1)}
function mouseDragged(){const [x,y]=px();if(x>=550&&x<=930&&y>208&&y<277)tuning=constrain((x-570)/336,0,1)}
function keyPressed(){if(key===' '&&jump<=0){if(lock>=0&&abs(tuning-echoes[lock].tone/240)<.065)jump=1;else{wave=0;pulse=millis()}return false}if(key==='r'||key==='R'){lock=-1;tuning=.56;jump=0;wave=0;pulse=-1000}}
