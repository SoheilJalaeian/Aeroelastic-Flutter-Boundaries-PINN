"use strict";

// Orthographic illustration using the tip-normalized shapes in physics.py.
// The profile, chord exaggeration, amplitudes and phase offset are schematic.
function createWing(canvas) {
  const ctx = canvas.getContext("2d");
  const clamp = (x, lo, hi) => Math.min(hi, Math.max(lo, x));
  const palette = ["2858ff","009bff","00e7ff","30eaa9","c4f34b","ffcb27","ff7329","ff384a"]
    .map(hex => hex.match(/../g).map(v => parseInt(v, 16)));
  const phi = u => u*u*(6-4*u+u*u)/3;
  const psi = u => u*(2-u);
  const profile = x => .19*(1.4845*Math.sqrt(x)-.63*x-1.758*x*x+1.4215*x**3-.518*x**4);
  const spanDiv = 48, chordDiv = 16;
  const chord = STUDY.wing.chord_m / STUDY.wing.span_m * 1.68;
  const colors = Array.from({length:spanDiv}, (_,i) => {
    const t = phi((i+.5)/spanDiv)*(palette.length-1), k = Math.floor(t);
    return palette[k].map((v,j) => v+(palette[k+1][j]-v)*(t-k));
  });
  let w, h, yaw, elevation, phase, current, frame, drag, running = false;

  function path(points, stroke, width=1, fill=null) {
    ctx.beginPath();
    for (const [x,y] of points) ctx.lineTo(x,y);
    if (fill) {ctx.closePath();ctx.fillStyle=fill;ctx.fill()}
    if (stroke) {ctx.strokeStyle=stroke;ctx.lineWidth=width;ctx.stroke()}
  }
  function dot([x,y], r, color) {
    ctx.fillStyle=color;ctx.beginPath();ctx.arc(x,y,r,0,2*Math.PI);ctx.fill();
  }
  function draw() {
    if (!current || !w || !h) return;
    ctx.clearRect(0,0,w,h);
    const ca=Math.cos(yaw), sa=Math.sin(yaw), el=Math.sin(elevation);
    const size=Math.min(w*.82/(ca+chord*sa), (h-58)/((sa+.4*ca)*el+.20));
    const centerY=h*.51;
    const travel=.066*Math.sin(phase);
    function project(u,v,z) {
      return [w*.51+size*((u-.5)*ca+v*sa),
              centerY+size*((-(u-.5)*sa+v*ca)*el-z)];
    }
    function surface(u,x,side=1) {
      const angle=.19*psi(u)*Math.sin(phase+.85);
      const offset=(x-STUDY.wing.ea_fraction)*chord, height=side*profile(x)*chord;
      return project(u,offset*Math.cos(angle)+height*Math.sin(angle),
        phi(u)*travel+height*Math.cos(angle)-offset*Math.sin(angle));
    }

    // Faint lines of the tunnel reference plane, fading at the edges.
    const grid=ctx.createRadialGradient(w*.5,h*.5,0,w*.5,h*.5,w*.6);
    grid.addColorStop(0,"#589bc854");grid.addColorStop(.7,"#528ec227");grid.addColorStop(1,"#497fa600");
    const plane=(u,v) => [w*.5+size*(u*ca+v*sa),h*.55+size*(-u*sa+v*ca)*el];
    const spacing=Math.max(.065,24/size);
    for(let i=-36;i<=36;i++) {
      const v=i*spacing;
      path([plane(-3,v),plane(3,v)],grid,.7);
      path([plane(v,-3),plane(v,3)],grid,.7);
    }
    for(let j=0;j<=14;j++) {
      const u=(j-7)*.079;
      for(let k=-2;k<3;k++) {
        const v=k*.44+((j*37)%11)*.04;
        const a=plane(u,v), b=plane(u,v+.16);
        const streak=ctx.createLinearGradient(...a,...b);
        streak.addColorStop(0,"#71d7ff00");streak.addColorStop(1,"#75d5ff50");
        path([a,b],streak,1);
      }
    }

    // Bolted root plate.
    const edge=.195;
    const plate=(u,v,z) => project(u,v,z);
    const face=(u) => [plate(u,-edge,.075),plate(u,edge,.075),plate(u,edge,-.075),plate(u,-edge,-.075)];
    const front=face(0), back=face(-.029);
    const steel=ctx.createLinearGradient(...front[0],...front[2]);
    steel.addColorStop(0,"#506682");steel.addColorStop(.45,"#25384e");steel.addColorStop(1,"#506a83");
    path([back[0],front[0],front[1],back[1]],"#b1c9e3",1,"#8195ae");
    path([back[1],front[1],front[2],back[2]],"#7892af",1,"#26364b");
    path(front,"#94abc6",1,steel);
    for (const v of [-.163,.17]) for (const z of [-.05,.05]) {
      const p=plate(0,v,z);
      dot(p,size*.009,"#a6bdd1");dot(p,size*.007,"#162539");dot(p,size*.003,"#657d98");
    }

    // Render both skins back to front, then close the free end.
    for(const side of [-1,1]) {
      const rows=Array.from({length:spanDiv+1},(_,i) =>
        Array.from({length:chordDiv+1},(_,j)=>surface(i/spanDiv,(j/chordDiv)**1.35,side)));
      for(let i=0;i<spanDiv;i++) {
        for(let j=0;j<chordDiv;j++) {
          const cell=[rows[i][j],rows[i+1][j],rows[i+1][j+1],rows[i][j+1]];
          const light=side<0?.48:.99+.18*Math.cos((j-3)*.32)-.1*j/chordDiv;
          const rgb=colors[i].map(v=>Math.round(v*light));
          const color="rgb("+rgb.join(",")+")";
          path(cell,color,1.2,color);
        }
      }
      for(const row of rows) path(row,"#071a3f8a",.8);
      for(let j=0;j<=chordDiv;j++) {
        path(rows.map(row=>row[j]),j===0||j===chordDiv?"#c0f7ffad":"#071a3f75",.85);
      }
      if(side===1) path(rows.map(row=>row[3]),"#ffffff8c",1.2);
    }
    const tip=Array.from({length:32},(_,j)=>j/31);
    path([...tip.map(x=>surface(1,x)),...tip.reverse().map(x=>surface(1,x,-1))],"#ff987d",1,"#b43240");

    if (current.station_m!==null) {
      const u=current.station_m/STUDY.wing.span_m;
      const p=surface(u,STUDY.wing.ea_fraction);
      const dir=p[0]>125?-1:1;
      const label="Weight "+current.weight;
      ctx.font="500 12px Segoe UI, sans-serif";
      const length=ctx.measureText(label).width+20;
      const y=Math.max(64,p[1]-Math.min(75,h*.23));
      const x=p[0]+dir*(w<480?16:36);
      path([p,[x,y],[x+dir*12,y]],"#d9ecff",1.2);
      dot(p,10,"#06172869");dot(p,6,"#fff");dot(p,3.7,"#102334");
      const left=x+dir*12-(dir<0?length:0);
      ctx.beginPath();ctx.roundRect(left,y-13,length,26,5);
      ctx.fillStyle="#101d2df5";ctx.fill();ctx.lineWidth=1;ctx.strokeStyle="#516981";ctx.stroke();
      ctx.fillStyle="#f2f7ff";ctx.fillText(label,left+10,y+4);
    }
    const origin=[w<500?25:54,h-39];
    ctx.font="11px Segoe UI, sans-serif";
    for(const [dx,dy,color,name] of [[sa,ca*el,"#fa8697","x"],[ca,-sa*el,"#62e5ae","y"],[0,-1,"#76abff","z"]]) {
      const s=(w<500?17:26)/Math.hypot(dx,dy);
      const at=d=>[origin[0]+dx*s*d,origin[1]+dy*s*d];
      path([origin,at(1)],color,1.6);dot(at(1),2,color);
      ctx.fillStyle=color;ctx.fillText(name,at(1.42)[0]-3,at(1.42)[1]+3);
    }
    dot(origin,2.5,"#dde6ff");
  }
  function reset() {yaw=.57;elevation=.39;phase=.62;draw()}
  function rotate(y,e) {yaw=clamp(y,.18,1.05);elevation=clamp(e,.23,.81);draw()}
  canvas.onpointerdown=e=>{
    drag=[e.clientX,e.clientY,yaw,elevation];
    canvas.setPointerCapture(e.pointerId);
  };
  canvas.onlostpointercapture=()=>drag=null;
  canvas.onpointermove=e=>{
    if(drag) rotate(drag[2]+(e.clientX-drag[0])*.005,drag[3]+(e.clientY-drag[1])*.005);
  };
  canvas.onkeydown=e=>{
    const step={ArrowRight:[.08,0],ArrowLeft:[-.08,0],ArrowUp:[0,.08],ArrowDown:[0,-.08]}[e.key];
    if(step){e.preventDefault();rotate(yaw+step[0],elevation+step[1])}
  };
  new ResizeObserver(()=>{
    w=canvas.clientWidth;h=canvas.clientHeight;
    const dpr=Math.min(2,devicePixelRatio);
    canvas.width=w*dpr;canvas.height=h*dpr;
    ctx.setTransform(dpr,0,0,dpr,0,0);draw();
  }).observe(canvas);

  function play(on) {
    running=on;
    cancelAnimationFrame(frame);
    let last=performance.now();
    function animate(now) {
      if(now-last>=1000/45) {
        phase+=Math.min(80,now-last)*.001*2*Math.PI*.05*STUDY.predictions[current.run].pinn.f_Hz;
        last=now;
        draw();
      }
      frame=requestAnimationFrame(animate);
    }
    if(on) frame=requestAnimationFrame(animate);
  }
  reset();
  return {play,reset,setRun(row){current=row;draw()},get playing(){return running}};
}
