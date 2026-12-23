// Paints the ask orb: blue and white fluid flowing inside a disc. One WebGL canvas is drawn off screen and copied into
// each visible .ask-ball canvas. It livens up on hover, while typing and while an answer is on its way, and blooms when
// the answer lands. Without WebGL the plain CSS gradient on .ask-ball shows instead.
(() => {
  const SIZE = 224;
  const FRAG = `precision highp float;
varying vec2 p; uniform float t, live, bloom;
vec2 hash(vec2 q){ vec3 a=fract(vec3(q.xyx)*vec3(.1031,.1030,.0973)); a+=dot(a,a.yzx+33.33); return fract((a.xx+a.yz)*a.zy)*2.-1.; }
float noise(vec2 q){ vec2 i=floor(q), f=q-i, u=f*f*f*(f*(f*6.-15.)+10.);
  return mix(mix(dot(hash(i),f), dot(hash(i+vec2(1,0)),f-vec2(1,0)), u.x),
             mix(dot(hash(i+vec2(0,1)),f-vec2(0,1)), dot(hash(i+1.),f-1.), u.x), u.y); }
float fbm(vec2 q){ float s=0., a=.6; for(int i=0;i<3;i++){ s+=a*noise(q); q=mat2(1.6,1.2,-1.2,1.6)*q+7.3; a*=.36; } return s; }
void main(){
  float r=length(p), edge=.965+.012*live*sin(3.*atan(p.y,p.x)+t*2.);
  vec2 u=p*(.8+.28*r*r);                                      // bulges like a sphere
  float a=(.35+.9*live)*sin(t*.35)*(1.-r); u=mat2(cos(a),-sin(a),sin(a),cos(a))*u;  // slow swirl
  vec2 q=vec2(fbm(u*.9+vec2(0.,t*.16)), fbm(u*.9+vec2(5.2,-t*.13)));              // currents bend currents
  vec2 w=vec2(fbm(u+q*1.5+vec2(1.7,t*.1)), fbm(u+q*1.5+vec2(8.3,-t*.12)));
  float body=fbm(u*.95+w*1.5-vec2(t*.07,t*.05));
  float wisp=fbm(u*1.7+w*2.2+vec2(t*.09,3.1));
  float h=.13+u.y*.72+body*1.7+wisp*.32+.06*sin(t*.5)+bloom*.55*(1.-r);                 // height of the cloud bank
  vec3 c=mix(vec3(.02,.21,.70), vec3(.07,.41,.93), smoothstep(-.75,-.2,h));
  c=mix(c, vec3(.27,.61,.97), smoothstep(-.22,.12,h));
  c=mix(c, vec3(.72,.88,1.), smoothstep(.04,.36,h));
  c=mix(c, vec3(1.), smoothstep(.3,.66,h));
  c+=.10*smoothstep(.12,.5,wisp)*(1.-smoothstep(.1,.5,h));    // fine white veins in the blue
  c=mix(c, vec3(.35,.62,.98), .28*smoothstep(.72,1.,r));       // soft misty rim
  float m=1.-smoothstep(edge-.018,edge+.006,r);
  gl_FragColor=vec4(min(c,1.)*m,m);
}`;
  const gl = Object.assign(document.createElement('canvas'), { width: SIZE, height: SIZE })
    .getContext('webgl', { premultipliedAlpha: true, preserveDrawingBuffer: true, powerPreference: 'low-power' });
  if (!gl) return;
  const prog = gl.createProgram();
  for (const [type, src] of [[gl.VERTEX_SHADER, 'attribute vec2 a; varying vec2 p; void main(){ p=a; gl_Position=vec4(a,0.,1.); }'], [gl.FRAGMENT_SHADER, FRAG]]) {
    const s = gl.createShader(type);
    gl.shaderSource(s, src);
    gl.compileShader(s);
    gl.attachShader(prog, s);
  }
  gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) return console.warn('orb:', gl.getProgramInfoLog(prog));
  gl.useProgram(prog);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  const at = gl.getAttribLocation(prog, 'a');
  gl.enableVertexAttribArray(at);
  gl.vertexAttribPointer(at, 2, gl.FLOAT, false, 0, 0);
  const [uT, uLive, uBloom] = ['t', 'live', 'bloom'].map(n => gl.getUniformLocation(prog, n));

  const views = [...document.querySelectorAll('.ask-ball canvas')].map(c => c.getContext('2d'));
  const orbs = [...document.querySelectorAll('.ask-orb')];
  const still = matchMedia('(prefers-reduced-motion:reduce)');
  let t = 40, live = 0, bloom = 0, busy = false, last = 0, cost = 0;

  function paint() {
    gl.uniform1f(uT, t); gl.uniform1f(uLive, live); gl.uniform1f(uBloom, bloom);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    for (const v of views) {
      const c = v.canvas, size = Math.round(c.clientWidth * Math.min(devicePixelRatio || 1, 2));
      if (!size) continue; // hidden
      if (c.width !== size) c.width = c.height = size;
      v.imageSmoothingQuality = 'high';
      v.clearRect(0, 0, size, size);
      v.drawImage(gl.canvas, 0, 0, size, size);
    }
  }
  function frame(now) {
    requestAnimationFrame(frame); // the browser stops calling this while the tab is hidden
    if (now - last < Math.max(30, cost * 8) || gl.isContextLost()) return; // 30 a second is plenty, fewer on slow computers
    const dt = Math.min((now - last) / 1000, .25);
    last = now;
    if (still.matches) { if (views.some(v => v.canvas.clientWidth && v.canvas.width !== Math.round(v.canvas.clientWidth * Math.min(devicePixelRatio || 1, 2)))) paint(); return; }
    const wasBusy = busy;
    busy = orbs.some(o => o.classList.contains('busy'));
    if (wasBusy && !busy) bloom = 1;
    const want = busy ? 1 : orbs.some(o => o.matches(':hover')) ? .4 : 0;
    live += (want - live) * Math.min(dt * 3, 1);
    bloom *= Math.exp(-dt * 1.6);
    t += dt * (.9 + 3.2 * live);
    const start = performance.now();
    paint();
    cost += (performance.now() - start - cost) * .2;
  }
  document.getElementById('ask-in').addEventListener('input', () => { live = Math.min(live + .16, .8); });
  paint();
  requestAnimationFrame(frame);
})();
