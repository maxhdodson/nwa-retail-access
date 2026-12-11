function Ve(i,t,r,e="",o=[]){let s=`#version 300 es
precision highp float;
precision highp int;
precision highp sampler2D;
precision highp sampler2DShadow;
`+e+`
`,a=(g,m)=>{let v=i.createShader(g);return i.shaderSource(v,s+m),i.compileShader(v),v},l=i.createProgram(),u=a(i.VERTEX_SHADER,t),p=a(i.FRAGMENT_SHADER,r);return i.attachShader(l,u),i.attachShader(l,p),o.forEach((g,m)=>i.bindAttribLocation(l,m,g)),i.linkProgram(l),l._check=()=>{if(!i.getProgramParameter(l,i.LINK_STATUS)){let g=i.getShaderInfoLog(u)+`
`+i.getShaderInfoLog(p)+`
`+i.getProgramInfoLog(l);throw new Error("shader: "+g)}l._check=null},l.u=new Proxy({},{get:(g,m)=>m in g?g[m]:g[m]=i.getUniformLocation(l,m)}),l}function ot(i,t){return t._check&&t._check(),i.useProgram(t),t.u}function X(i,t,r=i.ARRAY_BUFFER){let e=i.createBuffer();return r===i.ELEMENT_ARRAY_BUFFER&&i.bindVertexArray(null),i.bindBuffer(r,e),i.bufferData(r,t,i.STATIC_DRAW),e}function ft(i,t,r){let e=i.createVertexArray();i.bindVertexArray(e);for(let o of t)i.bindBuffer(i.ARRAY_BUFFER,o.buf),i.enableVertexAttribArray(o.loc),o.int?i.vertexAttribIPointer(o.loc,o.size,o.type,o.stride||0,o.off||0):i.vertexAttribPointer(o.loc,o.size,o.type||i.FLOAT,!!o.norm,o.stride||0,o.off||0),o.div&&i.vertexAttribDivisor(o.loc,o.div);return r&&i.bindBuffer(i.ELEMENT_ARRAY_BUFFER,r),i.bindVertexArray(null),e}function dt(i,t,r,e,o,s,a,l=i.LINEAR,u=i.CLAMP_TO_EDGE){let p=i.createTexture();return i.bindTexture(i.TEXTURE_2D,p),i.pixelStorei(i.UNPACK_ALIGNMENT,1),i.texImage2D(i.TEXTURE_2D,0,e,t,r,0,o,s,a||null),i.texParameteri(i.TEXTURE_2D,i.TEXTURE_MIN_FILTER,l),i.texParameteri(i.TEXTURE_2D,i.TEXTURE_MAG_FILTER,l),i.texParameteri(i.TEXTURE_2D,i.TEXTURE_WRAP_S,u),i.texParameteri(i.TEXTURE_2D,i.TEXTURE_WRAP_T,u),p}function At(i,t,r){let e=i.createFramebuffer();return i.bindFramebuffer(i.FRAMEBUFFER,e),t&&i.framebufferTexture2D(i.FRAMEBUFFER,i.COLOR_ATTACHMENT0,i.TEXTURE_2D,t,0),r&&(r instanceof WebGLRenderbuffer?i.framebufferRenderbuffer(i.FRAMEBUFFER,i.DEPTH_ATTACHMENT,i.RENDERBUFFER,r):i.framebufferTexture2D(i.FRAMEBUFFER,i.DEPTH_ATTACHMENT,i.TEXTURE_2D,r,0)),t||(i.drawBuffers([i.NONE]),i.readBuffer(i.NONE)),i.bindFramebuffer(i.FRAMEBUFFER,null),e}var Xt={mul(i,t,r=new Float32Array(16)){for(let e=0;e<4;e++)for(let o=0;o<4;o++)r[e*4+o]=i[o]*t[e*4]+i[4+o]*t[e*4+1]+i[8+o]*t[e*4+2]+i[12+o]*t[e*4+3];return r},persp(i,t,r,e){let o=1/Math.tan(i/2),s=new Float32Array(16);return s[0]=o/t,s[5]=o,s[10]=(e+r)/(r-e),s[11]=-1,s[14]=2*e*r/(r-e),s},ortho(i,t,r,e,o,s){let a=new Float32Array(16);return a[0]=2/(t-i),a[5]=2/(e-r),a[10]=-2/(s-o),a[12]=-(t+i)/(t-i),a[13]=-(e+r)/(e-r),a[14]=-(s+o)/(s-o),a[15]=1,a},look(i,t,r){let e=i[0]-t[0],o=i[1]-t[1],s=i[2]-t[2],a=Math.hypot(e,o,s);e/=a,o/=a,s/=a;let l=r[1]*s-r[2]*o,u=r[2]*e-r[0]*s,p=r[0]*o-r[1]*e;a=Math.hypot(l,u,p)||1,l/=a,u/=a,p/=a;let g=o*p-s*u,m=s*l-e*p,v=e*u-o*l;return new Float32Array([l,g,e,0,u,m,o,0,p,v,s,0,-(l*i[0]+u*i[1]+p*i[2]),-(g*i[0]+m*i[1]+v*i[2]),-(e*i[0]+o*i[1]+s*i[2]),1])}};function ee(i,t,r,e,o,s){let a=i[0]*t+i[4]*r+i[8]*e+i[12],l=i[1]*t+i[5]*r+i[9]*e+i[13],u=i[3]*t+i[7]*r+i[11]*e+i[15];return u<=1e-6?null:[(a/u*.5+.5)*o,(.5-l/u*.5)*s,u]}var We=i=>[1,3,5].map(t=>parseInt(i.slice(t,t+2),16)/255);var Ge=["#d1d1d6","#E8F1FA","#A8CDEF","#4F9BDB","#0A63B8","#062A5C"];async function pe(i){let t;for(let r=0;r<3;r++)try{let e=await fetch(i,r?{cache:"reload"}:void 0);if(!e.ok)throw new Error(i+" "+e.status);return await e.arrayBuffer()}catch(e){t=e,console.warn("retry",i,e.message)}throw t}async function Xe(i){let t=new Uint8Array(await pe(i));if(t[0]===31&&t[1]===139){let r=new Blob([t]).stream().pipeThrough(new DecompressionStream("gzip"));t=new Uint8Array(await new Response(r).arrayBuffer())}return t}function $e(i){let r=new DataView(i.buffer,i.byteOffset,i.byteLength).getUint32(4,!0),e=JSON.parse(new TextDecoder().decode(i.subarray(8,8+r))),o=8+r;o+=(4-o%4)%4;let s=i.buffer.slice(i.byteOffset+o,i.byteOffset+i.byteLength),a={};for(let[p,[g,m,v]]of Object.entries(e.buffers))if(g==="u8")a[p]=new Uint8Array(s,m,v);else if(g==="u16")a[p]=new Uint16Array(s,m,v);else if(g==="u32")a[p]=new Uint32Array(s,m,v);else if(g==="i16d"){let x=new Int16Array(s,m,v),h=new Int16Array(v),R=0,d=0;for(let _=0;_<v;_+=2)R=R+x[_]<<16>>16,d=d+x[_+1]<<16>>16,h[_]=R,h[_+1]=d;a[p]=h}else if(g==="i16d1"){let x=new Int16Array(s,m,v),h=new Uint16Array(v),R=0;for(let d=0;d<v;d++)R+=x[d],h[d]=R;a[p]=h}e.geo=a;let l=new Uint8Array(a.ring_pos.length/2),u=0;return a.ring_len.forEach((p,g)=>{l.fill(a.ring_id[g],u,u+p),u+=p}),a.vert_id=l,e}function oe(i,t){let r=0;for(let e of i)t(r,e),r+=e}var St={int:i=>i==null?"No data":Math.round(i).toLocaleString("en-US"),usd:i=>i==null?"No data":"$"+Math.round(i).toLocaleString("en-US"),mi:i=>i==null?"No data":i.toFixed(1)+" mi"};function Ye(){async function t(o,s){let a=await createImageBitmap(new Blob([o],{type:"image/webp"}),{colorSpaceConversion:"none",premultiplyAlpha:"none"}),u=new OffscreenCanvas(s,s).getContext("2d",{willReadFrequently:!0});return u.drawImage(a,0,0),r(u.getImageData(0,0,s,s).data,s)}function r(o,s){let a=s*s,l=new Float32Array(a);for(let x=0;x<a;x++)l[x]=o[x*4]*256+o[x*4+1];let u=Math.round(s/64),p=new Float32Array(a),g=new Float32Array(a),m=2*u+1;for(let x=0;x<s;x++){let h=x*s,R=0;for(let d=-u;d<=u;d++)R+=l[h+Math.min(Math.max(d,0),s-1)];for(let d=0;d<s;d++)p[h+d]=R/m,R+=l[h+Math.min(d+u+1,s-1)]-l[h+Math.max(d-u,0)]}for(let x=0;x<s;x++){let h=0;for(let R=-u;R<=u;R++)h+=p[Math.min(Math.max(R,0),s-1)*s+x];for(let R=0;R<s;R++)g[R*s+x]=h/m,h+=p[Math.min(R+u+1,s-1)*s+x]-p[Math.max(R-u,0)*s+x]}let v=new Float32Array(a*2);for(let x=0;x<a;x++)v[x*2]=l[x],v[x*2+1]=l[x]-g[x];return{h:l,rg:v}}function e(o,s){let a=new Float32Array(s*s),l=43500/1609.344,u=o.map(m=>m.x),p=o.map(m=>m.y),g=u.length;for(let m=0;m<s;m++){let v=1-(m+.5)/s*2;for(let x=0;x<s;x++){let h=(x+.5)/s*2-1,R=1e9;for(let d=0;d<g;d++){let _=u[d]-h,H=p[d]-v,F=_*_+H*H;F<R&&(R=F)}a[m*s+x]=Math.sqrt(R)*l}}return a}return{dem:t,decode:r,dist:e}}var Ct=null,So=0,me=new Map;function ko(){if(Ct!==null)return Ct;try{if(typeof OffscreenCanvas>"u")throw new Error("no OffscreenCanvas");let i=`const W=(${Ye.toString()})();
onmessage=async(e)=>{const{id,op,args}=e.data;try{
 if(op==='dem'){const r=await W.dem(...args);postMessage({id,r},[r.h.buffer,r.rg.buffer]);}
 else{const r=W.dist(...args);postMessage({id,r},[r.buffer]);}
}catch(err){postMessage({id,err:String(err)});}};`;Ct=new Worker(URL.createObjectURL(new Blob([i],{type:"text/javascript"}))),Ct.onmessage=t=>{let r=me.get(t.data.id);me.delete(t.data.id),t.data.err?r.reject(new Error(t.data.err)):r.resolve(t.data.r)}}catch{Ct=!1}return Ct}function Ke(i,t,r=[]){let e=ko();return e?new Promise((o,s)=>{let a=++So;me.set(a,{resolve:o,reject:s}),e.postMessage({id:a,op:i,args:t},r)}):null}var qe=Ye();async function je(i,t){let r=await pe(i);try{let a=await Ke("dem",[r.slice(0),t],[]);if(a)return a}catch(a){console.warn("worker dem failed, using main thread",a.message)}let e=await createImageBitmap(new Blob([r],{type:"image/webp"}),{colorSpaceConversion:"none",premultiplyAlpha:"none"}),s=Object.assign(document.createElement("canvas"),{width:t,height:t}).getContext("2d",{willReadFrequently:!0});return s.drawImage(e,0,0),qe.decode(s.getImageData(0,0,t,t).data,t)}async function Ze(i,t){let r=i.map(e=>({x:e.x,y:e.y}));try{let e=await Ke("dist",[r,t]);if(e)return e}catch{}return qe.dist(r,t)}var Mo=1609.344,Qe=-.045,Do=.24,bt=`
uniform sampler2D uDem;      // r = metres above emin, g = local relief (for AO)
uniform sampler2D uTract;    // per tract: h(0..1), emax m, stagger, class
uniform float uZm;           // world z per metre (exaggeration / half side)
uniform float uRise, uHmax;
vec2 uvOf(vec2 p){ return vec2(0.5 + 0.5*p.x, 0.5 - 0.5*p.y); }
float groundZ(vec2 p){ return textureLod(uDem, uvOf(p), 0.).r * uZm; }
vec4 tractRow(float id){ return texelFetch(uTract, ivec2(int(id + .5), 0), 0); }
float riseOf(vec4 t){ float r = clamp((uRise - t.z*0.55)/0.45, 0., 1.); return r*r*(3. - 2.*r); }
float topZ(float id, vec2 p){
  vec4 t = tractRow(id); float r = riseOf(t);
  return mix(groundZ(p) + 0.0004, t.y*uZm + t.x*uHmax, r);
}
`,we=`
uniform highp sampler2DShadow uShadow; uniform mat4 uSunVP; uniform float uShadowTexel;
float shadowAt(vec3 w, float bias){
  vec4 s = uSunVP * vec4(w, 1.); vec3 c = s.xyz / s.w * 0.5 + 0.5;
  if (c.x < 0. || c.x > 1. || c.y < 0. || c.y > 1.) return 1.;
  float z = c.z - bias, a = 0.;
#ifdef HQ
  for (int i = -1; i <= 1; i++) for (int j = -1; j <= 1; j++) a += texture(uShadow, vec3(c.xy + vec2(i, j)*uShadowTexel, z));
  return a / 9.;
#else
  return texture(uShadow, vec3(c.xy, z));
#endif
}
`,Ee=`
uniform vec3 uSun; uniform float uLight;
vec3 shade(vec3 base, vec3 n, float sh, float ao){
  float d = max(dot(n, uSun), 0.) * sh;
  vec3 sky = mix(vec3(.60,.605,.615), vec3(.74,.745,.755), n.z*.5 + .5);
  return base * (sky*ao*(0.6 + 0.4*uLight) + vec3(1.,.99,.97)*.36*d*uLight);
}
`,ve=bt+`
in vec2 aPos; uniform mat4 uVP; out vec2 vP; out vec3 vW;
void main(){ vP = aPos; vW = vec3(aPos, groundZ(aPos)); gl_Position = uVP * vec4(vW, 1.); }`,xe=bt+we+Ee+`
in vec2 vP; in vec3 vW; out vec4 o;
uniform sampler2D uId, uDist, uColors; uniform vec4 uBreaks; uniform float uEmin, uDemTexel, uDrape, uSonar, uTime, uHover, uSel, uPick, uFocusR;
uniform vec4 uCand[10]; uniform int uNC; uniform vec3 uEye;
void main(){
  vec2 uv = uvOf(vP);
  vec2 idw = texture(uId, uv).rg;
  float id = floor(idw.r*255. + .5);
  if (id < .5) discard;
#ifdef PICK
  o = vec4(id/255., 0., 0., 1.); return;
#endif
#ifdef DEPTH
  o = vec4(0); return;
#endif
  float e = textureLod(uDem, uv, 0.).r + uEmin;
  float hl = textureLod(uDem, uv - vec2(uDemTexel, 0.), 0.).r, hr = textureLod(uDem, uv + vec2(uDemTexel, 0.), 0.).r;
  float hd = textureLod(uDem, uv + vec2(0., uDemTexel), 0.).r, hu = textureLod(uDem, uv - vec2(0., uDemTexel), 0.).r;
  float dx = 4.*uDemTexel;
  vec3 n = normalize(vec3((hl - hr)*uZm/dx, (hd - hu)*uZm/dx, 1.));
  float relief = textureLod(uDem, uv, 0.).g;
  float ao = clamp(1. + relief*0.012, .55, 1.15);
  vec3 plaster = vec3(.86,.86,.865);
  vec3 cls = texelFetch(uColors, ivec2(int(id), 0), 0).rgb;
  cls = mix(cls, vec3(1.), .45*clamp(uRise, 0., 1.));   // columns up: wash the drape toward white so they read first (as print map 3)
  vec3 base = mix(plaster, cls, uDrape*.94);
  // water
  if (idw.g > .5) base = mix(base, vec3(.72,.725,.74), .9);   // water is always neutral grey: on a blue ramp, blue water would read as a distance class
  // contour lines every 20 m, index every 100 m
  float c20 = abs(fract(e/20. + .5) - .5) / max(fwidth(e/20.), 1e-4);
  float c100 = abs(fract(e/100. + .5) - .5) / max(fwidth(e/100.), 1e-4);
  float cl = (1. - min(c20, 1.))*.07 + (1. - min(c100*.7, 1.))*.10;
  base *= 1. - cl*(1. - uDrape*.5);
  float sh = shadowAt(vW + n*0.0015, 0.0008);
  vec3 col = shade(base, n, sh, ao);
  if (idw.g > .5) { // specular glint on lakes
    vec3 v = normalize(uEye - vW); vec3 h = normalize(v + uSun);
    col += vec3(1.) * pow(max(dot(vec3(0,0,1), h), 0.), 90.) * .35 * uLight * sh;
  }
  float glow = 0.;
  vec3 gcol = vec3(0);
  // hover / selection tint
  if (abs(id - uHover) < .5) { col = mix(col, vec3(0.,.443,.808), .16); }
  if (abs(id - uSel) < .5) { col = mix(col, vec3(0.,.443,.808), .26); }
  // distance-from-store isolines at the class breaks
  if (uSonar > 0.) {
    float d = texture(uDist, uv).r;
    float fw = max(fwidth(d), 1e-4);
    float iso = 0.;
    for (int k = 0; k < 4; k++) if (uBreaks[k] > 0.) iso += 1. - min(abs(d - uBreaks[k])/(fw*1.3), 1.);
    col = mix(col, vec3(.016,.118,.259), clamp(iso*.6*uSonar, 0., 1.));
  }
  // candidate catchments: soft lightening inside, navy edge at the reach radius
  for (int i = 0; i < 10; i++) {
    if (i >= uNC) break;
    vec4 c = uCand[i];
    if (c.w <= 0.) continue;
    float dm = distance(vP, c.xy) * ${(43500/Mo).toFixed(4)};   // miles
    float R = c.z;
    float edge = 1. - min(abs(dm - R)/(fwidth(dm)*1.5), 1.);
    float disk = (1. - smoothstep(R*.85, R, dm)) * .10;
    col = mix(col, vec3(1.), disk*c.w);
    col = mix(col, vec3(.016,.118,.259), clamp(edge*.75*c.w, 0., 1.));
  }
  col += gcol;
  o = vec4(col, clamp(glow, 0., 1.));
}`,Je=bt+`
in vec2 aPos; in float aSide; in vec2 aN; uniform mat4 uVP; uniform float uBase;
out vec3 vW; out vec2 vN; out float vTop;
void main(){
  float top = groundZ(aPos);
  vW = vec3(aPos, mix(uBase, top, aSide)); vN = aN; vTop = top;
  gl_Position = uVP * vec4(vW, 1.);
}`,to=bt+Ee+`
in vec3 vW; in vec2 vN; in float vTop; out vec4 o; uniform vec3 uEye; uniform float uBase;
void main(){
#ifdef DEPTH
  o = vec4(0); return;
#endif
  vec3 n = normalize(vec3(vN, 0.));
  if (dot(n, uEye - vW) < 0.) n = -n;
  float k = (vW.z - uBase) / max(vTop - uBase, 1e-4);
  float strata = .5 + .5*sin(vW.z*900. + sin(vW.x*40. + vW.y*31.)*1.5);
  vec3 base = mix(vec3(.66,.665,.675), vec3(.78,.785,.795), strata*.5 + k*.4);
  base = mix(base, vec3(.86,.86,.865), smoothstep(.9, 1., k));   // cap
  o = vec4(shade(base, n, 1., .9) * (.8 + .2*k), 0.);
}`,Po=`in vec2 aPos; uniform mat4 uVP; uniform float uZ; out vec3 vW;
void main(){ vW = vec3(aPos, uZ); gl_Position = uVP * vec4(vW, 1.); }`,Io=we+`
in vec3 vW; out vec4 o; uniform vec3 uBg; uniform float uLight;
void main(){
  float r = length(vW.xy);
  vec2 g = abs(fract(vW.xy*4. + .5) - .5) / fwidth(vW.xy*4.);
  float grid = (1. - min(min(g.x, g.y), 1.)) * .05 * exp(-r*.35);
  float sh = mix(.82, 1., shadowAt(vW, 0.002));
  vec3 col = mix(uBg*sh, vec3(.80,.81,.83), grid*2.);
  o = vec4(col, 0.);
}`,be=bt+`
in vec2 aPos; in float aId; in float aSide; in vec2 aN; uniform mat4 uVP; uniform float uTop;
out vec3 vW; out vec3 vN; flat out float vId; out float vK; out float vF;
void main(){
  vec4 t = tractRow(aId);
  float r = riseOf(t);
  vId = aId; vF = 1.;
  if (t.x <= 0. || r <= 0.001) { gl_Position = vec4(2., 2., 2., 1.); return; }
  float zt = topZ(aId, aPos);
  float zb = groundZ(aPos) - 0.002;
  float z = uTop > .5 ? zt : mix(zb, zt, aSide);
  vK = uTop > .5 ? 1. : aSide;
  vW = vec3(aPos, z);
  vN = uTop > .5 ? vec3(0., 0., 1.) : vec3(aN, 0.);
  gl_Position = uVP * vec4(vW, 1.);
}`,Bt=bt+we+Ee+`
in vec3 vW; in vec3 vN; flat in float vId; in float vK; in float vF; out vec4 o;
uniform sampler2D uColors; uniform vec3 uEye; uniform float uHover, uSel, uTop;
void main(){
#ifdef PICK
  o = vec4(vId/255., 0., 0., 1.); return;
#endif
  vec4 tc = texelFetch(uColors, ivec2(int(vId + .5), 0), 0);
  // columns: alpha codes the flag style (1 firm, ~.67 uncertain = hatched, ~.33 not flagged = neutral)
  // receding columns: ordered-dither screen door down to ~30% coverage (reads as translucent, no sorting needed)
  if (vF < .995) {
    ivec2 q = ivec2(gl_FragCoord.xy) & 3;
    int bi = (q.x & 1)*8 + (q.y & 1)*4 + (q.x >> 1)*2 + (q.y >> 1);
    const float B[16] = float[16](0.,8.,2.,10.,12.,4.,14.,6.,3.,11.,1.,9.,15.,7.,13.,5.);
    if ((B[bi] + .5)/16. > mix(.25, 1., vF)) discard;
  }
#ifdef DEPTH
  o = vec4(0); return;
#endif
  vec3 n = normalize(vN);
  vec3 v = normalize(uEye - vW);
  if (dot(n, v) < 0.) n = -n;
  vec3 base = tc.rgb;
  if (uTop < -.5) {   // columns: navy = flagged, navy hatch on white = uncertain, light grey = not flagged
    bool unc = tc.a > .5 && tc.a < .9;
    base = tc.a > .5 ? vec3(.016,.118,.259) : vec3(.90,.905,.92);
    if (unc) base = fract(vW.z*110. + (vW.x + vW.y)*110.) < .45 ? vec3(.016,.118,.259) : vec3(.98);
  }
  float sh = shadowAt(vW + n*0.002, 0.0012);
  vec3 col = shade(base, n, sh, uTop > .5 ? 1. : mix(.55, 1., vK));
  if (uTop < -.5) col = max(col, base*.7);   // columns carry their own light: shaded walls never go muddy
  if (uTop < -.5 && n.z > .5 && tc.a > .9) col = mix(col, vec3(0.,.443,.808), .55);    // blue caps on flagged columns
  float rim = pow(1. - max(dot(n, v), 0.), 3.) * .25;
  col += vec3(1.) * rim * .5 * uLight;
  // while a candidate site is lit, columns it doesn't serve recede (slate, ~30% presence)
  col = mix(mix(col, vec3(.90,.905,.915), .8), col, vF);
  float glow = 0.;
  vec3 hi = uTop < -.5 ? vec3(0.,.443,.808) : vec3(1.);
  if (abs(vId - uHover) < .5) { col = mix(col, hi, .35); glow = .1; }
  if (abs(vId - uSel) < .5) { col = mix(col, hi, .5); glow = .25; }
  // light band sweeping up the walls (scanner)
  o = vec4(col, glow);
}`,ge=bt+`
in vec2 aLocal; in float aSide; in vec3 aNrm; in vec3 aInst; uniform mat4 uVP; uniform float uRad;
out vec3 vW; out vec3 vN; flat out float vId; out float vK; out float vF;
uniform sampler2D uColors; uniform float uFocus;
void main(){
  vec4 t = tractRow(aInst.z); float r = riseOf(t);
  vF = mix(1., texelFetch(uColors, ivec2(int(aInst.z + .5), 1), 0).r, uFocus);
  vId = aInst.z;
  if (t.x <= 0. || r <= 0.001) { gl_Position = vec4(2., 2., 2., 1.); return; }
  float g = groundZ(aInst.xy);
  float zt = g + max(t.x*uHmax*r, 0.003);
  vW = vec3(aInst.xy + aLocal*uRad, aSide > .5 ? zt : g - 0.004);
  vN = aNrm; vK = aSide;
  gl_Position = uVP * vec4(vW, 1.);
}`,No=bt+`
in vec2 aCorner; in vec3 aA; in vec3 aB; in float aId; in vec2 aT;
uniform mat4 uVP; uniform vec2 uRes; uniform float uWidth, uMode, uLift, uHover, uSel;
out float vT; out float vAlong; flat out float vId; out float vEdge;
vec3 place(vec3 p){
  if (uMode < .5) return vec3(p.xy, groundZ(p.xy) + uLift);
  if (uMode < 1.5) return vec3(p.xy, topZ(aId, p.xy) + uLift);
  return p;
}
void main(){
  vId = aId;
  if (uMode > .5 && uMode < 1.5) { vec4 t = tractRow(aId); if (t.x <= 0. || riseOf(t) < .001) { gl_Position = vec4(2.,2.,2.,1.); return; } }
  vec4 ca = uVP * vec4(place(aA), 1.), cb = uVP * vec4(place(aB), 1.);
  vec2 sa = ca.xy/ca.w*uRes, sb = cb.xy/cb.w*uRes;
  vec2 d = sb - sa; float L = length(d);
  d = L > 1e-5 ? d/L : vec2(1., 0.);
  vec2 nr = vec2(-d.y, d.x);
  float w = uWidth * ((abs(aId - uHover) < .5 || abs(aId - uSel) < .5) ? 2.6 : 1.);
  vec4 c = aCorner.x < .5 ? ca : cb;
  c.xy += nr * aCorner.y * w / uRes * c.w;
  c.z -= 0.0004 * c.w;
  vT = mix(aT.x, aT.y, aCorner.x); vEdge = aCorner.y;
  gl_Position = c;
}`,Uo=`
in float vT; flat in float vId; in float vEdge; out vec4 o;
uniform vec4 uColor; uniform vec3 uHiColor; uniform float uHover, uSel, uFlow, uTime, uGlow, uProg;
uniform float uCandOn[10]; uniform float uCandIdx;
void main(){
  float a = uColor.a;
  vec3 c = uColor.rgb;
  if (abs(vId - uHover) < .5 || abs(vId - uSel) < .5) { c = uHiColor; a = 1.; }
  if (uFlow > 0.) {               // arcs: fade in along the path, flowing dashes
    int ci = int(vId + .5);
    float on = 0.;
    for (int i = 0; i < 10; i++) if (i == ci) on = uCandOn[i];
    float head = on*1.25;
    if (vT > head) discard;
    float dash = smoothstep(.0, .5, fract(vT*7. - uTime*1.4));
    float tail = smoothstep(head - 1., head, vT);
    a *= (.35 + .65*dash) * (.4 + .6*tail) * on * (1. - abs(vEdge)*.6);
  }
  o = vec4(c*a, a);              // premultiplied
}`,Co=bt+`in vec2 aPos; uniform mat4 uVP; uniform float uSize; uniform sampler2D uId;
void main(){ if (texture(uId, uvOf(aPos)).r < .002) { gl_Position = vec4(2.,2.,2.,1.); gl_PointSize = 0.; return; }
  gl_Position = uVP * vec4(aPos, groundZ(aPos) + .001, 1.); gl_Position.z -= .001*gl_Position.w; gl_PointSize = uSize; }`,Bo=`out vec4 o; uniform float uAlpha;
void main(){ vec2 q = gl_PointCoord*2. - 1.; float r = length(q);
  float a = 1. - smoothstep(.85, 1., r);
  vec3 c = r < .58 ? vec3(.114,.114,.122) : vec3(1.);
  o = vec4(c*a*uAlpha, a*uAlpha); if (a*uAlpha < .01) discard; }`,eo=bt+`
in vec2 aCorner; in vec3 aBase; in float aIdx;
uniform mat4 uVP; uniform vec3 uEye; uniform float uKind, uH, uW; uniform float uCandOn[10];
out vec2 vQ; out float vOn; flat out float vIdx;
void main(){
  int ci = int(aIdx + .5); float on = 0.;
  for (int i = 0; i < 10; i++) if (i == ci) on = uCandOn[i];
  vOn = on; vIdx = aIdx; vQ = aCorner;
  vec3 b = vec3(aBase.xy, groundZ(aBase.xy));
  vec3 p;
  if (uKind < .5) {   // cylindrical billboard pillar
    vec3 v = uEye - b; vec3 r = normalize(vec3(-v.y, v.x, 0.) + 1e-6);
    p = b + r*aCorner.x*uW + vec3(0., 0., (aCorner.y*.5 + .5)*uH*on);
  } else {            // spherical flare facing the camera
    vec3 v = normalize(uEye - b); vec3 r = normalize(cross(vec3(0,0,1), v)); vec3 u = cross(v, r);
    p = b + (r*aCorner.x + u*aCorner.y)*uW*(.6 + .4*on);
  }
  gl_Position = uVP * vec4(p, 1.);
}`,oo=`
in vec2 vQ; in float vOn; flat in float vIdx; out vec4 o; uniform float uKind, uTime, uPick;
void main(){
#ifdef PICK
  if (vOn < .05) discard; o = vec4((200. + vIdx)/255., 0., 0., 1.); return;
#endif
  vec3 navy = vec3(.016,.118,.259), sun = vec3(1.,.761,.125);
  if (uKind < .5) {   // stem
    float y = vQ.y*.5 + .5, x = abs(vQ.x);
    float core = (1. - smoothstep(.04, .09, x)) * .9;   // grey hairline: a pointer, not a data column
    o = vec4(vec3(.431,.431,.451) * core * vOn, core * vOn);
  } else {           // base disk
    float r = length(vQ);
    float disk = 1. - smoothstep(.26, .32, r);
    float halo = exp(-r*r*5.) * .5 * (1. - disk);
    o = vec4((navy*disk + sun*halo) * vOn, (disk + halo) * vOn);
  }
}`,Lo="in vec2 aPos; in float aId; flat out float vId; void main(){ vId = aId; gl_Position = vec4(aPos.x, -aPos.y, 0., 1.); }",Oo="flat in float vId; out vec4 o; void main(){ o = vec4(vId/255., 1., 0., 1.); }",ne="out vec2 vUv; void main(){ vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2); vUv = p; gl_Position = vec4(p*2. - 1., 0., 1.); }",zo=`in vec2 vUv; out vec4 o; uniform vec3 uBg; uniform float uLight;
void main(){ o = vec4(mix(uBg, vec3(1.), smoothstep(.35, 1., vUv.y)), 0.); }`,Ho=`in vec2 vUv; out vec4 o; uniform sampler2D uTex; uniform vec2 uTexel; uniform float uFirst;
vec3 s(vec2 uv){ vec4 c = texture(uTex, uv); return uFirst > .5 ? c.rgb*c.a : c.rgb; }
void main(){ vec2 h = uTexel*.5;
  vec3 c = s(vUv)*4. + s(vUv - h) + s(vUv + h) + s(vUv + vec2(h.x, -h.y)) + s(vUv - vec2(h.x, -h.y));
  o = vec4(c/8., 1.); }`,Vo=`in vec2 vUv; out vec4 o; uniform sampler2D uTex; uniform vec2 uTexel;
void main(){ vec2 h = uTexel*.5; vec3 c =
  texture(uTex, vUv + vec2(-h.x*2., 0.)).rgb + texture(uTex, vUv + vec2(-h.x, h.y)).rgb*2. +
  texture(uTex, vUv + vec2(0., h.y*2.)).rgb + texture(uTex, vUv + vec2(h.x, h.y)).rgb*2. +
  texture(uTex, vUv + vec2(h.x*2., 0.)).rgb + texture(uTex, vUv + vec2(h.x, -h.y)).rgb*2. +
  texture(uTex, vUv + vec2(0., -h.y*2.)).rgb + texture(uTex, vUv + vec2(-h.x, -h.y)).rgb*2.;
  o = vec4(c/12., 1.); }`,Wo=`in vec2 vUv; out vec4 o; uniform sampler2D uScene, uBloom; uniform float uBloomK, uFade, uTime; uniform vec2 uRes;
void main(){
  vec3 c = texture(uScene, vUv).rgb + texture(uBloom, vUv).rgb * uBloomK;
  vec2 q = vUv - .5; c *= 1. - dot(q, q)*.08;                       // faint vignette
  c = c / (1. + max(c - 1., 0.));                                    // soft shoulder for blown highlights
  float n = fract(sin(dot(vUv*uRes + fract(uTime)*91., vec2(12.9898, 78.233)))*43758.5453);
  c += (n - .5) / 160.;                                              // grain / dither (kills gradient banding)
  o = vec4(mix(vec3(.961,.961,.969), c, uFade), 1.);
}`,no=[.961,.961,.969],ye=[.016,.118,.259],re=class{constructor(t,r,e){this.canvas=t,this.doc=r,this.opts=e;let o=t.getContext("webgl2",{antialias:!1,alpha:!1,depth:!1,stencil:!1,premultipliedAlpha:!1,powerPreference:"high-performance",preserveDrawingBuffer:!1,failIfMajorPerformanceCaveat:!e.force});if(!o)throw new Error("webgl2");let s=o.getExtension("WEBGL_debug_renderer_info"),a=s?String(o.getParameter(s.UNMASKED_RENDERER_WEBGL)):"";if(this.rendererName=a,!e.force&&/swiftshader|llvmpipe|softpipe|software|basic render/i.test(a))throw new Error("software renderer: "+a);this.gl=o,o.getExtension("KHR_parallel_shader_compile"),this.tier=e.tier;let l=this.tier==="high"?`#define HQ
`:"",u=(R,d,_,H)=>()=>Ve(o,R,d,l+(_||""),H||[]),p=["aPos"],g=["aPos","aSide","aN"],m=["aPos","aId","aSide","aN"],v=["aLocal","aSide","aNrm","aInst"],x=["aCorner","aA","aB","aId","aT"],h=["aCorner","aBase","aIdx"];this.defs={idmap:u(Lo,Oo,"",["aPos","aId"]),terrain:u(ve,xe,"",p),terrainDepth:u(ve,xe,"#define DEPTH",p),skirt:u(Je,to,"",g),skirtDepth:u(Je,to,"#define DEPTH",g),floor:u(Po,Io,"",p),line:u(No,Uo,"",x),bg:u(ne,zo),down:u(ne,Ho),up:u(ne,Vo),comp:u(ne,Wo),column:u(ge,Bt,"",v),columnDepth:u(ge,Bt,"#define DEPTH",v),point:u(Co,Bo,"",p),glow:u(eo,oo,"",h),terrainPick:u(ve,xe,"#define PICK",p),columnPick:u(ge,Bt,"#define PICK",v),glowPick:u(eo,oo,"#define PICK",h),prism:u(be,Bt,"",m),prismPick:u(be,Bt,"#define PICK",m),prismDepth:u(be,Bt,"#define DEPTH",m)},this.p=new Proxy({},{get:(R,d)=>R[d]||(R[d]=this.defs[d]())}),this.warm=new Set,this.emptyVao=o.createVertexArray(),this.state={light:1,sunAz:315,sunAlt:32,drape:0,sonar:0,rise:0,exag:1,roads:1,stores:0,arcs:0,cand:new Float32Array(10),focus:0,extrude:0,hover:-1,sel:-1,fade:1,bloom:0},this.colRad=.0105,this.E=4,this.shadowDirty=!0,this.scale=1,this.pick={pending:null,result:-1}}build(){let t=this.gl,r=this.doc.geo,e=this.doc,o=128;this.tractData=new Float32Array(o*4),this.colorData=new Uint8Array(o*4),this.tractTex=dt(t,o,1,t.RGBA32F,t.RGBA,t.FLOAT,null,t.NEAREST),this.colorTex=dt(t,o,2,t.RGBA8,t.RGBA,t.UNSIGNED_BYTE,null,t.NEAREST),this.focusData=new Uint8Array(o*4).fill(255),t.texSubImage2D(t.TEXTURE_2D,0,0,1,o,1,t.RGBA,t.UNSIGNED_BYTE,this.focusData),this.setTractValues();let s=X(t,r.ring_pos),a=X(t,r.vert_id),l=X(t,r.tri_idx,t.ELEMENT_ARRAY_BUFFER);this.nTri=r.tri_idx.length,this.topsVao=ft(t,[{buf:s,loc:0,size:2,type:t.SHORT,norm:!0},{buf:a,loc:1,size:1,type:t.UNSIGNED_BYTE}],l);let u=r.ring_pos,p=32767,g=[],m=[],v=0;oe(r.ring_len,(T,D)=>{for(let M=0;M<D;M++){let L=T+M,$=T+(M+1)%D,W=u[L*2]/p,Y=u[L*2+1]/p,z=u[$*2]/p,N=u[$*2+1]/p,U=N-Y,K=-(z-W),Z=Math.hypot(U,K)||1;U/=Z,K/=Z;let pt=r.vert_id[L];g.push(W,Y,pt,0,U,K,z,N,pt,0,U,K,W,Y,pt,1,U,K,z,N,pt,1,U,K),m.push(v,v+1,v+2,v+2,v+1,v+3),v+=4}});let x=X(t,new Float32Array(g));this.wallsVao=ft(t,[{buf:x,loc:0,size:2,stride:24,off:0},{buf:x,loc:1,size:1,stride:24,off:8},{buf:x,loc:2,size:1,stride:24,off:12},{buf:x,loc:3,size:2,stride:24,off:16}],X(t,new Uint32Array(m),t.ELEMENT_ARRAY_BUFFER)),this.nWall=m.length;let h=[];for(let T=0;T<6;T++){let D=T/6*Math.PI*2+Math.PI/6,M=(T+1)/6*Math.PI*2+Math.PI/6,L=(D+M)/2,$=Math.cos(D),W=Math.sin(D),Y=Math.cos(M),z=Math.sin(M),N=Math.cos(L),U=Math.sin(L);h.push($,W,0,N,U,0,Y,z,0,N,U,0,$,W,1,N,U,0,$,W,1,N,U,0,Y,z,0,N,U,0,Y,z,1,N,U,0),h.push(0,0,1,0,0,1,$,W,1,0,0,1,Y,z,1,0,0,1)}let R=X(t,new Float32Array(h)),d=e.tracts.filter(T=>T.h>0||T.h2>0).flatMap(T=>[T.cx,T.cy,T.id]);this.nCol=d.length/3,this.colVao=ft(t,[{buf:R,loc:0,size:2,stride:24,off:0},{buf:R,loc:1,size:1,stride:24,off:8},{buf:R,loc:2,size:3,stride:24,off:12},{buf:X(t,new Float32Array(d)),loc:3,size:3,div:1}]),this.nColVerts=h.length/6;let _=this.tier==="low"?192:this.tier==="mid"?288:400,H=new Float32Array((_+1)*(_+1)*2);for(let T=0,D=0;T<=_;T++)for(let M=0;M<=_;M++)H[D++]=M/_*2-1,H[D++]=T/_*2-1;let F=new Uint32Array(_*_*6);for(let T=0,D=0;T<_;T++)for(let M=0;M<_;M++){let L=T*(_+1)+M,$=L+1,W=L+_+1,Y=W+1;F[D++]=L,F[D++]=$,F[D++]=W,F[D++]=W,F[D++]=$,F[D++]=Y}this.gridN=_,this.gridIdx=F,this.gridIbo=X(t,F,t.ELEMENT_ARRAY_BUFFER),this.terrainVao=ft(t,[{buf:X(t,H),loc:0,size:2}],this.gridIbo),this.nGrid=F.length;let nt=[],ct=[],ht=0;oe(r.isl_len,(T,D)=>{let M=r.isl_pos;for(let L=0;L<D;L++){let $=T+L,W=T+(L+1)%D,Y=M[$*2]/p,z=M[$*2+1]/p,N=M[W*2]/p,U=M[W*2+1]/p,K=U-z,Z=-(N-Y),pt=Math.hypot(K,Z)||1;K/=pt,Z/=pt,nt.push(Y,z,0,K,Z,N,U,0,K,Z,Y,z,1,K,Z,N,U,1,K,Z),ct.push(ht,ht+1,ht+2,ht+2,ht+1,ht+3),ht+=4}});let Pt=X(t,new Float32Array(nt));this.skirtVao=ft(t,[{buf:Pt,loc:0,size:2,stride:20,off:0},{buf:Pt,loc:1,size:1,stride:20,off:8},{buf:Pt,loc:2,size:2,stride:20,off:12}],X(t,new Uint32Array(ct),t.ELEMENT_ARRAY_BUFFER)),this.nSkirt=ct.length,this.floorVao=ft(t,[{buf:X(t,new Float32Array([-8,-8,8,-8,-8,8,8,8])),loc:0,size:2}]),this.cornerBuf=X(t,new Float32Array([0,-1,1,-1,0,1,1,1]));let rt=(T,D,M,L)=>{let $=[];return oe(D,(W,Y)=>{if(L&&!L(W))return;let N=M!==null?Y:Y-1;for(let U=0;U<N;U++){let K=W+U,Z=W+(U+1)%Y;$.push(T[K*2]/p,T[K*2+1]/p,0,T[Z*2]/p,T[Z*2+1]/p,0,M?M(K):0,0,0)}}),new Float32Array($)};this.lines={tract:this.lineSet(rt(u,r.ring_len,T=>r.vert_id[T])),roads1:this.lineSet(rt(r.road_pos,r.road_len,null,(()=>{let T=new Set,D=0;return r.road_len.forEach((M,L)=>{r.road_cls[L]===1&&T.add(D),D+=M}),M=>T.has(M)})())),roads2:this.lineSet(rt(r.road_pos,r.road_len,null,(()=>{let T=new Set,D=0;return r.road_len.forEach((M,L)=>{r.road_cls[L]!==1&&T.add(D),D+=M}),M=>T.has(M)})())),county:this.lineSet(rt(r.cl_pos,r.cl_len,null)),edge:this.lineSet(rt(r.isl_pos,r.isl_len,()=>0))},this.storeVao=ft(t,[{buf:X(t,new Float32Array(e.stores.flatMap(T=>[T.x,T.y]))),loc:0,size:2}]),this.nStores=e.stores.length;let j=e.candidates.slice(0,10);this.nCand=j.length;let st=X(t,new Float32Array(j.flatMap((T,D)=>[T.x,T.y,0,D])));this.glowVao=ft(t,[{buf:this.cornerQuad(),loc:0,size:2},{buf:st,loc:1,size:3,stride:16,div:1},{buf:st,loc:2,size:1,stride:16,off:12,div:1}]),this.arcSet=null,this.fullscreen()}cornerQuad(){return this._cq||(this._cq=X(this.gl,new Float32Array([-1,-1,1,-1,-1,1,1,1])))}lineSet(t){let r=this.gl,e=X(r,t);return{vao:ft(r,[{buf:this.cornerBuf,loc:0,size:2},{buf:e,loc:1,size:3,stride:36,off:0,div:1},{buf:e,loc:2,size:3,stride:36,off:12,div:1},{buf:e,loc:3,size:1,stride:36,off:24,div:1},{buf:e,loc:4,size:2,stride:36,off:28,div:1}]),n:t.length/9,buf:e}}setTractValues(){let t=this.gl;for(let r of this.doc.tracts){let e=r.id*4;this.tractData[e]=r.h||0,this.tractData[e+1]=r.emax,this.tractData[e+2]=0,this.tractData[e+3]=r.cls;let o=We(Ge[r.cls]);this.colorData[e]=o[0]*255,this.colorData[e+1]=o[1]*255,this.colorData[e+2]=o[2]*255}this.setMetric(this.metric||1)}styleColumns(t){for(let e of this.doc.tracts){let o=t===2?e.veh_uncert?170:e.veh_flag?255:85:e.la_uncert?170:255;this.colorData[e.id*4+3]=o}let r=this.gl;r.bindTexture(r.TEXTURE_2D,this.colorTex),r.texSubImage2D(r.TEXTURE_2D,0,0,0,128,1,r.RGBA,r.UNSIGNED_BYTE,this.colorData)}uploadTract(){let t=this.gl;t.bindTexture(t.TEXTURE_2D,this.tractTex),t.texSubImage2D(t.TEXTURE_2D,0,0,0,128,1,t.RGBA,t.FLOAT,this.tractData),this.shadowDirty=!0}setMetric(t){this.metric=t;for(let r of this.doc.tracts)this.tractData[r.id*4]=(t===2?r.h2:r.h)||0;this.uploadTract(),this.styleColumns(t)}setFocus(t){if(this.focusData.fill(t?0:255),t)for(let e of t)this.focusData[e*4]=255;let r=this.gl;r.bindTexture(r.TEXTURE_2D,this.colorTex),r.texSubImage2D(r.TEXTURE_2D,0,0,1,128,1,r.RGBA,r.UNSIGNED_BYTE,this.focusData),this.shadowDirty=!0}setStagger(t,r){let e=0,o=this.doc.tracts.map(s=>{let a=Math.hypot(s.cx-t,s.cy-r);return e=Math.max(e,a),a});this.doc.tracts.forEach((s,a)=>{this.tractData[s.id*4+2]=o[a]/e}),this.uploadTract()}async loadDem(t,r){let e=this.gl,{h:o,rg:s}=await je(t,r),a=dt(e,r,r,e.RG16F,e.RG,e.FLOAT,s,e.LINEAR);this.demTex&&e.deleteTexture(this.demTex),this.demTex=a,this.demSize=r,this.heights=o,this.shadowDirty=!0}heightAt(t,r){let e=this.demSize,o=this.heights,s=(.5+.5*t)*e-.5,a=(.5-.5*r)*e-.5,l=Math.max(0,Math.min(e-2,Math.floor(s))),u=Math.max(0,Math.min(e-2,Math.floor(a))),p=Math.min(Math.max(s-l,0),1),g=Math.min(Math.max(a-u,0),1),m=o[u*e+l],v=o[u*e+l+1],x=o[(u+1)*e+l],h=o[(u+1)*e+l+1];return(m*(1-p)+v*p)*(1-g)+(x*(1-p)+h*p)*g}zm(){return this.E*this.state.exag/43500}groundZ(t,r){return this.heightAt(t,r)*this.zm()}buildIdMap(){let t=this.gl,r=this.doc.geo,e=this.tier==="low"?1024:2048;this.idTex=dt(t,e,e,t.RG8,t.RG,t.UNSIGNED_BYTE,null,t.NEAREST);let o=At(t,this.idTex);t.bindFramebuffer(t.FRAMEBUFFER,o),t.viewport(0,0,e,e),t.clearColor(0,0,0,0),t.clear(t.COLOR_BUFFER_BIT);let s=ot(t,this.p.idmap);t.disable(t.DEPTH_TEST),t.disable(t.BLEND),t.colorMask(!0,!1,!1,!1),t.bindVertexArray(this.topsVao),t.drawElements(t.TRIANGLES,this.nTri,t.UNSIGNED_SHORT,0);let a=ft(t,[{buf:X(t,r.lake_pos),loc:0,size:2,type:t.SHORT,norm:!0}],X(t,r.lake_idx,t.ELEMENT_ARRAY_BUFFER));t.colorMask(!1,!0,!1,!1),t.bindVertexArray(a),t.vertexAttrib1f(1,0),t.drawElements(t.TRIANGLES,r.lake_idx.length,t.UNSIGNED_SHORT,0),t.colorMask(!0,!0,!0,!0),t.bindVertexArray(null);let l=128,u=dt(t,l,l,t.RG8,t.RG,t.UNSIGNED_BYTE,null,t.NEAREST),p=At(t,u);t.bindFramebuffer(t.FRAMEBUFFER,p),t.viewport(0,0,l,l),t.clear(t.COLOR_BUFFER_BIT),t.colorMask(!0,!1,!1,!1),t.bindVertexArray(this.topsVao),t.drawElements(t.TRIANGLES,this.nTri,t.UNSIGNED_SHORT,0),t.colorMask(!0,!0,!0,!0);let g=new Uint8Array(l*l*4);t.readPixels(0,0,l,l,t.RGBA,t.UNSIGNED_BYTE,g),t.bindFramebuffer(t.FRAMEBUFFER,null),t.deleteFramebuffer(o),t.deleteFramebuffer(p),t.deleteTexture(u);let m=new Uint8Array(l*l);for(let d=0;d<l;d++)for(let _=0;_<l;_++)if(g[(d*l+_)*4])for(let H=-1;H<=1;H++)for(let F=-1;F<=1;F++){let nt=_+F,ct=d+H;nt>=0&&ct>=0&&nt<l&&ct<l&&(m[ct*l+nt]=1)}let v=this.gridN,x=this.gridIdx,h=new Uint32Array(x.length),R=0;for(let d=0;d<v;d++){let _=Math.floor((1-((d+.5)/v*2-1))*.5*l)*l;for(let H=0;H<v;H++){if(!m[_+Math.floor((H+.5)/v*l)])continue;let F=(d*v+H)*6;for(let nt=0;nt<6;nt++)h[R++]=x[F+nt]}}t.bindVertexArray(this.terrainVao),t.bindBuffer(t.ELEMENT_ARRAY_BUFFER,this.gridIbo),t.bufferData(t.ELEMENT_ARRAY_BUFFER,h.subarray(0,R),t.STATIC_DRAW),t.bindVertexArray(null),this.nGrid=R,this.gridIdx=null}async buildDistField(){let r=await Ze(this.doc.stores,256);this.distTex=dt(this.gl,256,256,this.gl.R16F,this.gl.RED,this.gl.FLOAT,r,this.gl.LINEAR)}async ready(t=400){let r=this.gl,e=r.getExtension("KHR_parallel_shader_compile"),o=()=>new Promise(a=>window.scheduler&&scheduler.yield?scheduler.yield().then(a):setTimeout(a,0)),s=["idmap","terrain","skirt","floor","bg","line","comp"];for(let a of s)this.p[a],await o();if(e){let a=performance.now();for(;performance.now()-a<t&&!s.every(l=>r.getProgramParameter(this.p[l],e.COMPLETION_STATUS_KHR));)await new Promise(l=>requestAnimationFrame(l))}for(let a of s)this.warmOne(a),await o()}warmOne(t){let r=this.p[t];r._check&&r._check(),this.warm.add(t)}async warmRest(t){let r=["terrainDepth","skirtDepth","point","glow","column","columnDepth","terrainPick","columnPick","glowPick","prism","prismDepth","prismPick","down","up"],e=()=>new Promise(o=>window.requestIdleCallback?requestIdleCallback(o,{timeout:120}):setTimeout(o,16));for(let o of r)this.warm.has(o)||(await e(),this.warmOne(o),(o==="skirtDepth"||o==="columnDepth"||o==="prismDepth")&&(this.shadowDirty=!0),t&&t(o))}setArcs(t){let r=[];for(let e of t){let o=this.groundZ(e.x0,e.y0),s=this.groundZ(e.x1,e.y1),a=Math.hypot(e.x1-e.x0,e.y1-e.y0),l=.04+a*.45,u=28,p=e.x0,g=e.y0,m=o;for(let v=1;v<=u;v++){let x=v/u,h=e.x0+(e.x1-e.x0)*x,R=e.y0+(e.y1-e.y0)*x,d=o+(s-o)*x+4*l*x*(1-x);r.push(p,g,m,h,R,d,e.cand,(v-1)/u,x),p=h,g=R,m=d}}this.arcSet&&this.gl.deleteVertexArray(this.arcSet.vao),this.arcSet=r.length?this.lineSet(new Float32Array(r)):null}fullscreen(){let t=this.gl;this.msaa=this.tier==="high"?Math.min(4,t.getParameter(t.MAX_SAMPLES)):0,this.shadowSize=this.tier==="low"?1024:2048,this.shadowTex=dt(t,this.shadowSize,this.shadowSize,t.DEPTH_COMPONENT24,t.DEPTH_COMPONENT,t.UNSIGNED_INT,null,t.LINEAR),t.texParameteri(t.TEXTURE_2D,t.TEXTURE_COMPARE_MODE,t.COMPARE_REF_TO_TEXTURE),t.texParameteri(t.TEXTURE_2D,t.TEXTURE_COMPARE_FUNC,t.LEQUAL),this.shadowFbo=At(t,null,this.shadowTex),this.pickTex=dt(t,1,1,t.RGBA8,t.RGBA,t.UNSIGNED_BYTE,null,t.NEAREST);let r=t.createRenderbuffer();t.bindRenderbuffer(t.RENDERBUFFER,r),t.renderbufferStorage(t.RENDERBUFFER,t.DEPTH_COMPONENT24,1,1),this.pickFbo=At(t,this.pickTex,r),this.pbo=t.createBuffer(),t.bindBuffer(t.PIXEL_PACK_BUFFER,this.pbo),t.bufferData(t.PIXEL_PACK_BUFFER,4,t.STREAM_READ),t.bindBuffer(t.PIXEL_PACK_BUFFER,null),this.W=0,this.H=0}resize(t,r){let e=this.gl;if(t===this.W&&r===this.H)return;this.W=t,this.H=r;let o=(u,p)=>{this[u]&&p.call(e,this[u])};o("sceneTex",e.deleteTexture),o("sceneFbo",e.deleteFramebuffer),o("msFbo",e.deleteFramebuffer),o("msColor",e.deleteRenderbuffer),o("depthRb",e.deleteRenderbuffer),this.sceneTex=dt(e,t,r,e.RGBA8,e.RGBA,e.UNSIGNED_BYTE,null,e.LINEAR),this.depthRb=e.createRenderbuffer(),e.bindRenderbuffer(e.RENDERBUFFER,this.depthRb),this.msaa?(e.renderbufferStorageMultisample(e.RENDERBUFFER,this.msaa,e.DEPTH_COMPONENT24,t,r),this.msColor=e.createRenderbuffer(),e.bindRenderbuffer(e.RENDERBUFFER,this.msColor),e.renderbufferStorageMultisample(e.RENDERBUFFER,this.msaa,e.RGBA8,t,r),this.msFbo=e.createFramebuffer(),e.bindFramebuffer(e.FRAMEBUFFER,this.msFbo),e.framebufferRenderbuffer(e.FRAMEBUFFER,e.COLOR_ATTACHMENT0,e.RENDERBUFFER,this.msColor),e.framebufferRenderbuffer(e.FRAMEBUFFER,e.DEPTH_ATTACHMENT,e.RENDERBUFFER,this.depthRb),this.sceneFbo=At(e,this.sceneTex)):(e.renderbufferStorage(e.RENDERBUFFER,e.DEPTH_COMPONENT24,t,r),this.sceneFbo=At(e,this.sceneTex,this.depthRb)),(this.bloomTex||[]).forEach(u=>e.deleteTexture(u)),(this.bloomFbo||[]).forEach(u=>e.deleteFramebuffer(u)),this.bloomTex=[],this.bloomFbo=[],this.bloomSz=[];let s=t,a=r,l=this.tier==="low"?3:5;for(let u=0;u<l;u++){s=Math.max(1,s>>1),a=Math.max(1,a>>1);let p=dt(e,s,a,e.RGBA8,e.RGBA,e.UNSIGNED_BYTE,null,e.LINEAR);this.bloomTex.push(p),this.bloomFbo.push(At(e,p)),this.bloomSz.push([s,a])}}sunDir(){let t=this.state,r=t.sunAz*Math.PI/180,e=t.sunAlt*Math.PI/180;return[Math.sin(r)*Math.cos(e),Math.cos(r)*Math.cos(e),Math.sin(e)]}sunVP(){let t=this.sunDir(),r=[0,0,.05],e=[r[0]+t[0]*3,r[1]+t[1]*3,r[2]+t[2]*3],o=Xt.look(e,r,Math.abs(t[2])>.99?[0,1,0]:[0,0,1]);return Xt.mul(Xt.ortho(-1.45,1.45,-1.45,1.45,.5,6),o)}bindCommon(t,r,e){let o=this.gl,s=this.state;o.activeTexture(o.TEXTURE0),o.bindTexture(o.TEXTURE_2D,this.demTex),o.uniform1i(t.uDem,0),o.activeTexture(o.TEXTURE1),o.bindTexture(o.TEXTURE_2D,this.tractTex),o.uniform1i(t.uTract,1),o.activeTexture(o.TEXTURE2),o.bindTexture(o.TEXTURE_2D,this.shadowTex),o.uniform1i(t.uShadow,2),o.activeTexture(o.TEXTURE3),o.bindTexture(o.TEXTURE_2D,this.colorTex),o.uniform1i(t.uColors,3),o.activeTexture(o.TEXTURE4),o.bindTexture(o.TEXTURE_2D,this.idTex),o.uniform1i(t.uId,4),o.activeTexture(o.TEXTURE5),o.bindTexture(o.TEXTURE_2D,this.distTex||this.distTex0||(this.distTex0=dt(o,1,1,o.R16F,o.RED,o.FLOAT,new Float32Array([99]),o.NEAREST))),o.uniform1i(t.uDist,5),o.uniform1f(t.uZm,this.zm()),o.uniform1f(t.uRise,s.rise),o.uniform1f(t.uHmax,Do*Math.max(s.exag,.02)),o.uniformMatrix4fv(t.uVP,!1,r),e&&o.uniform3fv(t.uEye,e),o.uniformMatrix4fv(t.uSunVP,!1,this.sunMat),o.uniform1f(t.uShadowTexel,1/this.shadowSize),o.uniform3fv(t.uSun,this.sunDir()),o.uniform1f(t.uLight,s.light),o.uniform1f(t.uHover,s.hover),o.uniform1f(t.uSel,s.sel),o.uniform1f(t.uTime,this.time),o.uniform1f(t.uBase,Qe)}drawVolumes(t,r,e){let o=this.gl,s=this.state;if(s.rise<=0||!this.warm.has((s.extrude>.5?"prism":"column")+e))return;let a;s.extrude>.5?(a=ot(o,this.p["prism"+e]),this.bindCommon(a,t,r),e==="Depth"&&(o.activeTexture(o.TEXTURE2),o.bindTexture(o.TEXTURE_2D,null)),o.uniform1f(a.uTop,0),o.bindVertexArray(this.wallsVao),o.drawElements(o.TRIANGLES,this.nWall,o.UNSIGNED_INT,0),o.uniform1f(a.uTop,1),o.bindVertexArray(this.topsVao),o.vertexAttrib1f(2,1),o.vertexAttrib2f(3,0,0),o.drawElements(o.TRIANGLES,this.nTri,o.UNSIGNED_SHORT,0)):this.nCol&&(a=ot(o,this.p["column"+e]),this.bindCommon(a,t,r),e==="Depth"&&(o.activeTexture(o.TEXTURE2),o.bindTexture(o.TEXTURE_2D,null)),o.uniform1f(a.uTop,-1),o.uniform1f(a.uRad,this.colRad),o.uniform1f(a.uFocus,s.focus),o.bindVertexArray(this.colVao),o.drawArraysInstanced(o.TRIANGLES,0,this.nColVerts,this.nCol))}drawShadow(){let t=this.gl;if(this.sunMat=this.sunVP(),t.bindFramebuffer(t.FRAMEBUFFER,this.shadowFbo),t.viewport(0,0,this.shadowSize,this.shadowSize),t.enable(t.DEPTH_TEST),t.depthMask(!0),t.disable(t.BLEND),t.clear(t.DEPTH_BUFFER_BIT),!this.warm.has("terrainDepth")||!this.warm.has("skirtDepth")){this.shadowDirty=!1;return}let r=ot(t,this.p.terrainDepth);this.bindCommon(r,this.sunMat),t.activeTexture(t.TEXTURE2),t.bindTexture(t.TEXTURE_2D,null),t.bindVertexArray(this.terrainVao),t.drawElements(t.TRIANGLES,this.nGrid,t.UNSIGNED_INT,0),r=ot(t,this.p.skirtDepth),this.bindCommon(r,this.sunMat),t.activeTexture(t.TEXTURE2),t.bindTexture(t.TEXTURE_2D,null),t.bindVertexArray(this.skirtVao),t.drawElements(t.TRIANGLES,this.nSkirt,t.UNSIGNED_INT,0),this.drawVolumes(this.sunMat,null,"Depth"),this.shadowDirty=!1}drawLines(t,r,e,o,s={}){if(!t||!t.n)return;let a=this.gl,l=ot(a,this.p.line);this.bindCommon(l,this.vp,this.eye),a.uniform2f(l.uRes,this.W/2,this.H/2),a.uniform1f(l.uMode,r),a.uniform1f(l.uLift,s.lift??6e-4),a.uniform1f(l.uWidth,o*this.pxScale),a.uniform4fv(l.uColor,e),a.uniform3fv(l.uHiColor,s.hi||[1,1,1]),a.uniform1f(l.uFlow,s.flow?1:0),a.uniform1f(l.uGlow,s.glow||0),a.uniform1fv(l.uCandOn,this.state.cand),s.hover||(a.uniform1f(l.uHover,-1),a.uniform1f(l.uSel,-1)),a.bindVertexArray(t.vao),a.drawArraysInstanced(a.TRIANGLE_STRIP,0,4,t.n)}drawSolids(t,r,e){let o=this.gl,s=this.state,a;if(o.enable(o.DEPTH_TEST),o.depthMask(!0),o.disable(o.BLEND),a=ot(o,e?this.p.terrainPick:this.p.terrain),this.bindCommon(a,t,r),!e){o.uniform1f(a.uDemTexel,1/this.demSize),o.uniform1f(a.uEmin,this.doc.meta.emin);let l=(this.doc.meta.breaks||[1,2,5,10]).concat([0,0,0,0]).slice(0,4);o.uniform4fv(a.uBreaks,l),o.uniform1f(a.uDrape,s.drape),o.uniform1f(a.uSonar,s.sonar),o.uniform4fv(a.uCand,this.candUniform),o.uniform1i(a.uNC,this.nCand)}o.bindVertexArray(this.terrainVao),o.drawElements(o.TRIANGLES,this.nGrid,o.UNSIGNED_INT,0),this.drawVolumes(t,r,e?"Pick":""),e||(a=ot(o,this.p.skirt),this.bindCommon(a,t,r),o.bindVertexArray(this.skirtVao),o.drawElements(o.TRIANGLES,this.nSkirt,o.UNSIGNED_INT,0))}render(t,r){let e=this.gl,o=this.state;this.time=r;let s=this.W,a=this.H;this.vp=t.vp,this.eye=t.eye,this.pxScale=this.pixelRatio*this.scale,this.candUniform=this.candUniform||new Float32Array(40),this.doc.candidates.slice(0,10).forEach((g,m)=>{this.candUniform.set([g.x,g.y,g.radius_mi||2,o.cand[m]],m*4)}),(this.shadowDirty||!this.sunMat)&&this.drawShadow(),e.bindFramebuffer(e.FRAMEBUFFER,this.msaa?this.msFbo:this.sceneFbo),e.viewport(0,0,s,a),e.clearColor(0,0,0,0),e.clearDepth(1),e.depthMask(!0),e.clear(e.COLOR_BUFFER_BIT|e.DEPTH_BUFFER_BIT),e.disable(e.DEPTH_TEST);let l=ot(e,this.p.bg);e.uniform3fv(l.uBg,no),e.uniform1f(l.uLight,o.light),e.bindVertexArray(this.emptyVao),e.drawArrays(e.TRIANGLES,0,3),e.enable(e.DEPTH_TEST),l=ot(e,this.p.floor),this.bindCommon(l,this.vp,this.eye),e.uniform1f(l.uZ,Qe-.002),e.uniform3fv(l.uBg,no),e.bindVertexArray(this.floorVao),e.drawArrays(e.TRIANGLE_STRIP,0,4),this.drawSolids(this.vp,this.eye,!1),e.enable(e.BLEND),e.depthMask(!1),e.blendFuncSeparate(e.ONE,e.ONE_MINUS_SRC_ALPHA,e.ZERO,e.ONE);let u=this.lines;o.roads>0&&(this.drawLines(u.roads2,0,[.68,.68,.7,.5*o.roads],1.1),this.drawLines(u.roads1,0,[.56,.56,.58,.85*o.roads],2)),this.drawLines(u.tract,0,[1,1,1,.35+.4*o.drape],.9,{hover:!0,hi:ye}),this.drawLines(u.county,0,[.43,.43,.45,.9],2.2),o.rise>0&&o.extrude>.5&&this.drawLines(u.tract,1,[1,1,1,.9*Math.min(1,o.rise*2)],1,{hover:!0,hi:ye,lift:3e-4}),o.stores>0&&this.warm.has("point")&&(l=ot(e,this.p.point),this.bindCommon(l,this.vp,this.eye),e.uniform1f(l.uSize,7*this.pxScale),e.uniform1f(l.uAlpha,o.stores),e.bindVertexArray(this.storeVao),e.drawArrays(e.POINTS,0,this.nStores)),this.arcSet&&o.arcs>0&&this.drawLines(this.arcSet,2,[...ye,.95*o.arcs],2.6,{flow:!0}),this.nCand&&this.warm.has("glow")&&(l=ot(e,this.p.glow),this.bindCommon(l,this.vp,this.eye),e.uniform1fv(l.uCandOn,o.cand),e.bindVertexArray(this.glowVao),e.uniform1f(l.uKind,0),e.uniform1f(l.uH,.165),e.uniform1f(l.uW,.012),e.drawArraysInstanced(e.TRIANGLE_STRIP,0,4,this.nCand),e.uniform1f(l.uKind,1),e.uniform1f(l.uW,.022),e.drawArraysInstanced(e.TRIANGLE_STRIP,0,4,this.nCand)),e.disable(e.BLEND),e.depthMask(!0),this.msaa&&(e.bindFramebuffer(e.READ_FRAMEBUFFER,this.msFbo),e.bindFramebuffer(e.DRAW_FRAMEBUFFER,this.sceneFbo),e.blitFramebuffer(0,0,s,a,0,0,s,a,e.COLOR_BUFFER_BIT,e.NEAREST)),e.disable(e.DEPTH_TEST),e.bindVertexArray(this.emptyVao);let p=this.bloomTex.length;if(o.bloom>0&&this.warm.has("up")){l=ot(e,this.p.down);let g=this.sceneTex,m=s,v=a;for(let x=0;x<p;x++)e.bindFramebuffer(e.FRAMEBUFFER,this.bloomFbo[x]),e.viewport(0,0,this.bloomSz[x][0],this.bloomSz[x][1]),e.activeTexture(e.TEXTURE0),e.bindTexture(e.TEXTURE_2D,g),e.uniform1i(l.uTex,0),e.uniform2f(l.uTexel,1/m,1/v),e.uniform1f(l.uFirst,x===0?1:0),e.drawArrays(e.TRIANGLES,0,3),g=this.bloomTex[x],[m,v]=this.bloomSz[x];l=ot(e,this.p.up),e.enable(e.BLEND),e.blendFunc(e.ONE,e.ONE);for(let x=p-1;x>0;x--)e.bindFramebuffer(e.FRAMEBUFFER,this.bloomFbo[x-1]),e.viewport(0,0,this.bloomSz[x-1][0],this.bloomSz[x-1][1]),e.bindTexture(e.TEXTURE_2D,this.bloomTex[x]),e.uniform1i(l.uTex,0),e.uniform2f(l.uTexel,1/this.bloomSz[x][0],1/this.bloomSz[x][1]),e.drawArrays(e.TRIANGLES,0,3);e.disable(e.BLEND)}e.bindFramebuffer(e.FRAMEBUFFER,null),e.viewport(0,0,this.canvas.width,this.canvas.height),l=ot(e,this.p.comp),e.activeTexture(e.TEXTURE0),e.bindTexture(e.TEXTURE_2D,this.sceneTex),e.uniform1i(l.uScene,0),e.activeTexture(e.TEXTURE1),e.bindTexture(e.TEXTURE_2D,this.bloomTex[0]),e.uniform1i(l.uBloom,1),e.uniform1f(l.uBloomK,o.bloom>0?.85*o.bloom:0),e.uniform1f(l.uFade,o.fade),e.uniform1f(l.uTime,r),e.uniform2f(l.uRes,s,a),e.drawArrays(e.TRIANGLES,0,3),this.resolvePick()}requestPick(t,r,e){if(this.pick.fence||!this.warm.has("terrainPick")||!this.warm.has("glowPick"))return!1;let o=this.gl,s=this.canvas.clientWidth,a=this.canvas.clientHeight,l=t/s*2-1,u=1-r/a*2,p=s,g=a,m=new Float32Array([p,0,0,0,0,g,0,0,0,0,1,0,-l*p,-u*g,0,1]),v=Xt.mul(m,e.vp);if(o.bindFramebuffer(o.FRAMEBUFFER,this.pickFbo),o.viewport(0,0,1,1),o.clearColor(0,0,0,0),o.clear(o.COLOR_BUFFER_BIT|o.DEPTH_BUFFER_BIT),this.drawSolids(v,e.eye,!0),this.nCand){let x=ot(o,this.p.glowPick);this.bindCommon(x,v,e.eye),o.uniform1fv(x.uCandOn,this.state.cand),o.bindVertexArray(this.glowVao),o.uniform1f(x.uKind,0),o.uniform1f(x.uH,.165),o.uniform1f(x.uW,.02),o.drawArraysInstanced(o.TRIANGLE_STRIP,0,4,this.nCand)}return o.bindBuffer(o.PIXEL_PACK_BUFFER,this.pbo),o.readPixels(0,0,1,1,o.RGBA,o.UNSIGNED_BYTE,0),o.bindBuffer(o.PIXEL_PACK_BUFFER,null),o.bindFramebuffer(o.FRAMEBUFFER,null),this.pick.fence=o.fenceSync(o.SYNC_GPU_COMMANDS_COMPLETE,0),o.flush(),!0}resolvePick(){let t=this.gl,r=this.pick.fence;if(!r||t.clientWaitSync(r,0,0)===t.TIMEOUT_EXPIRED)return;t.deleteSync(r),this.pick.fence=null;let o=new Uint8Array(4);t.bindBuffer(t.PIXEL_PACK_BUFFER,this.pbo),t.getBufferSubData(t.PIXEL_PACK_BUFFER,0,o),t.bindBuffer(t.PIXEL_PACK_BUFFER,null),this.pick.result=o[3]?o[0]:0,this.onPick&&this.onPick(this.pick.result)}};var ro=`/* 3D view chrome, scoped to .n3d (house style v2.1, MAP_STYLE.md \xA70 \xA75 \xA76 \xA710).
   Layout with the page shell: the 2D|3D switch is top centre, the shared panel on the left (a bottom
   sheet under 1000 px, whose collapsed height the page sets as --peek), the legend bottom right, the
   credit line at bottom:0. Ours: the options row top right; the tour card under it (desktop) or above
   the sheet (phones); the first-visit hint bottom centre. */
.n3d{--n-navy:var(--navy,#041E42);--n-blue:var(--blue,#0071CE);--n-sun:var(--sun,#FFC220);--n-muted:#6E6E73;--n-hair:var(--hair,rgba(0,0,0,.10));
  --n-glass:rgba(255,255,255,.72);--n-shadow:0 1px 2px rgba(4,30,66,.06),0 8px 28px rgba(4,30,66,.12);--n-ease:var(--ease,cubic-bezier(.25,.1,.25,1));
  --n-peek:var(--peek,0px);
  position:absolute;inset:0;overflow:hidden;background:linear-gradient(#fff,#F5F5F7 60%);color:var(--n-navy);
  font:15px/1.5 -apple-system,BlinkMacSystemFont,"SF Pro Text","Segoe UI Variable Text","Segoe UI",system-ui,sans-serif;-webkit-font-smoothing:antialiased}
.n3d *{box-sizing:border-box}
.n3d [hidden]{display:none!important}
.n3d button{font:inherit;color:inherit}
.n3d .mono{font-variant-numeric:tabular-nums}
.n3d .muted{color:var(--n-muted)}
.n3d :focus-visible{outline:2px solid var(--n-blue);outline-offset:2px}
.n3d [data-k=gl]{position:absolute;inset:0;width:100%;height:100%;display:block;touch-action:none;outline:none}
.n3d [data-k=gl]:focus-visible{box-shadow:inset 0 0 0 2px var(--n-blue);outline:0}
/* frosted panels and chips */
.n3d .p{position:absolute;background:var(--n-glass);-webkit-backdrop-filter:saturate(180%) blur(20px);backdrop-filter:saturate(180%) blur(20px);border:1px solid rgba(0,0,0,.08);border-radius:14px;box-shadow:var(--n-shadow);color:var(--n-navy);z-index:6}
@supports not ((backdrop-filter:blur(1px)) or (-webkit-backdrop-filter:blur(1px))){.n3d .p,.n3d .c{background:rgba(255,255,255,.96)!important}}
.n3d .p:not([data-k=tip]){animation:n3drise .25s var(--n-ease)}
@keyframes n3drise{from{opacity:0;transform:translateY(4px)}}
.n3d .c{min-height:36px;background:var(--n-glass);-webkit-backdrop-filter:saturate(180%) blur(20px);backdrop-filter:saturate(180%) blur(20px);border:1px solid rgba(0,0,0,.10);border-radius:980px;padding:6px 13px;cursor:pointer;font-size:13.5px;color:var(--n-navy);box-shadow:0 1px 2px rgba(4,30,66,.06);transition:background .2s var(--n-ease),border-color .2s var(--n-ease)}
.n3d .c:hover{background:#fff;border-color:rgba(0,0,0,.18)}.n3d .c:disabled{opacity:.4;cursor:default}
.n3d .c[aria-pressed=true],.n3d .c[aria-expanded=true]{background:var(--n-navy);color:#fff;border-color:var(--n-navy)}
.n3d .c.pri{background:var(--n-blue);color:#fff;border-color:var(--n-blue);font-weight:600}
.n3d .c.ic{width:44px;height:44px;padding:0;font-size:18px;font-weight:600;line-height:1}
.n3d .x{width:28px;height:28px;margin:-4px -6px -4px 2px;border:0;border-radius:50%;background:rgba(4,30,66,.06);color:var(--n-navy);font-size:18px;line-height:28px;padding:0;cursor:pointer;flex:none}
.n3d .x:hover{background:rgba(4,30,66,.12)}
.n3d .n3d-row{display:flex;gap:8px;align-items:center}
/* 3D options: a pill row top right, level with the centred switch */
.n3d [data-k=tools]{position:absolute;right:16px;top:16px;display:flex;gap:8px;z-index:6}
.n3d [data-k=more]{display:none}
/* the tour card sits under the options row, clear of the panel (left) and legend (bottom right) */
.n3d [data-k=story]{right:16px;top:64px;width:min(360px,calc(100% - 32px));padding:14px 16px 12px}
.n3d [data-k=stepnum]{font-size:12px;color:var(--n-muted);font-variant-numeric:tabular-nums}
.n3d [data-k=steptitle]{font:600 18px/1.2 -apple-system,BlinkMacSystemFont,"SF Pro Display","Segoe UI Variable Display","Segoe UI",system-ui,sans-serif;letter-spacing:-.01em;margin:4px 0 6px}
.n3d [data-k=stepbody]{margin:0 0 10px;font-size:14px;max-height:16em;overflow-y:auto;overscroll-behavior:contain}
.n3d [data-k=dots]{display:flex;gap:6px;margin-left:auto}
.n3d [data-k=dots] button{width:8px;height:8px;border-radius:50%;border:0;padding:0;background:rgba(4,30,66,.18);cursor:pointer}
.n3d [data-k=dots] button[aria-current=step]{background:var(--n-blue)}
.n3d [data-k=story] .c{font-size:13px;padding:5px 12px;min-height:32px}
.n3d [data-k=next]{margin-left:auto}
/* first-visit hint */
.n3d [data-k=hint]{left:50%;bottom:calc(var(--n-peek) + 36px);transform:translateX(-50%);padding:8px 14px;border-radius:980px;font-size:13px;white-space:nowrap;max-width:calc(100% - 16px);overflow:hidden;text-overflow:ellipsis;pointer-events:none;background:var(--n-navy)!important;color:#fff;border-color:var(--n-navy)}
/* labels */
.n3d [data-k=labels]{position:absolute;inset:0;pointer-events:none;overflow:hidden;z-index:4}
.n3d [data-k=labels]>*{position:absolute;left:0;top:0;will-change:transform;opacity:0}
.n3d .city{font-weight:600;font-size:12px;color:var(--n-navy);background:rgba(255,255,255,.72);-webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px);padding:1px 7px;border-radius:980px;box-shadow:0 1px 2px rgba(4,30,66,.10);white-space:nowrap}
.n3d .pin{pointer-events:auto;width:26px;height:26px;border-radius:50%;background:var(--n-sun);border:2px solid var(--n-navy);box-shadow:0 0 0 1.5px #fff;color:var(--n-navy);font-weight:700;font-size:12px;line-height:22px;font-variant-numeric:tabular-nums;text-align:center;padding:0;cursor:pointer;transition:scale .2s var(--n-ease),box-shadow .2s var(--n-ease)}
.n3d .pin::before{content:"";position:absolute;inset:-9px;border-radius:50%}
.n3d .pin:hover,.n3d .pin[aria-pressed=true]{scale:1.18;box-shadow:0 0 0 1.5px #fff,0 4px 12px rgba(4,30,66,.25)}
/* hover tooltip (desktop) */
.n3d [data-k=tip]{left:0;top:0;z-index:20;pointer-events:none;max-width:280px;padding:8px 11px;font-size:13px;line-height:1.45}
.n3d [data-k=tip] b{display:block;font-weight:600}
.n3d [data-k=perfout]{left:50%;top:64px;transform:translateX(-50%);width:min(560px,calc(100% - 16px));padding:12px 14px;font-size:12.5px;max-height:calc(100% - 80px - var(--n-peek));overflow:auto;z-index:30}
.n3d [data-k=perfout] .c{font-size:12.5px;padding:4px 10px;min-height:30px;margin-top:6px}
.n3d [data-k=fps]{position:absolute;left:50%;bottom:calc(var(--n-peek) + 24px);transform:translateX(-50%);font:12px ui-monospace,SFMono-Regular,Consolas,monospace;color:var(--n-muted);z-index:30}
/* legend rows the shell shows (legendHTML) */
.n3d-col{display:inline-block;flex:none;width:9px;height:16px;background:#041E42;border-top:3px solid #0071CE;border-radius:1px;margin:0 3.5px;vertical-align:-3px}
.n3d-col.n3d-hatch{background:repeating-linear-gradient(135deg,#041E42 0 2px,#fff 2px 4px);border-top:0;outline:1px solid #041E42}
.n3d-col.n3d-grey{background:#C9CDD3;border-top-color:#C9CDD3}
/* phones: options behind "\u22EF" as an iOS-style list (44 px rows, hairlines, \u2713 on active toggles); smaller pins */
@media (max-width:719px){
  .n3d [data-k=more]{display:block;position:absolute;right:8px;top:8px;z-index:7;width:44px;height:44px;padding:0;font-size:20px;line-height:1;font-weight:700}
  .n3d [data-k=tools]{display:none;right:8px;top:58px;flex-direction:column;gap:0;padding:0 0 0 14px;min-width:240px;max-width:calc(100% - 16px);background:rgba(255,255,255,.9);-webkit-backdrop-filter:saturate(180%) blur(20px);backdrop-filter:saturate(180%) blur(20px);border:1px solid rgba(0,0,0,.08);border-radius:14px;box-shadow:var(--n-shadow);overflow:hidden}
  .n3d.menu-open [data-k=tools]{display:flex}
  .n3d [data-k=tools] .c{display:flex;justify-content:space-between;align-items:center;text-align:left;min-height:44px;padding:0 14px 0 0;border:0;border-radius:0;background:none!important;color:var(--n-navy)!important;box-shadow:none;-webkit-backdrop-filter:none;backdrop-filter:none;font-size:15px}
  .n3d [data-k=tools] .c+.c{border-top:1px solid var(--n-hair)}
  .n3d [data-k=tools] .t[aria-pressed]::after{content:"";width:18px;text-align:right;color:var(--n-blue);font-weight:600}
  .n3d [data-k=tools] .t[aria-pressed=true]::after{content:"\u2713"}
  .n3d [data-k=story]{left:8px;right:8px;top:auto;width:auto;bottom:calc(var(--n-peek) + 12px);padding:9px 12px}
  .n3d [data-k=steptitle]{font-size:16px;margin:2px 0 4px}
  .n3d [data-k=stepbody]{font-size:13px;max-height:7.6em;margin-bottom:8px}
  .n3d [data-k=hint]{white-space:normal;text-align:center;width:calc(100% - 16px);border-radius:14px;bottom:calc(var(--n-peek) + 12px)}
}
@media (max-width:639px){
  .n3d .pin{width:22px;height:22px;font-size:11px;line-height:18px}
}
@media (prefers-reduced-motion:reduce){.n3d *{transition:none!important;animation:none!important}}
.n3d [data-k=hint],.n3d [data-k=perfout]{animation:none}
`;var so=i=>i<.5?4*i*i*i:1-Math.pow(-2*i+2,3)/2,V=(i,t,r)=>Math.min(r,Math.max(t,i)),ie=(i,t,r)=>i+(t-i)*r,Xo=()=>new Promise(i=>window.scheduler&&scheduler.yield?scheduler.yield().then(i):setTimeout(i,0)),Te=i=>new URL(i,import.meta.url).href,ae=class{constructor(){this.t=[0,.02,.03],this.d=2.7,this.yaw=.3,this.pitch=.9,this.fov=34*Math.PI/180,this.vel={yaw:0,pitch:0}}get(){return{t:[...this.t],d:this.d,yaw:this.yaw,pitch:this.pitch}}set(t){Object.assign(this,{t:[...t.t],d:t.d,yaw:t.yaw,pitch:t.pitch})}update(t){this.aspect=t;let r=Math.cos(this.pitch);this.f=[Math.sin(this.yaw)*r,Math.cos(this.yaw)*r,-Math.sin(this.pitch)];let e=[this.t[0]-this.f[0]*this.d,this.t[1]-this.f[1]*this.d,this.t[2]-this.f[2]*this.d],o=this.pitch>1.5?[Math.sin(this.yaw),Math.cos(this.yaw),0]:[0,0,1],s=this.f.map(d=>-d),a=[o[1]*s[2]-o[2]*s[1],o[2]*s[0]-o[0]*s[2],o[0]*s[1]-o[1]*s[0]],l=Math.hypot(...a);a=a.map(d=>d/l);let u=[s[1]*a[2]-s[2]*a[1],s[2]*a[0]-s[0]*a[2],s[0]*a[1]-s[1]*a[0]];this.axes={x:a,y:u,z:s};let p=new Float32Array([a[0],u[0],s[0],0,a[1],u[1],s[1],0,a[2],u[2],s[2],0,-(a[0]*e[0]+a[1]*e[1]+a[2]*e[2]),-(u[0]*e[0]+u[1]*e[1]+u[2]*e[2]),-(s[0]*e[0]+s[1]*e[1]+s[2]*e[2]),1]),g=Math.max(.004,this.d*.05),m=this.d*4+6,v=1/Math.tan(this.fov/2),x=1/(g-m),h=new Float32Array([v/t,0,0,0,0,v,0,0,0,0,(m+g)*x,-1,0,0,2*m*g*x,0]),R=new Float32Array(16);for(let d=0;d<4;d++)for(let _=0;_<4;_++){let H=0;for(let F=0;F<4;F++)H+=h[F*4+_]*p[d*4+F];R[d*4+_]=H}return this.vp=R,this.eye=e,this}ray(t,r){let e=Math.tan(this.fov/2),o=(t*2-1)*e*this.aspect,s=(1-r*2)*e,{x:a,y:l,z:u}=this.axes,p=[a[0]*o+l[0]*s-u[0],a[1]*o+l[1]*s-u[1],a[2]*o+l[2]*s-u[2]],g=Math.hypot(...p);return{o:this.eye,d:p.map(m=>m/g)}}};function io(i,t){let r=t.yaw-i.yaw;r=Math.atan2(Math.sin(r),Math.cos(r));let e=Math.hypot(t.t[0]-i.t[0],t.t[1]-i.t[1]),o=Math.max(0,e*.9-Math.abs(t.d-i.d)*.5);return s=>{let a=so(s);return{t:i.t.map((l,u)=>ie(l,t.t[u],a)),d:ie(i.d,t.d,a)+Math.sin(Math.PI*a)*o,yaw:i.yaw+r*a,pitch:ie(i.pitch,t.pitch,a)}}}var $o=`
<canvas data-k="gl" tabindex="0"></canvas>
<div data-k="labels" aria-hidden="false"></div>
<div data-k="tools" role="toolbar" aria-label="3D view options">
  <button class="c t" data-k="metric" type="button" aria-pressed="false">Height: no-car households</button>
  <button class="c t" data-k="extrude" type="button" aria-pressed="false">Extrude tracts</button>
  <button class="c t" data-k="reset" type="button">Reset view</button>
</div>
<button class="c" data-k="more" type="button" aria-expanded="false" aria-label="3D view options">\u22EF</button>
<div data-k="hint" class="p" role="status" hidden></div>
<section data-k="story" class="p" hidden aria-live="polite" aria-label="Tour">
  <div class="n3d-row"><span data-k="stepnum"></span><div data-k="dots"></div><button class="x" data-k="storyx" type="button" aria-label="Close the tour">\xD7</button></div>
  <h3 data-k="steptitle"></h3>
  <p data-k="stepbody"></p>
  <div class="n3d-row"><button class="c" data-k="prev" type="button">Back</button><button class="c pri" data-k="next" type="button">Next</button></div>
</section>
<div data-k="tip" class="p" hidden role="tooltip"></div>
<div data-k="perfout" class="p" hidden role="status"></div>
<div data-k="fps" hidden></div>`,ao=!1;async function sn(i,t={}){performance.mark("t:mount");let r=new URLSearchParams(location.search),e=r.has("perf"),o=!!t.reducedMotion||matchMedia("(prefers-reduced-motion: reduce)").matches,s=matchMedia("(pointer: coarse)").matches,a=()=>i.clientWidth<720,l=t.onSelect||(()=>{}),u=[],p=(n,c,f,w)=>{n.addEventListener(c,f,w),u.push(()=>n.removeEventListener(c,f,w))};if(!ao){let n=document.createElement("style");n.dataset.n3d="",n.textContent=ro,document.head.appendChild(n),ao=!0}let g=document.createElement("div");g.className="n3d",g.innerHTML=$o,i.appendChild(g);let m=n=>g.querySelector(`[data-k="${n}"]`),v=m("gl"),x=Xe(Te("./data/scene.bin.gz")),h;try{h=new re(v,null,{tier:r.get("tier")||(s||a()?"mid":"high"),force:r.has("3d")})}catch{throw g.remove(),new Error("webgl")}let R=$e(await x);performance.mark("t:decoded"),h.doc=R,await Xo(),h.build(),performance.mark("t:scene");let d=new ae,_=h.state;h.pixelRatio=Math.min(devicePixelRatio||1,h.tier==="high"?2:1.5);let H=h.buildDistField();await h.loadDem(Te("./data/dem512.webp"),512),performance.mark("t:dem"),await h.ready(),performance.mark("t:ready"),h.buildIdMap(),performance.mark("t:idmap"),H.then(()=>{performance.mark("t:dist"),B()});let F=R.candidates.slice(0,10),nt=R.tracts,ct=new Map(nt.map(n=>[n.id,n])),ht=new Map(nt.map(n=>[String(n.geoid),n])),Pt=new Map(F.map((n,c)=>[n.rank,c])),rt=R.meta,j=rt.headline||{};h.setArcs(F.flatMap((n,c)=>(n.served||[]).map(f=>({cand:c,x0:n.x,y0:n.y,x1:ct.get(f).cx,y1:ct.get(f).cy}))));let st=[...nt].sort((n,c)=>(c.metric||0)-(n.metric||0))[0];h.setStagger(st.cx,st.cy);let T=rt.frame,D=(n,c)=>[(n-T.lon0)*T.kx/T.half_side_m,(c-T.lat0)*T.ky/T.half_side_m],M=(n,c)=>[T.lon0+n*T.half_side_m/T.kx,T.lat0+c*T.half_side_m/T.ky],L=.96,$=(n,c)=>{let f=156543.03*Math.cos(c*Math.PI/180)/Math.pow(2,n);return V(i.clientHeight*f/T.half_side_m/(2*Math.tan(d.fov/2)),.12,7)},W=(n,c)=>Math.log2(156543.03*Math.cos(c*Math.PI/180)*i.clientHeight/(n*2*Math.tan(d.fov/2)*T.half_side_m)),z=Math.max(1,Math.pow(1.15/(i.clientWidth/Math.max(1,i.clientHeight)),.85)),N={hero:{t:[.02,z>1?-.12:-.06,0],d:3.05*z,yaw:z>1?.12:.42,pitch:z>1?.95:.78},intro0:{t:[.25,-.55,.03],d:.42,yaw:-.9,pitch:.16},dist:{t:[0,z>1?-.1:.05,0],d:2.55*z,yaw:.12,pitch:1.12},need:{t:[st.cx*.6,st.cy*.6,.06],d:1.75*Math.sqrt(z),yaw:-.5,pitch:.62}};{let n=F.reduce((w,b)=>w+b.x,0)/Math.max(1,F.length),c=F.reduce((w,b)=>w+b.y,0)/Math.max(1,F.length),f=F.reduce((w,b)=>Math.max(w,Math.hypot(b.x-n,b.y-c)),.15);N.cands={t:[n,c,.06],d:V(f*3.4,.9,2.4)*Math.sqrt(z),yaw:.25,pitch:.78}}let U=n=>({t:[n.x,n.y,.09],d:1.15*Math.sqrt(z),yaw:d.yaw,pitch:.62}),K=n=>({t:[n.cx,n.cy,.03],d:.85,yaw:d.yaw,pitch:.75}),Z=N.hero;if(t.view&&t.view.lat!=null){let[n,c]=D(t.view.lon,t.view.lat);Z={t:[V(n,-1.1,1.1),V(c,-1.1,1.1),.02],d:$(t.view.zoom??10,t.view.lat),yaw:0,pitch:L}}let pt=n=>String(n).replace(/^PLACEHOLDER: /,"").replace(/^\w/,c=>c.toLowerCase()),Q=performance.now()/1e3,$t=Q,gt=0,Yt=!1,Kt=!1,kt=new Map,co=n=>n.startsWith("cand")?_.cand[+n.slice(4)]:_[n],se=(n,c)=>{n.startsWith("cand")?_.cand[+n.slice(4)]=c:_[n]=c,(n==="rise"||n==="exag"||n==="focus")&&(h.shadowDirty=!0)},S=(n,c,f=1.2)=>{if(o||f<=0){se(n,c),kt.delete(n);return}kt.set(n,{from:co(n),to:c,t0:Q,dur:Math.min(f,1.2)})},_t=null,yt=(n,c=1.2)=>{if(o||c<=0){d.set(n),_t=null,B();return}_t={f:io(d.get(),n),t0:Q,dur:Math.min(c,1.2)},B()},Lt=(n,c=.8)=>{for(let f=0;f<10;f++)S("cand"+f,n,c)};function ce(){S("drape",1),S("sonar",0),S("rise",1),S("stores",1),S("roads",.6),S("arcs",1),Lt(1)}let le=null,lo=()=>i.clientWidth>=1e3?{left:392,top:0,bottom:0}:{left:0,top:0,bottom:0},de=n=>_e(n,le),uo=()=>i.clientWidth/Math.max(1,i.clientHeight);function _e(n,c){if(!c)return n;let f=i.clientHeight,w=((c.left||0)-(c.right||0))/2,b=((c.top||0)-(c.bottom||0))/2;if(!w&&!b)return n;let y=2*n.d*Math.tan(d.fov/2)/f,A=Math.cos(n.yaw),E=-Math.sin(n.yaw),O=Math.sin(n.yaw),I=Math.cos(n.yaw),k=Math.max(Math.sin(n.pitch),.3),G=[n.t[0]-A*w*y+O*b*y/k,n.t[1]-E*w*y+I*b*y/k,n.t[2]];return{...n,t:G}}function fo(n){let c=i.clientWidth,f=i.clientHeight,w=q.story.hidden?0:q.story.offsetHeight,b=parseFloat(getComputedStyle(i).getPropertyValue("--peek"))||0,y=a()?{l:34,t:74,r:c-34,b:f-Math.max(w+b+30,(n&&n.bottom||0)+30)}:{l:(n&&n.left||0)+40,t:70,r:c-(w?q.story.offsetWidth+40:40),b:f-(n&&n.bottom||0)-50},A=new ae,E={...N.cands,t:[...N.cands.t]};for(let O=0;O<40;O++){A.set(E),A.update(uo());let I=1e9,k=-1e9,G=1e9,lt=-1e9;for(let tt of F){let xt=ee(A.vp,tt.x,tt.y,h.groundZ(tt.x,tt.y)+.17,c,f);if(!xt){I=-1e9;break}I=Math.min(I,xt[0]-16),k=Math.max(k,xt[0]+16),G=Math.min(G,xt[1]-16),lt=Math.max(lt,xt[1]+16)}if(I>-1e8&&I>=y.l&&k<=y.r&&G>=y.t&&lt<=y.b)break;if(I>-1e8){let tt=2*E.d*Math.tan(A.fov/2)/f,xt=Math.max(Math.sin(E.pitch),.3),Jt=(y.l+y.r)/2-(I+k)/2,et=(y.t+y.b)/2-(G+lt)/2,Ft=Math.cos(E.yaw),te=-Math.sin(E.yaw),Fo=Math.sin(E.yaw),Ao=Math.cos(E.yaw);E.t=[E.t[0]-Ft*Jt*tt*.8+Fo*et*tt*.8/xt,E.t[1]-te*Jt*tt*.8+Ao*et*tt*.8/xt,E.t[2]]}E.d=Math.min(7,E.d*1.06)}return E}let mt=null;function qt(n){if(mt=n||null,_.sel=-1,mt&&mt.type==="tract"){let c=ht.get(String(mt.geoid));_.sel=c?c.id:-1,S("focus",0,.3)}else if(mt&&mt.type==="site"){let c=Pt.get(+mt.rank);c!=null&&(_.cand[c]=Math.max(_.cand[c],1),F[c].served&&F[c].served.length&&(h.setFocus(F[c].served),S("focus",1,.6)))}else S("focus",0,.3);Ae.forEach(({e:c,c:f})=>c.setAttribute("aria-pressed",String(!!(mt&&mt.type==="site"&&+mt.rank===f.rank)))),B()}function Re(n){if(!n)return null;if(n.type==="site"){let f=Pt.get(+n.rank);return f==null?null:U(F[f])}let c=ht.get(String(n.geoid));return c?K(c):null}let It=n=>{qt(n),l(n)},Fe=m("labels"),ho=R.cities.map(n=>{let c=document.createElement("div");return c.className="city",c.textContent=n.name,Fe.appendChild(c),{e:c,c:n}}),Ae=F.map((n,c)=>{let f=document.createElement("button");return f.type="button",f.className="pin",f.textContent=n.rank,f.setAttribute("aria-label",`Proposed site ${n.rank}: ${n.area}`),f.onclick=()=>{Et(),It({type:"site",rank:n.rank}),yt(U(n))},Fe.appendChild(f),{e:f,c:n,i:c}});function po(n,c){let f=d.vp,w=[];for(let{e:b,c:y,i:A}of Ae){let E=_.cand[A],O=ee(f,y.x,y.y,h.groundZ(y.x,y.y)+.16*E+.01,n,c);if(!O||E<.05){b.style.opacity=0,b.tabIndex=-1,b.style.pointerEvents="none";continue}b.style.opacity=Math.min(1,E*1.5),b.tabIndex=0,b.style.pointerEvents="",w.push(O),b.style.transform=`translate(${O[0].toFixed(1)}px,${O[1].toFixed(1)}px) translate(-50%,-50%)`}for(let{e:b,c:y}of ho){let A=ee(f,y.x,y.y,h.groundZ(y.x,y.y)+.01,n,c);if(!A){b.style.opacity=0;continue}let E=(b._w||(b._w=b.offsetWidth))/2+6,O=V(A[0],E,n-E),I=A[1]-15;if(w.some(k=>Math.abs(k[0]-O)<E+12&&Math.abs(k[1]-I)<24)){b.style.opacity=0;continue}b.style.opacity=_.rise>.5?.8:1,b.style.transform=`translate(${O.toFixed(1)}px,${A[1].toFixed(1)}px) translate(-50%,-140%)`}}let q={story:m("story"),tools:m("tools"),hint:m("hint")};function Nt(n){n!=="story"&&!q.story.hidden&&jt(),n!=="tools"&&(g.classList.remove("menu-open"),m("more").setAttribute("aria-expanded","false")),n!=="hint"&&(q.hint.hidden=!0)}let ue=s?["Drag to rotate and tilt","Two fingers to pan and turn; pinch to zoom","Tap a tract or a numbered site for its details",'"\u22EF" has Height, Extrude tracts and Reset view']:["Drag to rotate and tilt","Shift + drag or right-drag to pan (the ground follows the pointer)","Scroll or pinch to zoom toward the pointer","Click a tract or a numbered site for its details","With the map focused: arrows rotate and tilt, W A S D pan, + and \u2212 zoom, R resets the view"];rt.metric2_label&&ue.push(`Height switches the columns between ${pt(rt.metric_label)} and ${pt(rt.metric2_label)}`),ue.push("Extrude tracts raises whole tracts instead of columns");let Se=0,mo=()=>{try{!localStorage.getItem("n3d-hint")&&q.story.hidden&&(localStorage.setItem("n3d-hint","1"),q.hint.textContent=s?"Drag to rotate \xB7 Pinch to zoom":"Drag to rotate \xB7 Scroll to zoom \xB7 ? for help",q.hint.hidden=!1,Se=setTimeout(()=>{q.hint.hidden=!0},4e3))}catch{}},Ot=1,fe=m("metric");rt.metric2_label||(fe.hidden=!0);let ke=()=>'<div class="muted">Distance colors are shown lighter while columns are up</div>'+(Ot===1?`<div><i class="n3d-col"></i>Column height: ${rt.metric_label}</div>`+(nt.some(n=>n.la_uncert)?'<div><i class="n3d-col n3d-hatch"></i>Hatched: uncertain (survey margin of error)</div>':""):`<div><i class="n3d-col"></i>Column height: ${rt.metric2_label}. Navy: USDA vehicle flag</div>`+(j.veh_flag_units_uncertain?'<div><i class="n3d-col n3d-hatch"></i>Hatched: uncertain (survey margin of error)</div>':"")+'<div><i class="n3d-col n3d-grey"></i>Light grey: no vehicle flag</div>');fe.onclick=()=>{Ot=Ot===1?2:1,h.setMetric(Ot),h.setStagger(st.cx,st.cy),fe.setAttribute("aria-pressed",String(Ot===2)),He.legendHTML=ke(),i.dispatchEvent(new CustomEvent("legendchange")),_.rise<.5&&S("rise",1),B()},m("extrude").onclick=()=>{let n=_.extrude<.5;_.extrude=n?1:0,h.shadowDirty=!0,m("extrude").setAttribute("aria-pressed",String(n)),_.rise<.5&&S("rise",1),B()},m("more").onclick=()=>{let n=!g.classList.contains("menu-open");Nt(n?"tools":void 0),g.classList.toggle("menu-open",n),m("more").setAttribute("aria-expanded",String(n))},p(q.tools,"click",n=>{n.target.closest("button")&&a()&&Nt()}),m("reset").onclick=()=>{Et(),It(null),yt(Z)};let vo=(rt.breaks||[]).join(", "),xo=n=>(n*100).toFixed(1)+"%",he=[...F].sort((n,c)=>n.rank-c.rank),Mt=[],wt=[{title:"Two counties, one model",body:`Benton and Washington counties in Northwest Arkansas: ${nt.length} census tracts${j.pop?" and "+St.int(j.pop)+" people":""}, laid on the real terrain of the Ozarks (relief exaggerated 4\xD7). Bentonville, Rogers, Springdale and Fayetteville line up along I-49.`,enter(){yt(de(N.hero)),S("drape",0),S("sonar",0),S("rise",0),S("stores",0),S("roads",1),Lt(0),S("arcs",0)},dur:8},{title:"How far is the nearest grocery store?",body:`Each tract is colored by the straight-line distance from where its people live (the population-weighted center) to the nearest full grocery store${j.full_grocery_stores?" ("+j.full_grocery_stores+" full grocery stores in and around the two counties)":""}. Navy lines trace ${vo} miles from every store.${j.drive_ratio?" These are straight lines; by road the trip is typically "+j.drive_ratio.toFixed(2).replace(/0$/,"")+"\xD7 longer.":""}`,enter(){yt(de(N.dist)),S("drape",1),S("sonar",1),S("stores",1),S("rise",0),Lt(0),S("arcs",0),S("roads",.6)},dur:11},{title:"Who lives beyond the USDA cutoff",body:`Column height: ${rt.metric_label.replace(/^PLACEHOLDER: /,"").replace(/^\w/,n=>n.toLowerCase())} (farther than 1 mile in towns, 10 miles in the country). ${j.pop_beyond_cutoff?St.int(j.pop_beyond_cutoff)+" people, "+xo(j.pop_beyond_cutoff_share)+" of the two counties, live beyond it. ":""}${j.lila_units?j.lila_units+" tracts are both low income and low access, home to "+St.int(j.lila_pop)+" people. ":""}The tallest column is Tract ${st.name} in ${st.county} County: ${St.int(st.metric)} people, ${St.mi(st.dist_mi)} from a store.`,enter(){yt(de(N.need)),S("drape",1),S("sonar",.25),S("rise",1),S("stores",1),Lt(0),S("arcs",0),S("roads",.5)},dur:11},{title:"Where a new store would help most",body:he.length?`${he.length} proposed sites, ranked. Each one lights up in turn, with arcs to the neighborhoods it would serve. Each site counts only new residents reached: people no higher-ranked site already brings within a mile.${j.top10_pop_served?" Together the "+he.length+" reach "+St.int(j.top10_pop_served)+" people.":""} Tap a pin for its details.`:"Proposed sites appear here once the analysis has ranked them.",enter(){S("drape",1),S("sonar",0),S("rise",1),S("stores",1),S("arcs",1,.5),S("roads",.5),Lt(0),Mt=F.map((n,c)=>({at:Q+1+c*1.6,i:c})),yt(fo(le))},dur:3+F.length*1.6},{title:"Your turn",body:`${s?"Drag to rotate, two fingers to pan, pinch to zoom.":"Drag to rotate, Shift + drag to pan, scroll to zoom."} Tap a tract or a numbered site and its details open in the panel. The ? button lists every control and what the colors, heights and yellow pins mean.`,enter(){ce(),Mt=[]},dur:0}],it=-1,Rt=!1,Me=0,bo=0,De=m("dots");wt.forEach((n,c)=>{let f=document.createElement("button");f.type="button",f.setAttribute("aria-label",`Step ${c+1}: ${n.title}`),f.onclick=()=>{Rt=!1,zt(c)},De.appendChild(f)});function zt(n){it=V(n,0,wt.length-1),Me=Q,S("focus",0,.6);let c=wt[it];m("stepnum").textContent=`${it+1} / ${wt.length}`,m("steptitle").textContent=c.title,m("stepbody").textContent=c.body,m("stepbody").scrollTop=0,[...De.children].forEach((f,w)=>f.setAttribute("aria-current",w===it?"step":"false")),m("prev").disabled=it===0,m("next").textContent=it===wt.length-1?"Done":"Next",c.enter(),B()}function go(){Nt("story"),q.story.hidden=!1,Rt=!o,zt(0)}function jt(){if(!q.story.hidden){q.story.hidden=!0,Rt=!1;for(let n of Mt)n.done||(n.done=!0);Mt=[],ce(),B()}}m("storyx").onclick=jt,m("prev").onclick=()=>{Rt=!1,zt(it-1)},m("next").onclick=()=>{Rt=!1,it===wt.length-1?jt():zt(it+1)};{let n=null;p(q.story,"pointerdown",c=>{c.target.closest("button")||(n=c.clientY)}),p(q.story,"pointerup",c=>{n!==null&&c.clientY-n>40&&jt(),n=null}),p(q.story,"pointercancel",()=>{n=null})}let Ut=!1;function Et(){Ut&&(Ut=!1,_.fade=1),Rt=!1,_t=null;for(let n of Mt)n.done||(n.done=!0,S("cand"+n.i,1,.3));P&&P.start&&!P.done&&(P.interrupted=!0),q.hint.hidden||(q.hint.hidden=!0),a()&&Nt()}let Tt=m("tip"),ut=null,Pe=0,J=null,Ht=()=>v.getBoundingClientRect();function Vt(n,c,f){let w=Ht(),{o:b,d:y}=d.ray((n-w.left)/w.width,(c-w.top)/w.height);if(f!=null){if(y[2]>-1e-4)return null;let et=(f-b[2])/y[2];return[b[0]+y[0]*et,b[1]+y[1]*et,f]}if(y[2]>-1e-4)return null;let A=et=>{let Ft=b[0]+y[0]*et,te=b[1]+y[1]*et;return b[2]+y[2]*et-(Math.abs(Ft)<=1&&Math.abs(te)<=1?h.groundZ(Ft,te):0)},E=Math.max(0,(.12-b[2])/y[2]),O=(-.05-b[2])/y[2];if(O<=E)return null;let I=48,k=(O-E)/I,G=-1;for(let et=1;et<=I;et++)if(A(E+k*et)<=0){G=E+k*et,E=G-k;break}if(G<0)return null;let lt=E,tt=G;for(let et=0;et<10;et++){let Ft=(lt+tt)/2;A(Ft)>0?lt=Ft:tt=Ft}let xt=b[0]+y[0]*tt,Jt=b[1]+y[1]*tt;return[xt,Jt,b[2]+y[2]*tt]}function Zt(n,c,f){d.update(v.clientWidth/Math.max(1,v.clientHeight));let w=Vt(c,f,n[2]);w&&(d.t[0]=V(d.t[0]+n[0]-w[0],-1.1,1.1),d.t[1]=V(d.t[1]+n[1]-w[1],-1.1,1.1))}let vt=new Map,C=null;p(v,"contextmenu",n=>n.preventDefault()),p(v,"pointerdown",n=>{Et();try{v.setPointerCapture(n.pointerId)}catch{}vt.set(n.pointerId,{x:n.clientX,y:n.clientY});let c=n.button===2||n.shiftKey;C={x:n.clientX,y:n.clientY,sx:n.clientX,sy:n.clientY,pan:c,moved:!1,anchor:c?Vt(n.clientX,n.clientY):null},vt.size===2&&(C.two=null),d.vel={yaw:0,pitch:0},ut&&(ut.down=!0),Tt.hidden=!0}),p(v,"pointermove",n=>{if(ut={x:n.clientX,y:n.clientY,down:!!C,id:ut?.id},!vt.has(n.pointerId)){if(!s&&!J){let c=performance.now();c-Pe>30&&(Pe=c,h.requestPick(n.clientX-Ht().left,n.clientY-Ht().top,d),B())}return}if(vt.set(n.pointerId,{x:n.clientX,y:n.clientY}),vt.size===2){let[c,f]=[...vt.values()],w=[(c.x+f.x)/2,(c.y+f.y)/2],b=Math.hypot(c.x-f.x,c.y-f.y),y=Math.atan2(f.y-c.y,f.x-c.x);C.two||(C.two={dist:b,ang:y,anchor:Vt(w[0],w[1])});let A=C.two;d.d=V(d.d*A.dist/Math.max(b,1),.12,7),A.dist=b,d.yaw-=y-A.ang,A.ang=y,A.anchor&&Zt(A.anchor,w[0],w[1]),C.moved=!0}else if(vt.size===1&&C&&!C.two){let c=n.clientX-C.x,f=n.clientY-C.y;Math.hypot(n.clientX-C.sx,n.clientY-C.sy)>4&&(C.moved=!0),C.moved&&(C.pan?C.anchor&&Zt(C.anchor,n.clientX,n.clientY):(d.yaw+=c*.006,d.pitch=V(d.pitch+f*.005,.1,1.535),d.vel={yaw:c*.006,pitch:f*.005})),C.x=n.clientX,C.y=n.clientY}B()});let Ie=n=>{if(vt.delete(n.pointerId),C&&!C.moved&&n.type==="pointerup"&&!vt.size){let c=Ht();J={x:n.clientX-c.left,y:n.clientY-c.top,issued:!1},J.issued=h.requestPick(J.x,J.y,d),B()}vt.size?C&&(C.two=null):C=null,ut&&(ut.down=!1)};p(v,"pointerup",Ie),p(v,"pointercancel",Ie),p(v,"pointerleave",()=>{ut=null,Tt.hidden=!0,_.hover=-1,B()}),p(v,"wheel",n=>{n.preventDefault(),Et();let c=Vt(n.clientX,n.clientY);d.d=V(d.d*Math.exp(n.deltaY*(n.deltaMode?.05:.0012)),.12,7),c&&Zt(c,n.clientX,n.clientY),B()},{passive:!1}),h.onPick=n=>{if(J&&!J.issued){J.issued=h.requestPick(J.x,J.y,d),B();return}if(J){if(J=null,n>=200&&n<210){let f=F[n-200];It({type:"site",rank:f.rank}),yt(U(f))}else if(n>0){let f=ct.get(n);f&&It({type:"tract",geoid:String(f.geoid)})}else It(null);return}if(!ut)return;_.hover=n>0&&n<200?n:-1,v.style.cursor=n>0?"pointer":"";let c="";if(n>=200&&n<210){let f=F[n-200];c=`<b>Proposed site ${f.rank}</b>${f.area}`}else if(n>0){let f=ct.get(n);f&&(c=`<b>Tract ${f.name}</b>${St.mi(f.dist_mi)} to the nearest grocery store`)}if(c&&!ut.down){Tt.innerHTML=c,Tt.hidden=!1;let f=g.getBoundingClientRect(),w=Math.min(ut.x-f.left+14,f.width-Tt.offsetWidth-8),b=Math.min(ut.y-f.top+14,f.height-Tt.offsetHeight-8);Tt.style.transform=`translate(${w}px,${b}px)`}else Tt.hidden=!0;B()};let Wt=new Set;p(v,"keydown",n=>{let c=n.key;if(c==="Escape"){q.story.hidden?It(null):Nt();return}if(c==="r"||c==="R"){Et(),yt(Z);return}["ArrowLeft","ArrowRight","ArrowUp","ArrowDown","w","a","s","d","W","A","S","D","+","=","-","_"].includes(c)&&(Wt.add(c.toLowerCase()),Et(),n.preventDefault(),B())}),p(v,"keyup",n=>Wt.delete(n.key.toLowerCase())),p(v,"blur",()=>Wt.clear());function yo(n){if(!Wt.size)return!1;let c=v.clientWidth/2,f=v.clientHeight/2,w=Ht();for(let b of Wt){b==="arrowleft"&&(d.yaw-=n*1.2),b==="arrowright"&&(d.yaw+=n*1.2),b==="arrowup"&&(d.pitch=V(d.pitch+n*.8,.1,1.535)),b==="arrowdown"&&(d.pitch=V(d.pitch-n*.8,.1,1.535)),(b==="+"||b==="=")&&(d.d=V(d.d*Math.exp(-n*1.5),.12,7)),(b==="-"||b==="_")&&(d.d=V(d.d*Math.exp(n*1.5),.12,7));let y=400*n,A={w:[0,y],s:[0,-y],a:[y,0],d:[-y,0]}[b];if(A){d.update(v.clientWidth/Math.max(1,v.clientHeight));let E=Vt(w.left+c,w.top+f);E&&Zt(E,w.left+c+A[0],w.top+f+A[1])}}return!0}let at={frames:0,t0:Q,fps:0,ms:0};window.__perf=at;let Qt=r.has("fps")?m("fps"):null;Qt&&(Qt.hidden=!1);let Dt=0,Gt=0,Ne=!1,Ue=!1;function B(){!gt&&!Yt&&!Kt&&!document.hidden&&(gt=requestAnimationFrame(_o))}p(document,"visibilitychange",()=>{document.hidden?(cancelAnimationFrame(gt),gt=0):($t=performance.now()/1e3,B())});let Ce=new ResizeObserver(()=>B());Ce.observe(i),u.push(()=>Ce.disconnect());function wo(){let n=h.gl,c=new Uint8Array(4),f=[];for(let w=0;w<3;w++){let b=performance.now();h.render(d,0),n.readPixels(0,0,1,1,n.RGBA,n.UNSIGNED_BYTE,c),f.push(performance.now()-b)}return f.sort((w,b)=>w-b)[1]}let P=e?{first:0,start:0,yaw0:0,iv:[],cpu:[],done:!1}:null,Be=0;if(e)try{for(let n of performance.getEntriesByType("paint"))n.name==="first-contentful-paint"&&(Be=n.startTime)}catch{}function Eo(n,c){let f=performance.now();if(!P.first)return P.first=f,P.start=f+1e3,!0;if(P.done)return!1;if(f<P.start)return!0;P.interrupted&&(P.end=!0),P.yaw0||(P.yaw0=d.yaw||1e-6);let w=(f-P.start)/1e4;if(P.end||(d.yaw=P.yaw0+w*Math.PI/2),(P.iv.length||c<1)&&(P.iv.push(c*1e3),P.cpu.push(n)),w<1&&!P.end)return!0;P.done=!0;let b=(I,k)=>{if(!I.length)return NaN;let G=[...I].sort((lt,tt)=>lt-tt);return G[Math.min(G.length-1,Math.floor(G.length*k))]},y=I=>{let k=performance.getEntriesByName(I)[0];return k?Math.round(k.startTime):null},A={mount:y("t:mount"),decoded:y("t:decoded"),mesh:y("t:scene"),elevation:y("t:dem"),core_shaders:y("t:ready"),idmap:y("t:idmap"),first_frame:Math.round(P.first),dist_field:y("t:dist"),all_shaders:y("t:warm")},E={startup:A,orbit_interrupted:!!P.interrupted,first_paint_ms:Math.round(Be),first_3d_frame_ms:Math.round(P.first),mount_to_first_frame_ms:A.mount!=null?Math.round(P.first-A.mount):null,frames:P.iv.length,frame_median_ms:+b(P.iv,.5).toFixed(1),frame_p95_ms:+b(P.iv,.95).toFixed(1),fps_median:+(1e3/b(P.iv,.5)).toFixed(0),cpu_median_ms:+b(P.cpu,.5).toFixed(1),canvas:`${v.width}\xD7${v.height}`,dpr:+(devicePixelRatio||1).toFixed(2),res_scale:h.scale,tier:h.tier,msaa:h.msaa,gpu:h.rendererName||"unknown",ua:navigator.userAgent};window.__perfResult=E,console.log("perf",JSON.stringify(E));let O=m("perfout");return O.innerHTML=`<b>Performance (?perf=1)</b><br>First paint <span class="mono">${E.first_paint_ms} ms</span> \xB7 first 3D frame <span class="mono">${E.first_3d_frame_ms} ms</span> (<span class="mono">${E.mount_to_first_frame_ms} ms</span> after switching to 3D)<br><span class="muted">Start-up, ms since load: `+Object.entries(A).filter(([,I])=>I!==null).map(([I,k])=>`${I.replace("_"," ")} <span class="mono">${k}</span>`).join(" \xB7 ")+`</span><br>${E.orbit_interrupted?"Orbit (stopped by a touch)":"10 s orbit"}: <span class="mono">${E.frames}</span> frames, median <span class="mono">${E.frame_median_ms} ms</span> (${E.fps_median} fps), p95 <span class="mono">${E.frame_p95_ms} ms</span> \xB7 JS <span class="mono">${E.cpu_median_ms} ms</span><br><span class="muted">${E.canvas} px \xB7 DPR ${E.dpr} \xB7 ${Math.round(E.res_scale*100)}% res \xB7 tier ${E.tier} \xB7 MSAA ${E.msaa||"off"} \xB7 ${E.gpu}</span><br><button class="c" type="button" data-k="perfcopy">Copy as JSON</button> <button class="c" type="button" data-k="perfagain">Run again</button> <button class="c" type="button" data-k="perfclose">Close</button>`,O.hidden=!1,m("perfcopy").onclick=()=>navigator.clipboard&&navigator.clipboard.writeText(JSON.stringify(E,null,1)),m("perfagain").onclick=()=>{O.hidden=!0,Object.assign(P,{start:performance.now()+500,yaw0:0,iv:[],cpu:[],done:!1,interrupted:!1,end:!1}),B()},m("perfclose").onclick=()=>{O.hidden=!0},!1}let Le=!1,Oe,To=new Promise(n=>{Oe=n}),ze=0;function _o(n){if(gt=0,Yt||Kt)return;let c=performance.now();Q=n/1e3;let f=Q-$t,w=Math.min(.1,f);$t=Q;let b=!1;for(let[k,G]of kt){let lt=V((Q-G.t0)/G.dur,0,1);se(k,ie(G.from,G.to,so(lt))),lt>=1?kt.delete(k):b=!0}if(Ut){let k=(Q-ze)/1.2;_.fade=V(k/.5,0,1),d.set(io(N.intro0,Z)(V(k,0,1))),k>=1&&(Ut=!1),b=!0}else if(_t){let k=V((Q-_t.t0)/_t.dur,0,1);d.set(_t.f(k)),k>=1&&(_t=null),b=!0}else!C&&(Math.abs(d.vel.yaw)>1e-4||Math.abs(d.vel.pitch)>1e-4)?(d.yaw+=d.vel.yaw,d.pitch=V(d.pitch+d.vel.pitch,.1,1.535),d.vel.yaw*=.85,d.vel.pitch*=.85,b=!0):d.vel={yaw:0,pitch:0};yo(w)&&(b=!0),Rt&&it>=0&&wt[it].dur&&Q-Me>wt[it].dur&&zt(it+1),it===wt.length-1&&(Rt=!1);for(let k of Mt)Q>=k.at&&!k.done&&(k.done=!0,S("cand"+k.i,1,.6),b=!0);Mt.some(k=>!k.done)&&(b=!0);let y=v.clientWidth,A=v.clientHeight;if(y<2||A<2)return;let E=h.pixelRatio,O=Math.round(y*E),I=Math.round(A*E);(v.width!==O||v.height!==I)&&(v.width=O,v.height=I),h.resize(Math.max(1,Math.round(O*h.scale)),Math.max(1,Math.round(I*h.scale))),d.update(y/A),h.render(d,0),po(y,A),Le||(Le=!0,performance.mark("t:frame1"),Oe(),setTimeout(()=>h.warmRest(()=>B()).then(()=>{performance.mark("t:warm"),B()}),50)),at.frames++,f<.25&&(at.ms=at.ms*.9+w*1e3*.1),Q-at.t0>=1&&(at.fps=at.frames/(Q-at.t0),at.frames=0,at.t0=Q,Qt&&(Qt.textContent=`${at.fps.toFixed(0)} fps \xB7 ${at.ms.toFixed(1)} ms \xB7 ${(h.scale*100).toFixed(0)}% res`)),b&&!r.has("fixedres")&&w>0&&f<.25&&(at.ms>24?(Dt+=w,Gt=0):at.ms<17.5?(Gt+=w,Dt=0):Dt=Gt=0,Dt>.5&&h.scale>.5&&!Ue?(h.scale=Math.max(.5,h.scale*.75),Dt=0):Dt>5&&h.scale<=.5&&!Ne&&!Ut&&(wo()<20?(Ue=!0,h.scale=1,Dt=0):(Ne=!0,t.onStruggle&&t.onStruggle())),Gt>3&&h.scale<1&&(h.scale=Math.min(1,h.scale+.1),Gt=0)),J&&!J.issued&&!h.pick.fence&&(J.issued=h.requestPick(J.x,J.y,d),b=!0),P&&Eo(performance.now()-c,f)&&(b=!0),(b||h.pick.fence)&&B()}ce();for(let n of[...kt.keys()])se(n,kt.get(n).to),kt.delete(n);if(d.set(Z),t.intro&&!o&&!e&&(Ut=!0,_.fade=0,ze=performance.now()/1e3+.05,d.set(N.intro0)),qt(t.selected||null),t.selected){let n=Re(t.selected);n&&d.set(n)}v.setAttribute("aria-label","3D model of Benton and Washington counties. Census tracts are colored by miles to the nearest grocery store and raised by need. Drag to rotate, Shift + drag to pan, scroll to zoom; with the map focused, arrow keys rotate, W A S D pan, plus and minus zoom, R resets. The same data is in the panel and the data table."),B();let Ro=setTimeout(()=>(window.requestIdleCallback||setTimeout)(()=>{Kt||h.tier!=="high"||navigator.connection?.saveData||h.loadDem(Te("./data/dem1024.webp"),1024).then(B).catch(()=>{})}),3e3);u.push(()=>clearTimeout(Ro),()=>clearTimeout(Se),()=>clearTimeout(bo)),window.__bench=(n=120)=>{let c=h.gl,f=new Uint8Array(4),w=[],b=v.clientWidth,y=v.clientHeight;for(let A=0;A<n;A++){let E=performance.now();d.yaw+=.01,d.update(b/y),h.render(d,0),c.readPixels(0,0,1,1,c.RGBA,c.UNSIGNED_BYTE,f),w.push(performance.now()-E)}return w.sort((A,E)=>A-E),{n,median_ms:+w[n>>1].toFixed(2),p95_ms:+w[Math.floor(n*.95)].toFixed(2),w:h.W,h:h.H,scale:h.scale,tier:h.tier,msaa:h.msaa}},window.__scene=h,window.__cam=d;let He={legendHTML:ke(),select(n){qt(n)},flyTo(n,c){Et(),qt(n);let f=Re(n);f&&yt(_e(f,c))},setView(n){if(!n||n.lat==null)return;let[c,f]=D(n.lon,n.lat);Et(),d.set({t:[V(c,-1.1,1.1),V(f,-1.1,1.1),.02],d:$(n.zoom??10,n.lat),yaw:d.yaw,pitch:d.pitch}),B()},startTour(n){Et(),le=n||lo(),go()},helpItems:ue,getView(){let[n,c]=M(d.t[0],d.t[1]);return{lat:c,lon:n,zoom:Math.round(W(d.d,c)*4)/4}},pause(){Yt=!0,cancelAnimationFrame(gt),gt=0,Nt(),Tt.hidden=!0},resume(){Yt=!1,$t=performance.now()/1e3,B()},destroy(){Kt=!0,cancelAnimationFrame(gt),gt=0,u.forEach(c=>c());let n=h.gl.getExtension("WEBGL_lose_context");n&&n.loseContext(),g.remove(),window.__scene===h&&(delete window.__scene,delete window.__cam,delete window.__bench)}};return await To,e||mo(),He}export{sn as mount};
