function Ce(i,t,r,e="",o=[]){let s=`#version 300 es
precision highp float;
precision highp int;
precision highp sampler2D;
precision highp sampler2DShadow;
`+e+`
`,a=(g,f)=>{let v=i.createShader(g);return i.shaderSource(v,s+f),i.compileShader(v),v},c=i.createProgram(),u=a(i.VERTEX_SHADER,t),m=a(i.FRAGMENT_SHADER,r);return i.attachShader(c,u),i.attachShader(c,m),o.forEach((g,f)=>i.bindAttribLocation(c,f,g)),i.linkProgram(c),c._check=()=>{if(!i.getProgramParameter(c,i.LINK_STATUS)){let g=i.getShaderInfoLog(u)+`
`+i.getShaderInfoLog(m)+`
`+i.getProgramInfoLog(c);throw new Error("shader: "+g)}c._check=null},c.u=new Proxy({},{get:(g,f)=>f in g?g[f]:g[f]=i.getUniformLocation(c,f)}),c}function J(i,t){return t._check&&t._check(),i.useProgram(t),t.u}function G(i,t,r=i.ARRAY_BUFFER){let e=i.createBuffer();return r===i.ELEMENT_ARRAY_BUFFER&&i.bindVertexArray(null),i.bindBuffer(r,e),i.bufferData(r,t,i.STATIC_DRAW),e}function dt(i,t,r){let e=i.createVertexArray();i.bindVertexArray(e);for(let o of t)i.bindBuffer(i.ARRAY_BUFFER,o.buf),i.enableVertexAttribArray(o.loc),o.int?i.vertexAttribIPointer(o.loc,o.size,o.type,o.stride||0,o.off||0):i.vertexAttribPointer(o.loc,o.size,o.type||i.FLOAT,!!o.norm,o.stride||0,o.off||0),o.div&&i.vertexAttribDivisor(o.loc,o.div);return r&&i.bindBuffer(i.ELEMENT_ARRAY_BUFFER,r),i.bindVertexArray(null),e}function ct(i,t,r,e,o,s,a,c=i.LINEAR,u=i.CLAMP_TO_EDGE){let m=i.createTexture();return i.bindTexture(i.TEXTURE_2D,m),i.pixelStorei(i.UNPACK_ALIGNMENT,1),i.texImage2D(i.TEXTURE_2D,0,e,t,r,0,o,s,a||null),i.texParameteri(i.TEXTURE_2D,i.TEXTURE_MIN_FILTER,c),i.texParameteri(i.TEXTURE_2D,i.TEXTURE_MAG_FILTER,c),i.texParameteri(i.TEXTURE_2D,i.TEXTURE_WRAP_S,u),i.texParameteri(i.TEXTURE_2D,i.TEXTURE_WRAP_T,u),m}function Et(i,t,r){let e=i.createFramebuffer();return i.bindFramebuffer(i.FRAMEBUFFER,e),t&&i.framebufferTexture2D(i.FRAMEBUFFER,i.COLOR_ATTACHMENT0,i.TEXTURE_2D,t,0),r&&(r instanceof WebGLRenderbuffer?i.framebufferRenderbuffer(i.FRAMEBUFFER,i.DEPTH_ATTACHMENT,i.RENDERBUFFER,r):i.framebufferTexture2D(i.FRAMEBUFFER,i.DEPTH_ATTACHMENT,i.TEXTURE_2D,r,0)),t||(i.drawBuffers([i.NONE]),i.readBuffer(i.NONE)),i.bindFramebuffer(i.FRAMEBUFFER,null),e}var Gt={mul(i,t,r=new Float32Array(16)){for(let e=0;e<4;e++)for(let o=0;o<4;o++)r[e*4+o]=i[o]*t[e*4]+i[4+o]*t[e*4+1]+i[8+o]*t[e*4+2]+i[12+o]*t[e*4+3];return r},persp(i,t,r,e){let o=1/Math.tan(i/2),s=new Float32Array(16);return s[0]=o/t,s[5]=o,s[10]=(e+r)/(r-e),s[11]=-1,s[14]=2*e*r/(r-e),s},ortho(i,t,r,e,o,s){let a=new Float32Array(16);return a[0]=2/(t-i),a[5]=2/(e-r),a[10]=-2/(s-o),a[12]=-(t+i)/(t-i),a[13]=-(e+r)/(e-r),a[14]=-(s+o)/(s-o),a[15]=1,a},look(i,t,r){let e=i[0]-t[0],o=i[1]-t[1],s=i[2]-t[2],a=Math.hypot(e,o,s);e/=a,o/=a,s/=a;let c=r[1]*s-r[2]*o,u=r[2]*e-r[0]*s,m=r[0]*o-r[1]*e;a=Math.hypot(c,u,m)||1,c/=a,u/=a,m/=a;let g=o*m-s*u,f=s*c-e*m,v=e*u-o*c;return new Float32Array([c,g,e,0,u,f,o,0,m,v,s,0,-(c*i[0]+u*i[1]+m*i[2]),-(g*i[0]+f*i[1]+v*i[2]),-(e*i[0]+o*i[1]+s*i[2]),1])}};function ie(i,t,r,e,o,s){let a=i[0]*t+i[4]*r+i[8]*e+i[12],c=i[1]*t+i[5]*r+i[9]*e+i[13],u=i[3]*t+i[7]*r+i[11]*e+i[15];return u<=1e-6?null:[(a/u*.5+.5)*o,(.5-c/u*.5)*s,u]}var Be=i=>[1,3,5].map(t=>parseInt(i.slice(t,t+2),16)/255);var Le=["#d1d1d6","#E8F1FA","#A8CDEF","#4F9BDB","#0A63B8","#062A5C"];async function ae(i){let t;for(let r=0;r<3;r++)try{let e=await fetch(i,r?{cache:"reload"}:void 0);if(!e.ok)throw new Error(i+" "+e.status);return await e.arrayBuffer()}catch(e){t=e,console.warn("retry",i,e.message)}throw t}async function Oe(i){let t=new Uint8Array(await ae(i));if(t[0]===31&&t[1]===139){let r=new Blob([t]).stream().pipeThrough(new DecompressionStream("gzip"));t=new Uint8Array(await new Response(r).arrayBuffer())}return t}function ze(i){let r=new DataView(i.buffer,i.byteOffset,i.byteLength).getUint32(4,!0),e=JSON.parse(new TextDecoder().decode(i.subarray(8,8+r))),o=8+r;o+=(4-o%4)%4;let s=i.buffer.slice(i.byteOffset+o,i.byteOffset+i.byteLength),a={};for(let[m,[g,f,v]]of Object.entries(e.buffers))if(g==="u8")a[m]=new Uint8Array(s,f,v);else if(g==="u16")a[m]=new Uint16Array(s,f,v);else if(g==="u32")a[m]=new Uint32Array(s,f,v);else if(g==="i16d"){let x=new Int16Array(s,f,v),h=new Int16Array(v),T=0,d=0;for(let y=0;y<v;y+=2)T=T+x[y]<<16>>16,d=d+x[y+1]<<16>>16,h[y]=T,h[y+1]=d;a[m]=h}else if(g==="i16d1"){let x=new Int16Array(s,f,v),h=new Uint16Array(v),T=0;for(let d=0;d<v;d++)T+=x[d],h[d]=T;a[m]=h}e.geo=a;let c=new Uint8Array(a.ring_pos.length/2),u=0;return a.ring_len.forEach((m,g)=>{c.fill(a.ring_id[g],u,u+m),u+=m}),a.vert_id=c,e}function Qt(i,t){let r=0;for(let e of i)t(r,e),r+=e}var Tt={int:i=>i==null?"No data":Math.round(i).toLocaleString("en-US"),usd:i=>i==null?"No data":"$"+Math.round(i).toLocaleString("en-US"),mi:i=>i==null?"No data":i.toFixed(1)+" mi"};function He(){async function t(o,s){let a=await createImageBitmap(new Blob([o],{type:"image/webp"}),{colorSpaceConversion:"none",premultiplyAlpha:"none"}),u=new OffscreenCanvas(s,s).getContext("2d",{willReadFrequently:!0});return u.drawImage(a,0,0),r(u.getImageData(0,0,s,s).data,s)}function r(o,s){let a=s*s,c=new Float32Array(a);for(let x=0;x<a;x++)c[x]=o[x*4]*256+o[x*4+1];let u=Math.round(s/64),m=new Float32Array(a),g=new Float32Array(a),f=2*u+1;for(let x=0;x<s;x++){let h=x*s,T=0;for(let d=-u;d<=u;d++)T+=c[h+Math.min(Math.max(d,0),s-1)];for(let d=0;d<s;d++)m[h+d]=T/f,T+=c[h+Math.min(d+u+1,s-1)]-c[h+Math.max(d-u,0)]}for(let x=0;x<s;x++){let h=0;for(let T=-u;T<=u;T++)h+=m[Math.min(Math.max(T,0),s-1)*s+x];for(let T=0;T<s;T++)g[T*s+x]=h/f,h+=m[Math.min(T+u+1,s-1)*s+x]-m[Math.max(T-u,0)*s+x]}let v=new Float32Array(a*2);for(let x=0;x<a;x++)v[x*2]=c[x],v[x*2+1]=c[x]-g[x];return{h:c,rg:v}}function e(o,s){let a=new Float32Array(s*s),c=43500/1609.344,u=o.map(f=>f.x),m=o.map(f=>f.y),g=u.length;for(let f=0;f<s;f++){let v=1-(f+.5)/s*2;for(let x=0;x<s;x++){let h=(x+.5)/s*2-1,T=1e9;for(let d=0;d<g;d++){let y=u[d]-h,z=m[d]-v,A=y*y+z*z;A<T&&(T=A)}a[f*s+x]=Math.sqrt(T)*c}}return a}return{dem:t,decode:r,dist:e}}var Ut=null,yo=0,se=new Map;function Eo(){if(Ut!==null)return Ut;try{if(typeof OffscreenCanvas>"u")throw new Error("no OffscreenCanvas");let i=`const W=(${He.toString()})();
onmessage=async(e)=>{const{id,op,args}=e.data;try{
 if(op==='dem'){const r=await W.dem(...args);postMessage({id,r},[r.h.buffer,r.rg.buffer]);}
 else{const r=W.dist(...args);postMessage({id,r},[r.buffer]);}
}catch(err){postMessage({id,err:String(err)});}};`;Ut=new Worker(URL.createObjectURL(new Blob([i],{type:"text/javascript"}))),Ut.onmessage=t=>{let r=se.get(t.data.id);se.delete(t.data.id),t.data.err?r.reject(new Error(t.data.err)):r.resolve(t.data.r)}}catch{Ut=!1}return Ut}function Ve(i,t,r=[]){let e=Eo();return e?new Promise((o,s)=>{let a=++yo;se.set(a,{resolve:o,reject:s}),e.postMessage({id:a,op:i,args:t},r)}):null}var We=He();async function Ge(i,t){let r=await ae(i);try{let a=await Ve("dem",[r.slice(0),t],[]);if(a)return a}catch(a){console.warn("worker dem failed, using main thread",a.message)}let e=await createImageBitmap(new Blob([r],{type:"image/webp"}),{colorSpaceConversion:"none",premultiplyAlpha:"none"}),s=Object.assign(document.createElement("canvas"),{width:t,height:t}).getContext("2d",{willReadFrequently:!0});return s.drawImage(e,0,0),We.decode(s.getImageData(0,0,t,t).data,t)}async function Xe(i,t){let r=i.map(e=>({x:e.x,y:e.y}));try{let e=await Ve("dist",[r,t]);if(e)return e}catch{}return We.dist(r,t)}var To=1609.344,$e=-.045,_o=.24,pt=`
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
`,he=`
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
`,pe=`
uniform vec3 uSun; uniform float uLight;
vec3 shade(vec3 base, vec3 n, float sh, float ao){
  float d = max(dot(n, uSun), 0.) * sh;
  vec3 sky = mix(vec3(.60,.605,.615), vec3(.74,.745,.755), n.z*.5 + .5);
  return base * (sky*ao*(0.6 + 0.4*uLight) + vec3(1.,.99,.97)*.36*d*uLight);
}
`,ce=pt+`
in vec2 aPos; uniform mat4 uVP; out vec2 vP; out vec3 vW;
void main(){ vP = aPos; vW = vec3(aPos, groundZ(aPos)); gl_Position = uVP * vec4(vW, 1.); }`,le=pt+he+pe+`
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
    float dm = distance(vP, c.xy) * ${(43500/To).toFixed(4)};   // miles
    float R = c.z;
    float edge = 1. - min(abs(dm - R)/(fwidth(dm)*1.5), 1.);
    float disk = (1. - smoothstep(R*.85, R, dm)) * .10;
    col = mix(col, vec3(1.), disk*c.w);
    col = mix(col, vec3(.016,.118,.259), clamp(edge*.75*c.w, 0., 1.));
  }
  col += gcol;
  o = vec4(col, clamp(glow, 0., 1.));
}`,Ye=pt+`
in vec2 aPos; in float aSide; in vec2 aN; uniform mat4 uVP; uniform float uBase;
out vec3 vW; out vec2 vN; out float vTop;
void main(){
  float top = groundZ(aPos);
  vW = vec3(aPos, mix(uBase, top, aSide)); vN = aN; vTop = top;
  gl_Position = uVP * vec4(vW, 1.);
}`,Ke=pt+pe+`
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
}`,Ro=`in vec2 aPos; uniform mat4 uVP; uniform float uZ; out vec3 vW;
void main(){ vW = vec3(aPos, uZ); gl_Position = uVP * vec4(vW, 1.); }`,Ao=he+`
in vec3 vW; out vec4 o; uniform vec3 uBg; uniform float uLight;
void main(){
  float r = length(vW.xy);
  vec2 g = abs(fract(vW.xy*4. + .5) - .5) / fwidth(vW.xy*4.);
  float grid = (1. - min(min(g.x, g.y), 1.)) * .05 * exp(-r*.35);
  float sh = mix(.82, 1., shadowAt(vW, 0.002));
  vec3 col = mix(uBg*sh, vec3(.80,.81,.83), grid*2.);
  o = vec4(col, 0.);
}`,de=pt+`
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
}`,Nt=pt+he+pe+`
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
}`,ue=pt+`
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
}`,Fo=pt+`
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
}`,ko=`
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
}`,So=pt+`in vec2 aPos; uniform mat4 uVP; uniform float uSize; uniform sampler2D uId;
void main(){ if (texture(uId, uvOf(aPos)).r < .002) { gl_Position = vec4(2.,2.,2.,1.); gl_PointSize = 0.; return; }
  gl_Position = uVP * vec4(aPos, groundZ(aPos) + .001, 1.); gl_Position.z -= .001*gl_Position.w; gl_PointSize = uSize; }`,Mo=`out vec4 o; uniform float uAlpha;
void main(){ vec2 q = gl_PointCoord*2. - 1.; float r = length(q);
  float a = 1. - smoothstep(.85, 1., r);
  vec3 c = r < .58 ? vec3(.114,.114,.122) : vec3(1.);
  o = vec4(c*a*uAlpha, a*uAlpha); if (a*uAlpha < .01) discard; }`,qe=pt+`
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
}`,je=`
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
}`,Do="in vec2 aPos; in float aId; flat out float vId; void main(){ vId = aId; gl_Position = vec4(aPos.x, -aPos.y, 0., 1.); }",Po="flat in float vId; out vec4 o; void main(){ o = vec4(vId/255., 1., 0., 1.); }",Jt="out vec2 vUv; void main(){ vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2); vUv = p; gl_Position = vec4(p*2. - 1., 0., 1.); }",Io=`in vec2 vUv; out vec4 o; uniform vec3 uBg; uniform float uLight;
void main(){ o = vec4(mix(uBg, vec3(1.), smoothstep(.35, 1., vUv.y)), 0.); }`,Uo=`in vec2 vUv; out vec4 o; uniform sampler2D uTex; uniform vec2 uTexel; uniform float uFirst;
vec3 s(vec2 uv){ vec4 c = texture(uTex, uv); return uFirst > .5 ? c.rgb*c.a : c.rgb; }
void main(){ vec2 h = uTexel*.5;
  vec3 c = s(vUv)*4. + s(vUv - h) + s(vUv + h) + s(vUv + vec2(h.x, -h.y)) + s(vUv - vec2(h.x, -h.y));
  o = vec4(c/8., 1.); }`,No=`in vec2 vUv; out vec4 o; uniform sampler2D uTex; uniform vec2 uTexel;
void main(){ vec2 h = uTexel*.5; vec3 c =
  texture(uTex, vUv + vec2(-h.x*2., 0.)).rgb + texture(uTex, vUv + vec2(-h.x, h.y)).rgb*2. +
  texture(uTex, vUv + vec2(0., h.y*2.)).rgb + texture(uTex, vUv + vec2(h.x, h.y)).rgb*2. +
  texture(uTex, vUv + vec2(h.x*2., 0.)).rgb + texture(uTex, vUv + vec2(h.x, -h.y)).rgb*2. +
  texture(uTex, vUv + vec2(0., -h.y*2.)).rgb + texture(uTex, vUv + vec2(-h.x, -h.y)).rgb*2.;
  o = vec4(c/12., 1.); }`,Co=`in vec2 vUv; out vec4 o; uniform sampler2D uScene, uBloom; uniform float uBloomK, uFade, uTime; uniform vec2 uRes;
void main(){
  vec3 c = texture(uScene, vUv).rgb + texture(uBloom, vUv).rgb * uBloomK;
  vec2 q = vUv - .5; c *= 1. - dot(q, q)*.08;                       // faint vignette
  c = c / (1. + max(c - 1., 0.));                                    // soft shoulder for blown highlights
  float n = fract(sin(dot(vUv*uRes + fract(uTime)*91., vec2(12.9898, 78.233)))*43758.5453);
  c += (n - .5) / 160.;                                              // grain / dither (kills gradient banding)
  o = vec4(mix(vec3(.961,.961,.969), c, uFade), 1.);
}`,Ze=[.961,.961,.969],fe=[.016,.118,.259],te=class{constructor(t,r,e){this.canvas=t,this.doc=r,this.opts=e;let o=t.getContext("webgl2",{antialias:!1,alpha:!1,depth:!1,stencil:!1,premultipliedAlpha:!1,powerPreference:"high-performance",preserveDrawingBuffer:!1,failIfMajorPerformanceCaveat:!e.force});if(!o)throw new Error("webgl2");let s=o.getExtension("WEBGL_debug_renderer_info"),a=s?String(o.getParameter(s.UNMASKED_RENDERER_WEBGL)):"";if(this.rendererName=a,!e.force&&/swiftshader|llvmpipe|softpipe|software|basic render/i.test(a))throw new Error("software renderer: "+a);this.gl=o,o.getExtension("KHR_parallel_shader_compile"),this.tier=e.tier;let c=this.tier==="high"?`#define HQ
`:"",u=(T,d,y,z)=>()=>Ce(o,T,d,c+(y||""),z||[]),m=["aPos"],g=["aPos","aSide","aN"],f=["aPos","aId","aSide","aN"],v=["aLocal","aSide","aNrm","aInst"],x=["aCorner","aA","aB","aId","aT"],h=["aCorner","aBase","aIdx"];this.defs={idmap:u(Do,Po,"",["aPos","aId"]),terrain:u(ce,le,"",m),terrainDepth:u(ce,le,"#define DEPTH",m),skirt:u(Ye,Ke,"",g),skirtDepth:u(Ye,Ke,"#define DEPTH",g),floor:u(Ro,Ao,"",m),line:u(Fo,ko,"",x),bg:u(Jt,Io),down:u(Jt,Uo),up:u(Jt,No),comp:u(Jt,Co),column:u(ue,Nt,"",v),columnDepth:u(ue,Nt,"#define DEPTH",v),point:u(So,Mo,"",m),glow:u(qe,je,"",h),terrainPick:u(ce,le,"#define PICK",m),columnPick:u(ue,Nt,"#define PICK",v),glowPick:u(qe,je,"#define PICK",h),prism:u(de,Nt,"",f),prismPick:u(de,Nt,"#define PICK",f),prismDepth:u(de,Nt,"#define DEPTH",f)},this.p=new Proxy({},{get:(T,d)=>T[d]||(T[d]=this.defs[d]())}),this.warm=new Set,this.emptyVao=o.createVertexArray(),this.state={light:1,sunAz:315,sunAlt:32,drape:0,sonar:0,rise:0,exag:1,roads:1,stores:0,arcs:0,cand:new Float32Array(10),focus:0,extrude:0,hover:-1,sel:-1,fade:1,bloom:0},this.colRad=.0105,this.E=4,this.shadowDirty=!0,this.scale=1,this.pick={pending:null,result:-1}}build(){let t=this.gl,r=this.doc.geo,e=this.doc,o=128;this.tractData=new Float32Array(o*4),this.colorData=new Uint8Array(o*4),this.tractTex=ct(t,o,1,t.RGBA32F,t.RGBA,t.FLOAT,null,t.NEAREST),this.colorTex=ct(t,o,2,t.RGBA8,t.RGBA,t.UNSIGNED_BYTE,null,t.NEAREST),this.focusData=new Uint8Array(o*4).fill(255),t.texSubImage2D(t.TEXTURE_2D,0,0,1,o,1,t.RGBA,t.UNSIGNED_BYTE,this.focusData),this.setTractValues();let s=G(t,r.ring_pos),a=G(t,r.vert_id),c=G(t,r.tri_idx,t.ELEMENT_ARRAY_BUFFER);this.nTri=r.tri_idx.length,this.topsVao=dt(t,[{buf:s,loc:0,size:2,type:t.SHORT,norm:!0},{buf:a,loc:1,size:1,type:t.UNSIGNED_BYTE}],c);let u=r.ring_pos,m=32767,g=[],f=[],v=0;Qt(r.ring_len,(w,D)=>{for(let k=0;k<D;k++){let L=w+k,j=w+(k+1)%D,V=u[L*2]/m,$=u[L*2+1]/m,O=u[j*2]/m,I=u[j*2+1]/m,U=I-$,Y=-(O-V),W=Math.hypot(U,Y)||1;U/=W,Y/=W;let C=r.vert_id[L];g.push(V,$,C,0,U,Y,O,I,C,0,U,Y,V,$,C,1,U,Y,O,I,C,1,U,Y),f.push(v,v+1,v+2,v+2,v+1,v+3),v+=4}});let x=G(t,new Float32Array(g));this.wallsVao=dt(t,[{buf:x,loc:0,size:2,stride:24,off:0},{buf:x,loc:1,size:1,stride:24,off:8},{buf:x,loc:2,size:1,stride:24,off:12},{buf:x,loc:3,size:2,stride:24,off:16}],G(t,new Uint32Array(f),t.ELEMENT_ARRAY_BUFFER)),this.nWall=f.length;let h=[];for(let w=0;w<6;w++){let D=w/6*Math.PI*2+Math.PI/6,k=(w+1)/6*Math.PI*2+Math.PI/6,L=(D+k)/2,j=Math.cos(D),V=Math.sin(D),$=Math.cos(k),O=Math.sin(k),I=Math.cos(L),U=Math.sin(L);h.push(j,V,0,I,U,0,$,O,0,I,U,0,j,V,1,I,U,0,j,V,1,I,U,0,$,O,0,I,U,0,$,O,1,I,U,0),h.push(0,0,1,0,0,1,j,V,1,0,0,1,$,O,1,0,0,1)}let T=G(t,new Float32Array(h)),d=e.tracts.filter(w=>w.h>0||w.h2>0).flatMap(w=>[w.cx,w.cy,w.id]);this.nCol=d.length/3,this.colVao=dt(t,[{buf:T,loc:0,size:2,stride:24,off:0},{buf:T,loc:1,size:1,stride:24,off:8},{buf:T,loc:2,size:3,stride:24,off:12},{buf:G(t,new Float32Array(d)),loc:3,size:3,div:1}]),this.nColVerts=h.length/6;let y=this.tier==="low"?192:this.tier==="mid"?288:400,z=new Float32Array((y+1)*(y+1)*2);for(let w=0,D=0;w<=y;w++)for(let k=0;k<=y;k++)z[D++]=k/y*2-1,z[D++]=w/y*2-1;let A=new Uint32Array(y*y*6);for(let w=0,D=0;w<y;w++)for(let k=0;k<y;k++){let L=w*(y+1)+k,j=L+1,V=L+y+1,$=V+1;A[D++]=L,A[D++]=j,A[D++]=V,A[D++]=V,A[D++]=j,A[D++]=$}this.gridN=y,this.gridIdx=A,this.gridIbo=G(t,A,t.ELEMENT_ARRAY_BUFFER),this.terrainVao=dt(t,[{buf:G(t,z),loc:0,size:2}],this.gridIbo),this.nGrid=A.length;let tt=[],st=[],ut=0;Qt(r.isl_len,(w,D)=>{let k=r.isl_pos;for(let L=0;L<D;L++){let j=w+L,V=w+(L+1)%D,$=k[j*2]/m,O=k[j*2+1]/m,I=k[V*2]/m,U=k[V*2+1]/m,Y=U-O,W=-(I-$),C=Math.hypot(Y,W)||1;Y/=C,W/=C,tt.push($,O,0,Y,W,I,U,0,Y,W,$,O,1,Y,W,I,U,1,Y,W),st.push(ut,ut+1,ut+2,ut+2,ut+1,ut+3),ut+=4}});let Mt=G(t,new Float32Array(tt));this.skirtVao=dt(t,[{buf:Mt,loc:0,size:2,stride:20,off:0},{buf:Mt,loc:1,size:1,stride:20,off:8},{buf:Mt,loc:2,size:2,stride:20,off:12}],G(t,new Uint32Array(st),t.ELEMENT_ARRAY_BUFFER)),this.nSkirt=st.length,this.floorVao=dt(t,[{buf:G(t,new Float32Array([-8,-8,8,-8,-8,8,8,8])),loc:0,size:2}]),this.cornerBuf=G(t,new Float32Array([0,-1,1,-1,0,1,1,1]));let et=(w,D,k,L)=>{let j=[];return Qt(D,(V,$)=>{if(L&&!L(V))return;let I=k!==null?$:$-1;for(let U=0;U<I;U++){let Y=V+U,W=V+(U+1)%$;j.push(w[Y*2]/m,w[Y*2+1]/m,0,w[W*2]/m,w[W*2+1]/m,0,k?k(Y):0,0,0)}}),new Float32Array(j)};this.lines={tract:this.lineSet(et(u,r.ring_len,w=>r.vert_id[w])),roads1:this.lineSet(et(r.road_pos,r.road_len,null,(()=>{let w=new Set,D=0;return r.road_len.forEach((k,L)=>{r.road_cls[L]===1&&w.add(D),D+=k}),k=>w.has(k)})())),roads2:this.lineSet(et(r.road_pos,r.road_len,null,(()=>{let w=new Set,D=0;return r.road_len.forEach((k,L)=>{r.road_cls[L]!==1&&w.add(D),D+=k}),k=>w.has(k)})())),county:this.lineSet(et(r.cl_pos,r.cl_len,null)),edge:this.lineSet(et(r.isl_pos,r.isl_len,()=>0))},this.storeVao=dt(t,[{buf:G(t,new Float32Array(e.stores.flatMap(w=>[w.x,w.y]))),loc:0,size:2}]),this.nStores=e.stores.length;let q=e.candidates.slice(0,10);this.nCand=q.length;let it=G(t,new Float32Array(q.flatMap((w,D)=>[w.x,w.y,0,D])));this.glowVao=dt(t,[{buf:this.cornerQuad(),loc:0,size:2},{buf:it,loc:1,size:3,stride:16,div:1},{buf:it,loc:2,size:1,stride:16,off:12,div:1}]),this.arcSet=null,this.fullscreen()}cornerQuad(){return this._cq||(this._cq=G(this.gl,new Float32Array([-1,-1,1,-1,-1,1,1,1])))}lineSet(t){let r=this.gl,e=G(r,t);return{vao:dt(r,[{buf:this.cornerBuf,loc:0,size:2},{buf:e,loc:1,size:3,stride:36,off:0,div:1},{buf:e,loc:2,size:3,stride:36,off:12,div:1},{buf:e,loc:3,size:1,stride:36,off:24,div:1},{buf:e,loc:4,size:2,stride:36,off:28,div:1}]),n:t.length/9,buf:e}}setTractValues(){let t=this.gl;for(let r of this.doc.tracts){let e=r.id*4;this.tractData[e]=r.h||0,this.tractData[e+1]=r.emax,this.tractData[e+2]=0,this.tractData[e+3]=r.cls;let o=Be(Le[r.cls]);this.colorData[e]=o[0]*255,this.colorData[e+1]=o[1]*255,this.colorData[e+2]=o[2]*255}this.setMetric(this.metric||1)}styleColumns(t){for(let e of this.doc.tracts){let o=t===2?e.veh_uncert?170:e.veh_flag?255:85:e.la_uncert?170:255;this.colorData[e.id*4+3]=o}let r=this.gl;r.bindTexture(r.TEXTURE_2D,this.colorTex),r.texSubImage2D(r.TEXTURE_2D,0,0,0,128,1,r.RGBA,r.UNSIGNED_BYTE,this.colorData)}uploadTract(){let t=this.gl;t.bindTexture(t.TEXTURE_2D,this.tractTex),t.texSubImage2D(t.TEXTURE_2D,0,0,0,128,1,t.RGBA,t.FLOAT,this.tractData),this.shadowDirty=!0}setMetric(t){this.metric=t;for(let r of this.doc.tracts)this.tractData[r.id*4]=(t===2?r.h2:r.h)||0;this.uploadTract(),this.styleColumns(t)}setFocus(t){if(this.focusData.fill(t?0:255),t)for(let e of t)this.focusData[e*4]=255;let r=this.gl;r.bindTexture(r.TEXTURE_2D,this.colorTex),r.texSubImage2D(r.TEXTURE_2D,0,0,1,128,1,r.RGBA,r.UNSIGNED_BYTE,this.focusData),this.shadowDirty=!0}setStagger(t,r){let e=0,o=this.doc.tracts.map(s=>{let a=Math.hypot(s.cx-t,s.cy-r);return e=Math.max(e,a),a});this.doc.tracts.forEach((s,a)=>{this.tractData[s.id*4+2]=o[a]/e}),this.uploadTract()}async loadDem(t,r){let e=this.gl,{h:o,rg:s}=await Ge(t,r),a=ct(e,r,r,e.RG16F,e.RG,e.FLOAT,s,e.LINEAR);this.demTex&&e.deleteTexture(this.demTex),this.demTex=a,this.demSize=r,this.heights=o,this.shadowDirty=!0}heightAt(t,r){let e=this.demSize,o=this.heights,s=(.5+.5*t)*e-.5,a=(.5-.5*r)*e-.5,c=Math.max(0,Math.min(e-2,Math.floor(s))),u=Math.max(0,Math.min(e-2,Math.floor(a))),m=Math.min(Math.max(s-c,0),1),g=Math.min(Math.max(a-u,0),1),f=o[u*e+c],v=o[u*e+c+1],x=o[(u+1)*e+c],h=o[(u+1)*e+c+1];return(f*(1-m)+v*m)*(1-g)+(x*(1-m)+h*m)*g}zm(){return this.E*this.state.exag/43500}groundZ(t,r){return this.heightAt(t,r)*this.zm()}buildIdMap(){let t=this.gl,r=this.doc.geo,e=this.tier==="low"?1024:2048;this.idTex=ct(t,e,e,t.RG8,t.RG,t.UNSIGNED_BYTE,null,t.NEAREST);let o=Et(t,this.idTex);t.bindFramebuffer(t.FRAMEBUFFER,o),t.viewport(0,0,e,e),t.clearColor(0,0,0,0),t.clear(t.COLOR_BUFFER_BIT);let s=J(t,this.p.idmap);t.disable(t.DEPTH_TEST),t.disable(t.BLEND),t.colorMask(!0,!1,!1,!1),t.bindVertexArray(this.topsVao),t.drawElements(t.TRIANGLES,this.nTri,t.UNSIGNED_SHORT,0);let a=dt(t,[{buf:G(t,r.lake_pos),loc:0,size:2,type:t.SHORT,norm:!0}],G(t,r.lake_idx,t.ELEMENT_ARRAY_BUFFER));t.colorMask(!1,!0,!1,!1),t.bindVertexArray(a),t.vertexAttrib1f(1,0),t.drawElements(t.TRIANGLES,r.lake_idx.length,t.UNSIGNED_SHORT,0),t.colorMask(!0,!0,!0,!0),t.bindVertexArray(null);let c=128,u=ct(t,c,c,t.RG8,t.RG,t.UNSIGNED_BYTE,null,t.NEAREST),m=Et(t,u);t.bindFramebuffer(t.FRAMEBUFFER,m),t.viewport(0,0,c,c),t.clear(t.COLOR_BUFFER_BIT),t.colorMask(!0,!1,!1,!1),t.bindVertexArray(this.topsVao),t.drawElements(t.TRIANGLES,this.nTri,t.UNSIGNED_SHORT,0),t.colorMask(!0,!0,!0,!0);let g=new Uint8Array(c*c*4);t.readPixels(0,0,c,c,t.RGBA,t.UNSIGNED_BYTE,g),t.bindFramebuffer(t.FRAMEBUFFER,null),t.deleteFramebuffer(o),t.deleteFramebuffer(m),t.deleteTexture(u);let f=new Uint8Array(c*c);for(let d=0;d<c;d++)for(let y=0;y<c;y++)if(g[(d*c+y)*4])for(let z=-1;z<=1;z++)for(let A=-1;A<=1;A++){let tt=y+A,st=d+z;tt>=0&&st>=0&&tt<c&&st<c&&(f[st*c+tt]=1)}let v=this.gridN,x=this.gridIdx,h=new Uint32Array(x.length),T=0;for(let d=0;d<v;d++){let y=Math.floor((1-((d+.5)/v*2-1))*.5*c)*c;for(let z=0;z<v;z++){if(!f[y+Math.floor((z+.5)/v*c)])continue;let A=(d*v+z)*6;for(let tt=0;tt<6;tt++)h[T++]=x[A+tt]}}t.bindVertexArray(this.terrainVao),t.bindBuffer(t.ELEMENT_ARRAY_BUFFER,this.gridIbo),t.bufferData(t.ELEMENT_ARRAY_BUFFER,h.subarray(0,T),t.STATIC_DRAW),t.bindVertexArray(null),this.nGrid=T,this.gridIdx=null}async buildDistField(){let r=await Xe(this.doc.stores,256);this.distTex=ct(this.gl,256,256,this.gl.R16F,this.gl.RED,this.gl.FLOAT,r,this.gl.LINEAR)}async ready(t=400){let r=this.gl,e=r.getExtension("KHR_parallel_shader_compile"),o=()=>new Promise(a=>window.scheduler&&scheduler.yield?scheduler.yield().then(a):setTimeout(a,0)),s=["idmap","terrain","skirt","floor","bg","line","comp"];for(let a of s)this.p[a],await o();if(e){let a=performance.now();for(;performance.now()-a<t&&!s.every(c=>r.getProgramParameter(this.p[c],e.COMPLETION_STATUS_KHR));)await new Promise(c=>requestAnimationFrame(c))}for(let a of s)this.warmOne(a),await o()}warmOne(t){let r=this.p[t];r._check&&r._check(),this.warm.add(t)}async warmRest(t){let r=["terrainDepth","skirtDepth","point","glow","column","columnDepth","terrainPick","columnPick","glowPick","prism","prismDepth","prismPick","down","up"],e=()=>new Promise(o=>window.requestIdleCallback?requestIdleCallback(o,{timeout:120}):setTimeout(o,16));for(let o of r)this.warm.has(o)||(await e(),this.warmOne(o),(o==="skirtDepth"||o==="columnDepth"||o==="prismDepth")&&(this.shadowDirty=!0),t&&t(o))}setArcs(t){let r=[];for(let e of t){let o=this.groundZ(e.x0,e.y0),s=this.groundZ(e.x1,e.y1),a=Math.hypot(e.x1-e.x0,e.y1-e.y0),c=.04+a*.45,u=28,m=e.x0,g=e.y0,f=o;for(let v=1;v<=u;v++){let x=v/u,h=e.x0+(e.x1-e.x0)*x,T=e.y0+(e.y1-e.y0)*x,d=o+(s-o)*x+4*c*x*(1-x);r.push(m,g,f,h,T,d,e.cand,(v-1)/u,x),m=h,g=T,f=d}}this.arcSet&&this.gl.deleteVertexArray(this.arcSet.vao),this.arcSet=r.length?this.lineSet(new Float32Array(r)):null}fullscreen(){let t=this.gl;this.msaa=this.tier==="high"?Math.min(4,t.getParameter(t.MAX_SAMPLES)):0,this.shadowSize=this.tier==="low"?1024:2048,this.shadowTex=ct(t,this.shadowSize,this.shadowSize,t.DEPTH_COMPONENT24,t.DEPTH_COMPONENT,t.UNSIGNED_INT,null,t.LINEAR),t.texParameteri(t.TEXTURE_2D,t.TEXTURE_COMPARE_MODE,t.COMPARE_REF_TO_TEXTURE),t.texParameteri(t.TEXTURE_2D,t.TEXTURE_COMPARE_FUNC,t.LEQUAL),this.shadowFbo=Et(t,null,this.shadowTex),this.pickTex=ct(t,1,1,t.RGBA8,t.RGBA,t.UNSIGNED_BYTE,null,t.NEAREST);let r=t.createRenderbuffer();t.bindRenderbuffer(t.RENDERBUFFER,r),t.renderbufferStorage(t.RENDERBUFFER,t.DEPTH_COMPONENT24,1,1),this.pickFbo=Et(t,this.pickTex,r),this.pbo=t.createBuffer(),t.bindBuffer(t.PIXEL_PACK_BUFFER,this.pbo),t.bufferData(t.PIXEL_PACK_BUFFER,4,t.STREAM_READ),t.bindBuffer(t.PIXEL_PACK_BUFFER,null),this.W=0,this.H=0}resize(t,r){let e=this.gl;if(t===this.W&&r===this.H)return;this.W=t,this.H=r;let o=(u,m)=>{this[u]&&m.call(e,this[u])};o("sceneTex",e.deleteTexture),o("sceneFbo",e.deleteFramebuffer),o("msFbo",e.deleteFramebuffer),o("msColor",e.deleteRenderbuffer),o("depthRb",e.deleteRenderbuffer),this.sceneTex=ct(e,t,r,e.RGBA8,e.RGBA,e.UNSIGNED_BYTE,null,e.LINEAR),this.depthRb=e.createRenderbuffer(),e.bindRenderbuffer(e.RENDERBUFFER,this.depthRb),this.msaa?(e.renderbufferStorageMultisample(e.RENDERBUFFER,this.msaa,e.DEPTH_COMPONENT24,t,r),this.msColor=e.createRenderbuffer(),e.bindRenderbuffer(e.RENDERBUFFER,this.msColor),e.renderbufferStorageMultisample(e.RENDERBUFFER,this.msaa,e.RGBA8,t,r),this.msFbo=e.createFramebuffer(),e.bindFramebuffer(e.FRAMEBUFFER,this.msFbo),e.framebufferRenderbuffer(e.FRAMEBUFFER,e.COLOR_ATTACHMENT0,e.RENDERBUFFER,this.msColor),e.framebufferRenderbuffer(e.FRAMEBUFFER,e.DEPTH_ATTACHMENT,e.RENDERBUFFER,this.depthRb),this.sceneFbo=Et(e,this.sceneTex)):(e.renderbufferStorage(e.RENDERBUFFER,e.DEPTH_COMPONENT24,t,r),this.sceneFbo=Et(e,this.sceneTex,this.depthRb)),(this.bloomTex||[]).forEach(u=>e.deleteTexture(u)),(this.bloomFbo||[]).forEach(u=>e.deleteFramebuffer(u)),this.bloomTex=[],this.bloomFbo=[],this.bloomSz=[];let s=t,a=r,c=this.tier==="low"?3:5;for(let u=0;u<c;u++){s=Math.max(1,s>>1),a=Math.max(1,a>>1);let m=ct(e,s,a,e.RGBA8,e.RGBA,e.UNSIGNED_BYTE,null,e.LINEAR);this.bloomTex.push(m),this.bloomFbo.push(Et(e,m)),this.bloomSz.push([s,a])}}sunDir(){let t=this.state,r=t.sunAz*Math.PI/180,e=t.sunAlt*Math.PI/180;return[Math.sin(r)*Math.cos(e),Math.cos(r)*Math.cos(e),Math.sin(e)]}sunVP(){let t=this.sunDir(),r=[0,0,.05],e=[r[0]+t[0]*3,r[1]+t[1]*3,r[2]+t[2]*3],o=Gt.look(e,r,Math.abs(t[2])>.99?[0,1,0]:[0,0,1]);return Gt.mul(Gt.ortho(-1.45,1.45,-1.45,1.45,.5,6),o)}bindCommon(t,r,e){let o=this.gl,s=this.state;o.activeTexture(o.TEXTURE0),o.bindTexture(o.TEXTURE_2D,this.demTex),o.uniform1i(t.uDem,0),o.activeTexture(o.TEXTURE1),o.bindTexture(o.TEXTURE_2D,this.tractTex),o.uniform1i(t.uTract,1),o.activeTexture(o.TEXTURE2),o.bindTexture(o.TEXTURE_2D,this.shadowTex),o.uniform1i(t.uShadow,2),o.activeTexture(o.TEXTURE3),o.bindTexture(o.TEXTURE_2D,this.colorTex),o.uniform1i(t.uColors,3),o.activeTexture(o.TEXTURE4),o.bindTexture(o.TEXTURE_2D,this.idTex),o.uniform1i(t.uId,4),o.activeTexture(o.TEXTURE5),o.bindTexture(o.TEXTURE_2D,this.distTex||this.distTex0||(this.distTex0=ct(o,1,1,o.R16F,o.RED,o.FLOAT,new Float32Array([99]),o.NEAREST))),o.uniform1i(t.uDist,5),o.uniform1f(t.uZm,this.zm()),o.uniform1f(t.uRise,s.rise),o.uniform1f(t.uHmax,_o*Math.max(s.exag,.02)),o.uniformMatrix4fv(t.uVP,!1,r),e&&o.uniform3fv(t.uEye,e),o.uniformMatrix4fv(t.uSunVP,!1,this.sunMat),o.uniform1f(t.uShadowTexel,1/this.shadowSize),o.uniform3fv(t.uSun,this.sunDir()),o.uniform1f(t.uLight,s.light),o.uniform1f(t.uHover,s.hover),o.uniform1f(t.uSel,s.sel),o.uniform1f(t.uTime,this.time),o.uniform1f(t.uBase,$e)}drawVolumes(t,r,e){let o=this.gl,s=this.state;if(s.rise<=0||!this.warm.has((s.extrude>.5?"prism":"column")+e))return;let a;s.extrude>.5?(a=J(o,this.p["prism"+e]),this.bindCommon(a,t,r),e==="Depth"&&(o.activeTexture(o.TEXTURE2),o.bindTexture(o.TEXTURE_2D,null)),o.uniform1f(a.uTop,0),o.bindVertexArray(this.wallsVao),o.drawElements(o.TRIANGLES,this.nWall,o.UNSIGNED_INT,0),o.uniform1f(a.uTop,1),o.bindVertexArray(this.topsVao),o.vertexAttrib1f(2,1),o.vertexAttrib2f(3,0,0),o.drawElements(o.TRIANGLES,this.nTri,o.UNSIGNED_SHORT,0)):this.nCol&&(a=J(o,this.p["column"+e]),this.bindCommon(a,t,r),e==="Depth"&&(o.activeTexture(o.TEXTURE2),o.bindTexture(o.TEXTURE_2D,null)),o.uniform1f(a.uTop,-1),o.uniform1f(a.uRad,this.colRad),o.uniform1f(a.uFocus,s.focus),o.bindVertexArray(this.colVao),o.drawArraysInstanced(o.TRIANGLES,0,this.nColVerts,this.nCol))}drawShadow(){let t=this.gl;if(this.sunMat=this.sunVP(),t.bindFramebuffer(t.FRAMEBUFFER,this.shadowFbo),t.viewport(0,0,this.shadowSize,this.shadowSize),t.enable(t.DEPTH_TEST),t.depthMask(!0),t.disable(t.BLEND),t.clear(t.DEPTH_BUFFER_BIT),!this.warm.has("terrainDepth")||!this.warm.has("skirtDepth")){this.shadowDirty=!1;return}let r=J(t,this.p.terrainDepth);this.bindCommon(r,this.sunMat),t.activeTexture(t.TEXTURE2),t.bindTexture(t.TEXTURE_2D,null),t.bindVertexArray(this.terrainVao),t.drawElements(t.TRIANGLES,this.nGrid,t.UNSIGNED_INT,0),r=J(t,this.p.skirtDepth),this.bindCommon(r,this.sunMat),t.activeTexture(t.TEXTURE2),t.bindTexture(t.TEXTURE_2D,null),t.bindVertexArray(this.skirtVao),t.drawElements(t.TRIANGLES,this.nSkirt,t.UNSIGNED_INT,0),this.drawVolumes(this.sunMat,null,"Depth"),this.shadowDirty=!1}drawLines(t,r,e,o,s={}){if(!t||!t.n)return;let a=this.gl,c=J(a,this.p.line);this.bindCommon(c,this.vp,this.eye),a.uniform2f(c.uRes,this.W/2,this.H/2),a.uniform1f(c.uMode,r),a.uniform1f(c.uLift,s.lift??6e-4),a.uniform1f(c.uWidth,o*this.pxScale),a.uniform4fv(c.uColor,e),a.uniform3fv(c.uHiColor,s.hi||[1,1,1]),a.uniform1f(c.uFlow,s.flow?1:0),a.uniform1f(c.uGlow,s.glow||0),a.uniform1fv(c.uCandOn,this.state.cand),s.hover||(a.uniform1f(c.uHover,-1),a.uniform1f(c.uSel,-1)),a.bindVertexArray(t.vao),a.drawArraysInstanced(a.TRIANGLE_STRIP,0,4,t.n)}drawSolids(t,r,e){let o=this.gl,s=this.state,a;if(o.enable(o.DEPTH_TEST),o.depthMask(!0),o.disable(o.BLEND),a=J(o,e?this.p.terrainPick:this.p.terrain),this.bindCommon(a,t,r),!e){o.uniform1f(a.uDemTexel,1/this.demSize),o.uniform1f(a.uEmin,this.doc.meta.emin);let c=(this.doc.meta.breaks||[1,2,5,10]).concat([0,0,0,0]).slice(0,4);o.uniform4fv(a.uBreaks,c),o.uniform1f(a.uDrape,s.drape),o.uniform1f(a.uSonar,s.sonar),o.uniform4fv(a.uCand,this.candUniform),o.uniform1i(a.uNC,this.nCand)}o.bindVertexArray(this.terrainVao),o.drawElements(o.TRIANGLES,this.nGrid,o.UNSIGNED_INT,0),this.drawVolumes(t,r,e?"Pick":""),e||(a=J(o,this.p.skirt),this.bindCommon(a,t,r),o.bindVertexArray(this.skirtVao),o.drawElements(o.TRIANGLES,this.nSkirt,o.UNSIGNED_INT,0))}render(t,r){let e=this.gl,o=this.state;this.time=r;let s=this.W,a=this.H;this.vp=t.vp,this.eye=t.eye,this.pxScale=this.pixelRatio*this.scale,this.candUniform=this.candUniform||new Float32Array(40),this.doc.candidates.slice(0,10).forEach((g,f)=>{this.candUniform.set([g.x,g.y,g.radius_mi||2,o.cand[f]],f*4)}),(this.shadowDirty||!this.sunMat)&&this.drawShadow(),e.bindFramebuffer(e.FRAMEBUFFER,this.msaa?this.msFbo:this.sceneFbo),e.viewport(0,0,s,a),e.clearColor(0,0,0,0),e.clearDepth(1),e.depthMask(!0),e.clear(e.COLOR_BUFFER_BIT|e.DEPTH_BUFFER_BIT),e.disable(e.DEPTH_TEST);let c=J(e,this.p.bg);e.uniform3fv(c.uBg,Ze),e.uniform1f(c.uLight,o.light),e.bindVertexArray(this.emptyVao),e.drawArrays(e.TRIANGLES,0,3),e.enable(e.DEPTH_TEST),c=J(e,this.p.floor),this.bindCommon(c,this.vp,this.eye),e.uniform1f(c.uZ,$e-.002),e.uniform3fv(c.uBg,Ze),e.bindVertexArray(this.floorVao),e.drawArrays(e.TRIANGLE_STRIP,0,4),this.drawSolids(this.vp,this.eye,!1),e.enable(e.BLEND),e.depthMask(!1),e.blendFuncSeparate(e.ONE,e.ONE_MINUS_SRC_ALPHA,e.ZERO,e.ONE);let u=this.lines;o.roads>0&&(this.drawLines(u.roads2,0,[.68,.68,.7,.5*o.roads],1.1),this.drawLines(u.roads1,0,[.56,.56,.58,.85*o.roads],2)),this.drawLines(u.tract,0,[1,1,1,.35+.4*o.drape],.9,{hover:!0,hi:fe}),this.drawLines(u.county,0,[.43,.43,.45,.9],2.2),o.rise>0&&o.extrude>.5&&this.drawLines(u.tract,1,[1,1,1,.9*Math.min(1,o.rise*2)],1,{hover:!0,hi:fe,lift:3e-4}),o.stores>0&&this.warm.has("point")&&(c=J(e,this.p.point),this.bindCommon(c,this.vp,this.eye),e.uniform1f(c.uSize,7*this.pxScale),e.uniform1f(c.uAlpha,o.stores),e.bindVertexArray(this.storeVao),e.drawArrays(e.POINTS,0,this.nStores)),this.arcSet&&o.arcs>0&&this.drawLines(this.arcSet,2,[...fe,.95*o.arcs],2.6,{flow:!0}),this.nCand&&this.warm.has("glow")&&(c=J(e,this.p.glow),this.bindCommon(c,this.vp,this.eye),e.uniform1fv(c.uCandOn,o.cand),e.bindVertexArray(this.glowVao),e.uniform1f(c.uKind,0),e.uniform1f(c.uH,.165),e.uniform1f(c.uW,.012),e.drawArraysInstanced(e.TRIANGLE_STRIP,0,4,this.nCand),e.uniform1f(c.uKind,1),e.uniform1f(c.uW,.022),e.drawArraysInstanced(e.TRIANGLE_STRIP,0,4,this.nCand)),e.disable(e.BLEND),e.depthMask(!0),this.msaa&&(e.bindFramebuffer(e.READ_FRAMEBUFFER,this.msFbo),e.bindFramebuffer(e.DRAW_FRAMEBUFFER,this.sceneFbo),e.blitFramebuffer(0,0,s,a,0,0,s,a,e.COLOR_BUFFER_BIT,e.NEAREST)),e.disable(e.DEPTH_TEST),e.bindVertexArray(this.emptyVao);let m=this.bloomTex.length;if(o.bloom>0&&this.warm.has("up")){c=J(e,this.p.down);let g=this.sceneTex,f=s,v=a;for(let x=0;x<m;x++)e.bindFramebuffer(e.FRAMEBUFFER,this.bloomFbo[x]),e.viewport(0,0,this.bloomSz[x][0],this.bloomSz[x][1]),e.activeTexture(e.TEXTURE0),e.bindTexture(e.TEXTURE_2D,g),e.uniform1i(c.uTex,0),e.uniform2f(c.uTexel,1/f,1/v),e.uniform1f(c.uFirst,x===0?1:0),e.drawArrays(e.TRIANGLES,0,3),g=this.bloomTex[x],[f,v]=this.bloomSz[x];c=J(e,this.p.up),e.enable(e.BLEND),e.blendFunc(e.ONE,e.ONE);for(let x=m-1;x>0;x--)e.bindFramebuffer(e.FRAMEBUFFER,this.bloomFbo[x-1]),e.viewport(0,0,this.bloomSz[x-1][0],this.bloomSz[x-1][1]),e.bindTexture(e.TEXTURE_2D,this.bloomTex[x]),e.uniform1i(c.uTex,0),e.uniform2f(c.uTexel,1/this.bloomSz[x][0],1/this.bloomSz[x][1]),e.drawArrays(e.TRIANGLES,0,3);e.disable(e.BLEND)}e.bindFramebuffer(e.FRAMEBUFFER,null),e.viewport(0,0,this.canvas.width,this.canvas.height),c=J(e,this.p.comp),e.activeTexture(e.TEXTURE0),e.bindTexture(e.TEXTURE_2D,this.sceneTex),e.uniform1i(c.uScene,0),e.activeTexture(e.TEXTURE1),e.bindTexture(e.TEXTURE_2D,this.bloomTex[0]),e.uniform1i(c.uBloom,1),e.uniform1f(c.uBloomK,o.bloom>0?.85*o.bloom:0),e.uniform1f(c.uFade,o.fade),e.uniform1f(c.uTime,r),e.uniform2f(c.uRes,s,a),e.drawArrays(e.TRIANGLES,0,3),this.resolvePick()}requestPick(t,r,e){if(this.pick.fence||!this.warm.has("terrainPick")||!this.warm.has("glowPick"))return!1;let o=this.gl,s=this.canvas.clientWidth,a=this.canvas.clientHeight,c=t/s*2-1,u=1-r/a*2,m=s,g=a,f=new Float32Array([m,0,0,0,0,g,0,0,0,0,1,0,-c*m,-u*g,0,1]),v=Gt.mul(f,e.vp);if(o.bindFramebuffer(o.FRAMEBUFFER,this.pickFbo),o.viewport(0,0,1,1),o.clearColor(0,0,0,0),o.clear(o.COLOR_BUFFER_BIT|o.DEPTH_BUFFER_BIT),this.drawSolids(v,e.eye,!0),this.nCand){let x=J(o,this.p.glowPick);this.bindCommon(x,v,e.eye),o.uniform1fv(x.uCandOn,this.state.cand),o.bindVertexArray(this.glowVao),o.uniform1f(x.uKind,0),o.uniform1f(x.uH,.165),o.uniform1f(x.uW,.02),o.drawArraysInstanced(o.TRIANGLE_STRIP,0,4,this.nCand)}return o.bindBuffer(o.PIXEL_PACK_BUFFER,this.pbo),o.readPixels(0,0,1,1,o.RGBA,o.UNSIGNED_BYTE,0),o.bindBuffer(o.PIXEL_PACK_BUFFER,null),o.bindFramebuffer(o.FRAMEBUFFER,null),this.pick.fence=o.fenceSync(o.SYNC_GPU_COMMANDS_COMPLETE,0),o.flush(),!0}resolvePick(){let t=this.gl,r=this.pick.fence;if(!r||t.clientWaitSync(r,0,0)===t.TIMEOUT_EXPIRED)return;t.deleteSync(r),this.pick.fence=null;let o=new Uint8Array(4);t.bindBuffer(t.PIXEL_PACK_BUFFER,this.pbo),t.getBufferSubData(t.PIXEL_PACK_BUFFER,0,o),t.bindBuffer(t.PIXEL_PACK_BUFFER,null),this.pick.result=o[3]?o[0]:0,this.onPick&&this.onPick(this.pick.result)}};var Qe=`/* 3D view chrome, scoped to .n3d (house style v2, MAP_STYLE.md \xA70 \xA75 \xA76 \xA710).
   The page shell can move it clear of its own UI with two variables on the container:
   --n3d-top (default 64px: below the 2D|3D switch) and --n3d-bottom (default 18px: above a bottom sheet). */
.n3d{--n-navy:var(--navy,#041E42);--n-blue:var(--blue,#0071CE);--n-sun:var(--sun,#FFC220);--n-muted:#6E6E73;--n-hair:var(--hair,rgba(0,0,0,.10));
  --n-glass:rgba(255,255,255,.72);--n-shadow:0 1px 2px rgba(4,30,66,.06),0 8px 28px rgba(4,30,66,.12);--n-ease:var(--ease,cubic-bezier(.25,.1,.25,1));
  --n-top:var(--n3d-top,64px);--n-bottom:var(--n3d-bottom,18px);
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
.n3d .row{display:flex;gap:8px;align-items:center}
/* 3D options: a pill row top right, under the shell's switch */
.n3d [data-k=tools]{position:absolute;right:18px;top:var(--n-top);display:flex;gap:8px;z-index:6}
.n3d [data-k=more]{display:none}
/* chip stack bottom right: Tour, reset, help */
.n3d [data-k=chips]{position:absolute;right:18px;bottom:var(--n-bottom);display:flex;gap:8px;align-items:center;z-index:6}
.n3d [data-k=chips] .c:not(.ic){min-height:44px;padding:6px 16px;font-weight:600}
/* tour card and help popover sit above the chips, right-aligned (the shell's panel is on the left) */
.n3d [data-k=story],.n3d [data-k=help]{right:18px;bottom:calc(var(--n-bottom) + 56px);width:min(360px,calc(100% - 36px));padding:14px 16px 12px}
.n3d [data-k=help]{max-height:calc(100% - var(--n-top) - var(--n-bottom) - 72px);overflow:auto;font-size:13px;line-height:1.45}
.n3d [data-k=help] .row{justify-content:space-between;margin-bottom:6px;font-size:14px}
.n3d [data-k=help] dl{margin:0 0 10px;display:grid;grid-template-columns:auto 1fr;gap:4px 12px}
.n3d [data-k=help] dl+dl{padding-top:10px;border-top:1px solid var(--n-hair);margin-bottom:0}
.n3d [data-k=help] dt{font-weight:600}
.n3d [data-k=help] dd{margin:0}
.n3d [data-k=stepnum]{font-size:12px;color:var(--n-muted);font-variant-numeric:tabular-nums}
.n3d [data-k=steptitle]{font:600 18px/1.2 -apple-system,BlinkMacSystemFont,"SF Pro Display","Segoe UI Variable Display","Segoe UI",system-ui,sans-serif;letter-spacing:-.01em;margin:4px 0 6px}
.n3d [data-k=stepbody]{margin:0 0 10px;font-size:14px;max-height:9em;overflow-y:auto;overscroll-behavior:contain}
.n3d [data-k=dots]{display:flex;gap:6px;margin-left:auto}
.n3d [data-k=dots] button{width:8px;height:8px;border-radius:50%;border:0;padding:0;background:rgba(4,30,66,.18);cursor:pointer}
.n3d [data-k=dots] button[aria-current=step]{background:var(--n-blue)}
.n3d [data-k=story] .c{font-size:13px;padding:5px 12px;min-height:32px}
.n3d [data-k=next]{margin-left:auto}
/* first-visit hint */
.n3d [data-k=hint]{left:50%;bottom:calc(var(--n-bottom) + 64px);transform:translateX(-50%);padding:8px 14px;border-radius:980px;font-size:13px;white-space:nowrap;max-width:calc(100% - 16px);overflow:hidden;text-overflow:ellipsis;pointer-events:none;background:var(--n-navy)!important;color:#fff;border-color:var(--n-navy)}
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
.n3d [data-k=perfout]{left:50%;top:var(--n-top);transform:translateX(-50%);width:min(560px,calc(100% - 16px));padding:12px 14px;font-size:12.5px;max-height:calc(100% - var(--n-top) - 16px);overflow:auto;z-index:30}
.n3d [data-k=perfout] .c{font-size:12.5px;padding:4px 10px;min-height:30px;margin-top:6px}
.n3d [data-k=fps]{position:absolute;left:50%;bottom:4px;transform:translateX(-50%);font:12px ui-monospace,SFMono-Regular,Consolas,monospace;color:var(--n-muted);z-index:30}
/* legend rows the shell shows (legendHTML) */
.n3d-col{display:inline-block;flex:none;width:9px;height:16px;background:#041E42;border-top:3px solid #0071CE;border-radius:1px;margin:0 3.5px;vertical-align:-3px}
.n3d-col.n3d-hatch{background:repeating-linear-gradient(135deg,#041E42 0 2px,#fff 2px 4px);border-top:0;outline:1px solid #041E42}
.n3d-col.n3d-grey{background:#C9CDD3;border-top-color:#C9CDD3}
/* phones: options behind "\u22EF", panels full width */
@media (max-width:719px){
  .n3d [data-k=more]{display:block;position:absolute;right:8px;top:var(--n-top);z-index:7;width:44px;height:44px;padding:0;font-size:20px;line-height:1;font-weight:700}
  .n3d [data-k=tools]{display:none;right:8px;top:calc(var(--n-top) + 52px);flex-direction:column;align-items:stretch;gap:6px;padding:8px;background:var(--n-glass);-webkit-backdrop-filter:saturate(180%) blur(20px);backdrop-filter:saturate(180%) blur(20px);border:1px solid rgba(0,0,0,.08);border-radius:14px;box-shadow:var(--n-shadow);max-width:calc(100% - 16px)}
  .n3d.menu-open [data-k=tools]{display:flex}
  .n3d [data-k=tools] .c{text-align:left;min-height:44px;background:rgba(255,255,255,.85);box-shadow:none}
  .n3d [data-k=chips]{right:8px;gap:6px}
  .n3d [data-k=story],.n3d [data-k=help]{left:8px;right:8px;width:auto;bottom:calc(var(--n-bottom) + 52px);padding:9px 12px}
  .n3d [data-k=story]::before{content:"";display:block;width:36px;height:4px;border-radius:2px;background:rgba(4,30,66,.18);margin:-2px auto 6px}
  .n3d [data-k=steptitle]{font-size:16px;margin:2px 0 4px}
  .n3d [data-k=stepbody]{font-size:13px;max-height:7.6em;margin-bottom:8px}
  .n3d [data-k=help] dl{grid-template-columns:1fr;gap:0}
  .n3d [data-k=help] dd{margin-bottom:6px}
  .n3d [data-k=hint]{white-space:normal;text-align:center;width:calc(100% - 16px);border-radius:14px;bottom:calc(var(--n-bottom) + 56px)}
}
@media (prefers-reduced-motion:reduce){.n3d *{transition:none!important;animation:none!important}}
.n3d [data-k=hint],.n3d [data-k=perfout]{animation:none}
`;var eo=i=>i<.5?4*i*i*i:1-Math.pow(-2*i+2,3)/2,X=(i,t,r)=>Math.min(r,Math.max(t,i)),ee=(i,t,r)=>i+(t-i)*r,Lo=()=>new Promise(i=>window.scheduler&&scheduler.yield?scheduler.yield().then(i):setTimeout(i,0)),me=i=>new URL(i,import.meta.url).href,ve=class{constructor(){this.t=[0,.02,.03],this.d=2.7,this.yaw=.3,this.pitch=.9,this.fov=34*Math.PI/180,this.vel={yaw:0,pitch:0}}get(){return{t:[...this.t],d:this.d,yaw:this.yaw,pitch:this.pitch}}set(t){Object.assign(this,{t:[...t.t],d:t.d,yaw:t.yaw,pitch:t.pitch})}update(t){this.aspect=t;let r=Math.cos(this.pitch);this.f=[Math.sin(this.yaw)*r,Math.cos(this.yaw)*r,-Math.sin(this.pitch)];let e=[this.t[0]-this.f[0]*this.d,this.t[1]-this.f[1]*this.d,this.t[2]-this.f[2]*this.d],o=this.pitch>1.5?[Math.sin(this.yaw),Math.cos(this.yaw),0]:[0,0,1],s=this.f.map(d=>-d),a=[o[1]*s[2]-o[2]*s[1],o[2]*s[0]-o[0]*s[2],o[0]*s[1]-o[1]*s[0]],c=Math.hypot(...a);a=a.map(d=>d/c);let u=[s[1]*a[2]-s[2]*a[1],s[2]*a[0]-s[0]*a[2],s[0]*a[1]-s[1]*a[0]];this.axes={x:a,y:u,z:s};let m=new Float32Array([a[0],u[0],s[0],0,a[1],u[1],s[1],0,a[2],u[2],s[2],0,-(a[0]*e[0]+a[1]*e[1]+a[2]*e[2]),-(u[0]*e[0]+u[1]*e[1]+u[2]*e[2]),-(s[0]*e[0]+s[1]*e[1]+s[2]*e[2]),1]),g=Math.max(.004,this.d*.05),f=this.d*4+6,v=1/Math.tan(this.fov/2),x=1/(g-f),h=new Float32Array([v/t,0,0,0,0,v,0,0,0,0,(f+g)*x,-1,0,0,2*f*g*x,0]),T=new Float32Array(16);for(let d=0;d<4;d++)for(let y=0;y<4;y++){let z=0;for(let A=0;A<4;A++)z+=h[A*4+y]*m[d*4+A];T[d*4+y]=z}return this.vp=T,this.eye=e,this}ray(t,r){let e=Math.tan(this.fov/2),o=(t*2-1)*e*this.aspect,s=(1-r*2)*e,{x:a,y:c,z:u}=this.axes,m=[a[0]*o+c[0]*s-u[0],a[1]*o+c[1]*s-u[1],a[2]*o+c[2]*s-u[2]],g=Math.hypot(...m);return{o:this.eye,d:m.map(f=>f/g)}}};function Je(i,t){let r=t.yaw-i.yaw;r=Math.atan2(Math.sin(r),Math.cos(r));let e=Math.hypot(t.t[0]-i.t[0],t.t[1]-i.t[1]),o=Math.max(0,e*.9-Math.abs(t.d-i.d)*.5);return s=>{let a=eo(s);return{t:i.t.map((c,u)=>ee(c,t.t[u],a)),d:ee(i.d,t.d,a)+Math.sin(Math.PI*a)*o,yaw:i.yaw+r*a,pitch:ee(i.pitch,t.pitch,a)}}}var Oo=`
<canvas data-k="gl" tabindex="0"></canvas>
<div data-k="labels" aria-hidden="false"></div>
<div data-k="tools" role="toolbar" aria-label="3D view options">
  <button class="c" data-k="metric" type="button" aria-pressed="false">Height: no-car households</button>
  <button class="c" data-k="extrude" type="button" aria-pressed="false">Extrude tracts</button>
</div>
<button class="c" data-k="more" type="button" aria-expanded="false" aria-label="3D view options">\u22EF</button>
<div data-k="chips">
  <button class="c" data-k="tourbtn" type="button" aria-expanded="false">Tour</button>
  <button class="c ic" data-k="reset" type="button" aria-label="Reset view" title="Reset view">\u27F2</button>
  <button class="c ic" data-k="helpbtn" type="button" aria-expanded="false" aria-controls="n3d-help" aria-label="Controls help" title="Controls help">?</button>
</div>
<div data-k="hint" class="p" role="status" hidden></div>
<section data-k="help" id="n3d-help" class="p" hidden aria-label="How to use the 3D view"></section>
<section data-k="story" class="p" hidden aria-live="polite" aria-label="Tour">
  <div class="row"><span data-k="stepnum"></span><div data-k="dots"></div><button class="x" data-k="storyx" type="button" aria-label="Close the tour">\xD7</button></div>
  <h3 data-k="steptitle"></h3>
  <p data-k="stepbody"></p>
  <div class="row"><button class="c" data-k="prev" type="button">Back</button><button class="c pri" data-k="next" type="button">Next</button></div>
</section>
<div data-k="tip" class="p" hidden role="tooltip"></div>
<div data-k="perfout" class="p" hidden role="status"></div>
<div data-k="fps" hidden></div>`,to=!1;async function Jo(i,t={}){performance.mark("t:mount");let r=new URLSearchParams(location.search),e=r.has("perf"),o=!!t.reducedMotion||matchMedia("(prefers-reduced-motion: reduce)").matches,s=matchMedia("(pointer: coarse)").matches,a=()=>i.clientWidth<720,c=t.onSelect||(()=>{}),u=[],m=(n,l,p,E)=>{n.addEventListener(l,p,E),u.push(()=>n.removeEventListener(l,p,E))};if(!to){let n=document.createElement("style");n.dataset.n3d="",n.textContent=Qe,document.head.appendChild(n),to=!0}let g=document.createElement("div");g.className="n3d",g.innerHTML=Oo,i.appendChild(g);let f=n=>g.querySelector(`[data-k="${n}"]`),v=f("gl"),x=Oe(me("./data/scene.bin.gz")),h;try{h=new te(v,null,{tier:r.get("tier")||(s||a()?"mid":"high"),force:r.has("3d")})}catch{throw g.remove(),new Error("webgl")}let T=ze(await x);performance.mark("t:decoded"),h.doc=T,await Lo(),h.build(),performance.mark("t:scene");let d=new ve,y=h.state;h.pixelRatio=Math.min(devicePixelRatio||1,h.tier==="high"?2:1.5);let z=h.buildDistField();await h.loadDem(me("./data/dem512.webp"),512),performance.mark("t:dem"),await h.ready(),performance.mark("t:ready"),h.buildIdMap(),performance.mark("t:idmap"),z.then(()=>{performance.mark("t:dist"),B()});let A=T.candidates.slice(0,10),tt=T.tracts,st=new Map(tt.map(n=>[n.id,n])),ut=new Map(tt.map(n=>[String(n.geoid),n])),Mt=new Map(A.map((n,l)=>[n.rank,l])),et=T.meta,q=et.headline||{};h.setArcs(A.flatMap((n,l)=>(n.served||[]).map(p=>({cand:l,x0:n.x,y0:n.y,x1:st.get(p).cx,y1:st.get(p).cy}))));let it=[...tt].sort((n,l)=>(l.metric||0)-(n.metric||0))[0];h.setStagger(it.cx,it.cy);let w=et.frame,D=(n,l)=>[(n-w.lon0)*w.kx/w.half_side_m,(l-w.lat0)*w.ky/w.half_side_m],k=(n,l)=>[w.lon0+n*w.half_side_m/w.kx,w.lat0+l*w.half_side_m/w.ky],L=.96,j=(n,l)=>{let p=156543.03*Math.cos(l*Math.PI/180)/Math.pow(2,n);return X(i.clientHeight*p/w.half_side_m/(2*Math.tan(d.fov/2)),.12,7)},V=(n,l)=>Math.log2(156543.03*Math.cos(l*Math.PI/180)*i.clientHeight/(n*2*Math.tan(d.fov/2)*w.half_side_m)),O=Math.max(1,Math.pow(1.15/(i.clientWidth/Math.max(1,i.clientHeight)),.85)),I={hero:{t:[.02,O>1?-.12:-.06,0],d:3.05*O,yaw:O>1?.12:.42,pitch:O>1?.95:.78},intro0:{t:[.25,-.55,.03],d:.42,yaw:-.9,pitch:.16},dist:{t:[0,O>1?-.1:.05,0],d:2.55*O,yaw:.12,pitch:1.12},need:{t:[it.cx*.6,it.cy*.6,.06],d:1.75*Math.sqrt(O),yaw:-.5,pitch:.62}};{let n=A.reduce((E,b)=>E+b.x,0)/Math.max(1,A.length),l=A.reduce((E,b)=>E+b.y,0)/Math.max(1,A.length),p=A.reduce((E,b)=>Math.max(E,Math.hypot(b.x-n,b.y-l)),.15);I.cands={t:[n,l,.06],d:X(p*3.4,.9,2.4)*Math.sqrt(O),yaw:.25,pitch:.78}}let U=n=>({t:[n.x,n.y,.09],d:1.15*Math.sqrt(O),yaw:d.yaw,pitch:.62}),Y=n=>({t:[n.cx,n.cy,.03],d:.85,yaw:d.yaw,pitch:.75}),W=I.hero;if(t.view&&t.view.lat!=null){let[n,l]=D(t.view.lon,t.view.lat);W={t:[X(n,-1.1,1.1),X(l,-1.1,1.1),.02],d:j(t.view.zoom??10,t.view.lat),yaw:0,pitch:L}}let C=performance.now()/1e3,Xt=C,mt=0,$t=!1,Yt=!1,_t=new Map,oo=n=>n.startsWith("cand")?y.cand[+n.slice(4)]:y[n],oe=(n,l)=>{n.startsWith("cand")?y.cand[+n.slice(4)]=l:y[n]=l,(n==="rise"||n==="exag"||n==="focus")&&(h.shadowDirty=!0)},F=(n,l,p=1.2)=>{if(o||p<=0){oe(n,l),_t.delete(n);return}_t.set(n,{from:oo(n),to:l,t0:C,dur:Math.min(p,1.2)})},wt=null,vt=(n,l=1.2)=>{if(o||l<=0){d.set(n),wt=null,B();return}wt={f:Je(d.get(),n),t0:C,dur:Math.min(l,1.2)},B()},Ct=(n,l=.8)=>{for(let p=0;p<10;p++)F("cand"+p,n,l)};function ne(){F("drape",1),F("sonar",0),F("rise",1),F("stores",1),F("roads",.6),F("arcs",1),Ct(1)}let ft=null;function Kt(n){if(ft=n||null,y.sel=-1,ft&&ft.type==="tract"){let l=ut.get(String(ft.geoid));y.sel=l?l.id:-1,F("focus",0,.3)}else if(ft&&ft.type==="site"){let l=Mt.get(+ft.rank);l!=null&&(y.cand[l]=Math.max(y.cand[l],1),A[l].served&&A[l].served.length&&(h.setFocus(A[l].served),F("focus",1,.6)))}else F("focus",0,.3);ge.forEach(({e:l,c:p})=>l.setAttribute("aria-pressed",String(!!(ft&&ft.type==="site"&&+ft.rank===p.rank)))),B()}function xe(n){if(!n)return null;if(n.type==="site"){let p=Mt.get(+n.rank);return p==null?null:U(A[p])}let l=ut.get(String(n.geoid));return l?Y(l):null}let Bt=n=>{Kt(n),c(n)},be=f("labels"),no=T.cities.map(n=>{let l=document.createElement("div");return l.className="city",l.textContent=n.name,be.appendChild(l),{e:l,c:n}}),ge=A.map((n,l)=>{let p=document.createElement("button");return p.type="button",p.className="pin",p.textContent=n.rank,p.setAttribute("aria-label",`Proposed site ${n.rank}: ${n.area}`),p.onclick=()=>{At(),Bt({type:"site",rank:n.rank}),vt(U(n))},be.appendChild(p),{e:p,c:n,i:l}});function ro(n,l){let p=d.vp,E=[];for(let{e:b,c:_,i:S}of ge){let R=y.cand[S],K=ie(p,_.x,_.y,h.groundZ(_.x,_.y)+.16*R+.01,n,l);if(!K||R<.05){b.style.opacity=0,b.tabIndex=-1,b.style.pointerEvents="none";continue}b.style.opacity=Math.min(1,R*1.5),b.tabIndex=0,b.style.pointerEvents="",E.push(K),b.style.transform=`translate(${K[0].toFixed(1)}px,${K[1].toFixed(1)}px) translate(-50%,-50%)`}for(let{e:b,c:_}of no){let S=ie(p,_.x,_.y,h.groundZ(_.x,_.y)+.01,n,l);if(!S){b.style.opacity=0;continue}let R=(b._w||(b._w=b.offsetWidth))/2+6,K=X(S[0],R,n-R),Q=S[1]-15;if(E.some(P=>Math.abs(P[0]-K)<R+12&&Math.abs(P[1]-Q)<24)){b.style.opacity=0;continue}b.style.opacity=y.rise>.5?.8:1,b.style.transform=`translate(${K.toFixed(1)}px,${S[1].toFixed(1)}px) translate(-50%,-140%)`}}let H={story:f("story"),help:f("help"),tools:f("tools"),hint:f("hint")};function xt(n){n!=="story"&&!H.story.hidden&&Ot(),n!=="help"&&(H.help.hidden=!0,f("helpbtn").setAttribute("aria-expanded","false")),n!=="tools"&&(g.classList.remove("menu-open"),f("more").setAttribute("aria-expanded","false")),n!=="hint"&&(H.hint.hidden=!0)}let we=n=>String(n).replace(/^PLACEHOLDER: /,"").replace(/^\w/,l=>l.toLowerCase()),io=()=>`
    <div class="row"><b>Controls</b><button class="x" data-k="helpx" type="button" aria-label="Close help">\xD7</button></div>
    <dl>
      <dt>Mouse</dt><dd>Drag to rotate and tilt \xB7 Shift + drag or right-drag to pan \xB7 Scroll to zoom toward the pointer \xB7 Click a tract or a numbered site for details</dd>
      <dt>Trackpad</dt><dd>The same, and pinch to zoom</dd>
      <dt>Touch</dt><dd>Drag to rotate \xB7 Two fingers to pan and turn \xB7 Pinch to zoom \xB7 Tap for details</dd>
      <dt>Keyboard</dt><dd>Click the map first. Arrows rotate and tilt \xB7 W A S D pan \xB7 + and \u2212 zoom \xB7 R resets the view</dd>
    </dl>
    <dl>
      <dt>Buttons</dt><dd>${et.metric2_label?`<b>Height</b> switches the column height between ${we(et.metric_label)} and ${we(et.metric2_label)} \xB7 `:""}<b>Extrude tracts</b> raises whole tracts instead of columns \xB7 <b>\u27F2</b> resets the view \xB7 <b>Tour</b> walks through the story</dd>
      <dt>What you see</dt><dd>Tract color: miles to the nearest full grocery store (darker is farther) \xB7 Column height: the Height measure, navy when the tract has the USDA vehicle flag, navy hatching when that flag is uncertain \xB7 Yellow numbered pins: the 10 proposed store sites \xB7 Dark dots: grocery stores</dd>
    </dl>`;function ao(){xt("help");let n=H.help;n.innerHTML=io(),n.hidden=!1,f("helpbtn").setAttribute("aria-expanded","true"),n.querySelector('[data-k="helpx"]').onclick=()=>{xt(),f("helpbtn").focus()}}f("helpbtn").onclick=()=>H.help.hidden?ao():xt();let ye=0,so=()=>{try{!localStorage.getItem("n3d-hint")&&H.story.hidden&&H.help.hidden&&(localStorage.setItem("n3d-hint","1"),H.hint.textContent=s?"Drag to rotate \xB7 Two fingers to pan \xB7 Pinch to zoom \xB7 ? for help":"Drag to rotate \xB7 Shift+drag to pan \xB7 Scroll to zoom \xB7 ? for help",H.hint.hidden=!1,ye=setTimeout(()=>{H.hint.hidden=!0},4e3))}catch{}},Dt=1,qt=f("metric");et.metric2_label||(qt.hidden=!0);let Ee=()=>Dt===1?`<li><i class="n3d-col"></i>Column height: ${et.metric_label}</li>`+(tt.some(n=>n.la_uncert)?'<li><i class="n3d-col n3d-hatch"></i>Hatched: uncertain (survey margin of error)</li>':""):`<li><i class="n3d-col"></i>Column height: ${et.metric2_label}. Navy: USDA vehicle flag</li>`+(q.veh_flag_units_uncertain?'<li><i class="n3d-col n3d-hatch"></i>Hatched: uncertain (survey margin of error)</li>':"")+'<li><i class="n3d-col n3d-grey"></i>Light grey: no vehicle flag</li>';qt.onclick=()=>{Dt=Dt===1?2:1,h.setMetric(Dt),h.setStagger(it.cx,it.cy),qt.textContent=Dt===1?"Height: no-car households":"Height: people beyond cutoff",qt.setAttribute("aria-pressed",String(Dt===2)),Ue.legendHTML=Ee(),i.dispatchEvent(new CustomEvent("legendchange")),y.rise<.5&&F("rise",1),B()},f("extrude").onclick=()=>{let n=y.extrude<.5;y.extrude=n?1:0,h.shadowDirty=!0,f("extrude").setAttribute("aria-pressed",String(n)),f("extrude").textContent=n?"Show columns":"Extrude tracts",y.rise<.5&&F("rise",1),B()},f("more").onclick=()=>{let n=!g.classList.contains("menu-open");xt(n?"tools":void 0),g.classList.toggle("menu-open",n),f("more").setAttribute("aria-expanded",String(n))},m(H.tools,"click",n=>{n.target.closest("button")&&a()&&xt()}),f("reset").onclick=()=>{At(),vt(W)};let co=(et.breaks||[]).join(", "),lo=n=>(n*100).toFixed(1)+"%",re=[...A].sort((n,l)=>n.rank-l.rank),Rt=[],bt=[{title:"Two counties, one model",body:`Benton and Washington counties in Northwest Arkansas: ${tt.length} census tracts${q.pop?" and "+Tt.int(q.pop)+" people":""}, laid on the real terrain of the Ozarks (relief exaggerated 4\xD7). Bentonville, Rogers, Springdale and Fayetteville line up along I-49.`,enter(){vt(I.hero),F("drape",0),F("sonar",0),F("rise",0),F("stores",0),F("roads",1),Ct(0),F("arcs",0)},dur:8},{title:"How far is the nearest grocery store?",body:`Each tract is colored by the straight-line distance from where its people live (the population-weighted center) to the nearest full grocery store${q.full_grocery_stores?" ("+q.full_grocery_stores+" full grocery stores in and around the two counties)":""}. Navy lines trace ${co} miles from every store.${q.drive_ratio?" These are straight lines; by road the trip is typically "+q.drive_ratio.toFixed(2).replace(/0$/,"")+"\xD7 longer.":""}`,enter(){vt(I.dist),F("drape",1),F("sonar",1),F("stores",1),F("rise",0),Ct(0),F("arcs",0),F("roads",.6)},dur:11},{title:"Who lives beyond the USDA cutoff",body:`Column height: ${et.metric_label.replace(/^PLACEHOLDER: /,"").replace(/^\w/,n=>n.toLowerCase())} (farther than 1 mile in towns, 10 miles in the country). ${q.pop_beyond_cutoff?Tt.int(q.pop_beyond_cutoff)+" people, "+lo(q.pop_beyond_cutoff_share)+" of the two counties, live beyond it. ":""}${q.lila_units?q.lila_units+" tracts are both low income and low access, home to "+Tt.int(q.lila_pop)+" people. ":""}The tallest column is Tract ${it.name} in ${it.county} County: ${Tt.int(it.metric)} people, ${Tt.mi(it.dist_mi)} from a store.`,enter(){vt(I.need),F("drape",1),F("sonar",.25),F("rise",1),F("stores",1),Ct(0),F("arcs",0),F("roads",.5)},dur:11},{title:"Where a new store would help most",body:re.length?`${re.length} proposed sites, ranked. Each one lights up in turn, with arcs to the neighborhoods it would serve. Each site counts only new residents reached: people no higher-ranked site already brings within a mile.${q.top10_pop_served?" Together the "+re.length+" reach "+Tt.int(q.top10_pop_served)+" people.":""} Tap a pin for its details.`:"Proposed sites appear here once the analysis has ranked them.",enter(){F("drape",1),F("sonar",0),F("rise",1),F("stores",1),F("arcs",1,.5),F("roads",.5),Ct(0),Rt=A.map((n,l)=>({at:C+1+l*1.6,i:l})),vt(I.cands)},dur:3+A.length*1.6},{title:"Your turn",body:`${s?"Drag to rotate, two fingers to pan, pinch to zoom.":"Drag to rotate, Shift + drag to pan, scroll to zoom."} Tap a tract or a numbered site and its details open in the panel. The ? button lists every control and what the colors, heights and yellow pins mean.`,enter(){ne(),Rt=[]},dur:0}],ot=-1,yt=!1,Te=0,uo=0,_e=f("dots");bt.forEach((n,l)=>{let p=document.createElement("button");p.type="button",p.setAttribute("aria-label",`Step ${l+1}: ${n.title}`),p.onclick=()=>{yt=!1,Lt(l)},_e.appendChild(p)});function Lt(n){ot=X(n,0,bt.length-1),Te=C,F("focus",0,.6);let l=bt[ot];f("stepnum").textContent=`${ot+1} / ${bt.length}`,f("steptitle").textContent=l.title,f("stepbody").textContent=l.body,f("stepbody").scrollTop=0,[..._e.children].forEach((p,E)=>p.setAttribute("aria-current",E===ot?"step":"false")),f("prev").disabled=ot===0,f("next").textContent=ot===bt.length-1?"Done":"Next",l.enter(),B()}function fo(){xt("story"),H.story.hidden=!1,f("tourbtn").setAttribute("aria-expanded","true"),yt=!o,Lt(0)}function Ot(){if(!H.story.hidden){H.story.hidden=!0,yt=!1,f("tourbtn").setAttribute("aria-expanded","false");for(let n of Rt)n.done||(n.done=!0);Rt=[],ne(),B()}}f("tourbtn").onclick=()=>H.story.hidden?fo():Ot(),f("storyx").onclick=Ot,f("prev").onclick=()=>{yt=!1,Lt(ot-1)},f("next").onclick=()=>{yt=!1,ot===bt.length-1?Ot():Lt(ot+1)};{let n=null;m(H.story,"pointerdown",l=>{l.target.closest("button")||(n=l.clientY)}),m(H.story,"pointerup",l=>{n!==null&&l.clientY-n>40&&Ot(),n=null}),m(H.story,"pointercancel",()=>{n=null})}let Pt=!1;function At(){Pt&&(Pt=!1,y.fade=1),yt=!1,wt=null;for(let n of Rt)n.done||(n.done=!0,F("cand"+n.i,1,.3));M&&M.start&&!M.done&&(M.interrupted=!0),H.hint.hidden||(H.hint.hidden=!0),a()&&xt()}let gt=f("tip"),lt=null,Re=0,Z=null,zt=()=>v.getBoundingClientRect();function Ht(n,l,p){let E=zt(),{o:b,d:_}=d.ray((n-E.left)/E.width,(l-E.top)/E.height);if(p!=null){if(_[2]>-1e-4)return null;let rt=(p-b[2])/_[2];return[b[0]+_[0]*rt,b[1]+_[1]*rt,p]}if(_[2]>-1e-4)return null;let S=rt=>{let It=b[0]+_[0]*rt,Ne=b[1]+_[1]*rt;return b[2]+_[2]*rt-(Math.abs(It)<=1&&Math.abs(Ne)<=1?h.groundZ(It,Ne):0)},R=Math.max(0,(.12-b[2])/_[2]),K=(-.05-b[2])/_[2];if(K<=R)return null;let Q=48,P=(K-R)/Q,at=-1;for(let rt=1;rt<=Q;rt++)if(S(R+P*rt)<=0){at=R+P*rt,R=at-P;break}if(at<0)return null;let kt=R,St=at;for(let rt=0;rt<10;rt++){let It=(kt+St)/2;S(It)>0?kt=It:St=It}let go=b[0]+_[0]*St,wo=b[1]+_[1]*St;return[go,wo,b[2]+_[2]*St]}function jt(n,l,p){d.update(v.clientWidth/Math.max(1,v.clientHeight));let E=Ht(l,p,n[2]);E&&(d.t[0]=X(d.t[0]+n[0]-E[0],-1.1,1.1),d.t[1]=X(d.t[1]+n[1]-E[1],-1.1,1.1))}let ht=new Map,N=null;m(v,"contextmenu",n=>n.preventDefault()),m(v,"pointerdown",n=>{At();try{v.setPointerCapture(n.pointerId)}catch{}ht.set(n.pointerId,{x:n.clientX,y:n.clientY});let l=n.button===2||n.shiftKey;N={x:n.clientX,y:n.clientY,sx:n.clientX,sy:n.clientY,pan:l,moved:!1,anchor:l?Ht(n.clientX,n.clientY):null},ht.size===2&&(N.two=null),d.vel={yaw:0,pitch:0},lt&&(lt.down=!0),gt.hidden=!0}),m(v,"pointermove",n=>{if(lt={x:n.clientX,y:n.clientY,down:!!N,id:lt?.id},!ht.has(n.pointerId)){if(!s&&!Z){let l=performance.now();l-Re>30&&(Re=l,h.requestPick(n.clientX-zt().left,n.clientY-zt().top,d),B())}return}if(ht.set(n.pointerId,{x:n.clientX,y:n.clientY}),ht.size===2){let[l,p]=[...ht.values()],E=[(l.x+p.x)/2,(l.y+p.y)/2],b=Math.hypot(l.x-p.x,l.y-p.y),_=Math.atan2(p.y-l.y,p.x-l.x);N.two||(N.two={dist:b,ang:_,anchor:Ht(E[0],E[1])});let S=N.two;d.d=X(d.d*S.dist/Math.max(b,1),.12,7),S.dist=b,d.yaw-=_-S.ang,S.ang=_,S.anchor&&jt(S.anchor,E[0],E[1]),N.moved=!0}else if(ht.size===1&&N&&!N.two){let l=n.clientX-N.x,p=n.clientY-N.y;Math.hypot(n.clientX-N.sx,n.clientY-N.sy)>4&&(N.moved=!0),N.moved&&(N.pan?N.anchor&&jt(N.anchor,n.clientX,n.clientY):(d.yaw+=l*.006,d.pitch=X(d.pitch+p*.005,.1,1.535),d.vel={yaw:l*.006,pitch:p*.005})),N.x=n.clientX,N.y=n.clientY}B()});let Ae=n=>{if(ht.delete(n.pointerId),N&&!N.moved&&n.type==="pointerup"&&!ht.size){let l=zt();Z={x:n.clientX-l.left,y:n.clientY-l.top,issued:!1},Z.issued=h.requestPick(Z.x,Z.y,d),B()}ht.size?N&&(N.two=null):N=null,lt&&(lt.down=!1)};m(v,"pointerup",Ae),m(v,"pointercancel",Ae),m(v,"pointerleave",()=>{lt=null,gt.hidden=!0,y.hover=-1,B()}),m(v,"wheel",n=>{n.preventDefault(),At();let l=Ht(n.clientX,n.clientY);d.d=X(d.d*Math.exp(n.deltaY*(n.deltaMode?.05:.0012)),.12,7),l&&jt(l,n.clientX,n.clientY),B()},{passive:!1}),h.onPick=n=>{if(Z&&!Z.issued){Z.issued=h.requestPick(Z.x,Z.y,d),B();return}if(Z){if(Z=null,n>=200&&n<210){let p=A[n-200];Bt({type:"site",rank:p.rank}),vt(U(p))}else if(n>0){let p=st.get(n);p&&Bt({type:"tract",geoid:String(p.geoid)})}else Bt(null);return}if(!lt)return;y.hover=n>0&&n<200?n:-1,v.style.cursor=n>0?"pointer":"";let l="";if(n>=200&&n<210){let p=A[n-200];l=`<b>Proposed site ${p.rank}</b>${p.area}`}else if(n>0){let p=st.get(n);p&&(l=`<b>Tract ${p.name}</b>${Tt.mi(p.dist_mi)} to the nearest grocery store`)}if(l&&!lt.down){gt.innerHTML=l,gt.hidden=!1;let p=g.getBoundingClientRect(),E=Math.min(lt.x-p.left+14,p.width-gt.offsetWidth-8),b=Math.min(lt.y-p.top+14,p.height-gt.offsetHeight-8);gt.style.transform=`translate(${E}px,${b}px)`}else gt.hidden=!0;B()};let Vt=new Set;m(v,"keydown",n=>{let l=n.key;if(l==="Escape"){!H.story.hidden||!H.help.hidden?xt():Bt(null);return}if(l==="r"||l==="R"){At(),vt(W);return}["ArrowLeft","ArrowRight","ArrowUp","ArrowDown","w","a","s","d","W","A","S","D","+","=","-","_"].includes(l)&&(Vt.add(l.toLowerCase()),At(),n.preventDefault(),B())}),m(v,"keyup",n=>Vt.delete(n.key.toLowerCase())),m(v,"blur",()=>Vt.clear());function ho(n){if(!Vt.size)return!1;let l=v.clientWidth/2,p=v.clientHeight/2,E=zt();for(let b of Vt){b==="arrowleft"&&(d.yaw-=n*1.2),b==="arrowright"&&(d.yaw+=n*1.2),b==="arrowup"&&(d.pitch=X(d.pitch+n*.8,.1,1.535)),b==="arrowdown"&&(d.pitch=X(d.pitch-n*.8,.1,1.535)),(b==="+"||b==="=")&&(d.d=X(d.d*Math.exp(-n*1.5),.12,7)),(b==="-"||b==="_")&&(d.d=X(d.d*Math.exp(n*1.5),.12,7));let _=400*n,S={w:[0,_],s:[0,-_],a:[_,0],d:[-_,0]}[b];if(S){d.update(v.clientWidth/Math.max(1,v.clientHeight));let R=Ht(E.left+l,E.top+p);R&&jt(R,E.left+l+S[0],E.top+p+S[1])}}return!0}let nt={frames:0,t0:C,fps:0,ms:0};window.__perf=nt;let Zt=r.has("fps")?f("fps"):null;Zt&&(Zt.hidden=!1);let Ft=0,Wt=0,Fe=!1,ke=!1;function B(){!mt&&!$t&&!Yt&&!document.hidden&&(mt=requestAnimationFrame(xo))}m(document,"visibilitychange",()=>{document.hidden?(cancelAnimationFrame(mt),mt=0):(Xt=performance.now()/1e3,B())});let Se=new ResizeObserver(()=>B());Se.observe(i),u.push(()=>Se.disconnect());function po(){let n=h.gl,l=new Uint8Array(4),p=[];for(let E=0;E<3;E++){let b=performance.now();h.render(d,0),n.readPixels(0,0,1,1,n.RGBA,n.UNSIGNED_BYTE,l),p.push(performance.now()-b)}return p.sort((E,b)=>E-b)[1]}let M=e?{first:0,start:0,yaw0:0,iv:[],cpu:[],done:!1}:null,Me=0;if(e)try{for(let n of performance.getEntriesByType("paint"))n.name==="first-contentful-paint"&&(Me=n.startTime)}catch{}function mo(n,l){let p=performance.now();if(!M.first)return M.first=p,M.start=p+1e3,!0;if(M.done)return!1;if(p<M.start)return!0;M.interrupted&&(M.end=!0),M.yaw0||(M.yaw0=d.yaw||1e-6);let E=(p-M.start)/1e4;if(M.end||(d.yaw=M.yaw0+E*Math.PI/2),(M.iv.length||l<1)&&(M.iv.push(l*1e3),M.cpu.push(n)),E<1&&!M.end)return!0;M.done=!0;let b=(Q,P)=>{if(!Q.length)return NaN;let at=[...Q].sort((kt,St)=>kt-St);return at[Math.min(at.length-1,Math.floor(at.length*P))]},_=Q=>{let P=performance.getEntriesByName(Q)[0];return P?Math.round(P.startTime):null},S={mount:_("t:mount"),decoded:_("t:decoded"),mesh:_("t:scene"),elevation:_("t:dem"),core_shaders:_("t:ready"),idmap:_("t:idmap"),first_frame:Math.round(M.first),dist_field:_("t:dist"),all_shaders:_("t:warm")},R={startup:S,orbit_interrupted:!!M.interrupted,first_paint_ms:Math.round(Me),first_3d_frame_ms:Math.round(M.first),mount_to_first_frame_ms:S.mount!=null?Math.round(M.first-S.mount):null,frames:M.iv.length,frame_median_ms:+b(M.iv,.5).toFixed(1),frame_p95_ms:+b(M.iv,.95).toFixed(1),fps_median:+(1e3/b(M.iv,.5)).toFixed(0),cpu_median_ms:+b(M.cpu,.5).toFixed(1),canvas:`${v.width}\xD7${v.height}`,dpr:+(devicePixelRatio||1).toFixed(2),res_scale:h.scale,tier:h.tier,msaa:h.msaa,gpu:h.rendererName||"unknown",ua:navigator.userAgent};window.__perfResult=R,console.log("perf",JSON.stringify(R));let K=f("perfout");return K.innerHTML=`<b>Performance (?perf=1)</b><br>First paint <span class="mono">${R.first_paint_ms} ms</span> \xB7 first 3D frame <span class="mono">${R.first_3d_frame_ms} ms</span> (<span class="mono">${R.mount_to_first_frame_ms} ms</span> after switching to 3D)<br><span class="muted">Start-up, ms since load: `+Object.entries(S).filter(([,Q])=>Q!==null).map(([Q,P])=>`${Q.replace("_"," ")} <span class="mono">${P}</span>`).join(" \xB7 ")+`</span><br>${R.orbit_interrupted?"Orbit (stopped by a touch)":"10 s orbit"}: <span class="mono">${R.frames}</span> frames, median <span class="mono">${R.frame_median_ms} ms</span> (${R.fps_median} fps), p95 <span class="mono">${R.frame_p95_ms} ms</span> \xB7 JS <span class="mono">${R.cpu_median_ms} ms</span><br><span class="muted">${R.canvas} px \xB7 DPR ${R.dpr} \xB7 ${Math.round(R.res_scale*100)}% res \xB7 tier ${R.tier} \xB7 MSAA ${R.msaa||"off"} \xB7 ${R.gpu}</span><br><button class="c" type="button" data-k="perfcopy">Copy as JSON</button> <button class="c" type="button" data-k="perfagain">Run again</button> <button class="c" type="button" data-k="perfclose">Close</button>`,K.hidden=!1,f("perfcopy").onclick=()=>navigator.clipboard&&navigator.clipboard.writeText(JSON.stringify(R,null,1)),f("perfagain").onclick=()=>{K.hidden=!0,Object.assign(M,{start:performance.now()+500,yaw0:0,iv:[],cpu:[],done:!1,interrupted:!1,end:!1}),B()},f("perfclose").onclick=()=>{K.hidden=!0},!1}let De=!1,Pe,vo=new Promise(n=>{Pe=n}),Ie=0;function xo(n){if(mt=0,$t||Yt)return;let l=performance.now();C=n/1e3;let p=C-Xt,E=Math.min(.1,p);Xt=C;let b=!1;for(let[P,at]of _t){let kt=X((C-at.t0)/at.dur,0,1);oe(P,ee(at.from,at.to,eo(kt))),kt>=1?_t.delete(P):b=!0}if(Pt){let P=(C-Ie)/1.2;y.fade=X(P/.5,0,1),d.set(Je(I.intro0,W)(X(P,0,1))),P>=1&&(Pt=!1),b=!0}else if(wt){let P=X((C-wt.t0)/wt.dur,0,1);d.set(wt.f(P)),P>=1&&(wt=null),b=!0}else!N&&(Math.abs(d.vel.yaw)>1e-4||Math.abs(d.vel.pitch)>1e-4)?(d.yaw+=d.vel.yaw,d.pitch=X(d.pitch+d.vel.pitch,.1,1.535),d.vel.yaw*=.85,d.vel.pitch*=.85,b=!0):d.vel={yaw:0,pitch:0};ho(E)&&(b=!0),yt&&ot>=0&&bt[ot].dur&&C-Te>bt[ot].dur&&Lt(ot+1),ot===bt.length-1&&(yt=!1);for(let P of Rt)C>=P.at&&!P.done&&(P.done=!0,F("cand"+P.i,1,.6));Rt.some(P=>!P.done)&&(b=!0);let _=v.clientWidth,S=v.clientHeight;if(_<2||S<2)return;let R=h.pixelRatio,K=Math.round(_*R),Q=Math.round(S*R);(v.width!==K||v.height!==Q)&&(v.width=K,v.height=Q),h.resize(Math.max(1,Math.round(K*h.scale)),Math.max(1,Math.round(Q*h.scale))),d.update(_/S),h.render(d,0),ro(_,S),De||(De=!0,performance.mark("t:frame1"),Pe(),setTimeout(()=>h.warmRest(()=>B()).then(()=>{performance.mark("t:warm"),B()}),50)),nt.frames++,p<.25&&(nt.ms=nt.ms*.9+E*1e3*.1),C-nt.t0>=1&&(nt.fps=nt.frames/(C-nt.t0),nt.frames=0,nt.t0=C,Zt&&(Zt.textContent=`${nt.fps.toFixed(0)} fps \xB7 ${nt.ms.toFixed(1)} ms \xB7 ${(h.scale*100).toFixed(0)}% res`)),b&&!r.has("fixedres")&&E>0&&p<.25&&(nt.ms>24?(Ft+=E,Wt=0):nt.ms<17.5?(Wt+=E,Ft=0):Ft=Wt=0,Ft>.5&&h.scale>.5&&!ke?(h.scale=Math.max(.5,h.scale*.75),Ft=0):Ft>5&&h.scale<=.5&&!Fe&&!Pt&&(po()<20?(ke=!0,h.scale=1,Ft=0):(Fe=!0,t.onStruggle&&t.onStruggle())),Wt>3&&h.scale<1&&(h.scale=Math.min(1,h.scale+.1),Wt=0)),Z&&!Z.issued&&!h.pick.fence&&(Z.issued=h.requestPick(Z.x,Z.y,d),b=!0),M&&mo(performance.now()-l,p)&&(b=!0),(b||h.pick.fence)&&B()}ne();for(let n of[..._t.keys()])oe(n,_t.get(n).to),_t.delete(n);if(d.set(W),t.intro&&!o&&!e?(Pt=!0,y.fade=0,Ie=performance.now()/1e3+.05,d.set(I.intro0),W=I.hero):t.intro&&(W=I.hero,d.set(W)),Kt(t.selected||null),t.selected){let n=xe(t.selected);n&&d.set(n)}v.setAttribute("aria-label","3D model of Benton and Washington counties. Census tracts are colored by miles to the nearest grocery store and raised by need. Drag to rotate, Shift + drag to pan, scroll to zoom; with the map focused, arrow keys rotate, W A S D pan, plus and minus zoom, R resets. The same data is in the panel and the data table."),B();let bo=setTimeout(()=>(window.requestIdleCallback||setTimeout)(()=>{Yt||h.tier!=="high"||navigator.connection?.saveData||h.loadDem(me("./data/dem1024.webp"),1024).then(B).catch(()=>{})}),3e3);u.push(()=>clearTimeout(bo),()=>clearTimeout(ye),()=>clearTimeout(uo)),window.__bench=(n=120)=>{let l=h.gl,p=new Uint8Array(4),E=[],b=v.clientWidth,_=v.clientHeight;for(let S=0;S<n;S++){let R=performance.now();d.yaw+=.01,d.update(b/_),h.render(d,0),l.readPixels(0,0,1,1,l.RGBA,l.UNSIGNED_BYTE,p),E.push(performance.now()-R)}return E.sort((S,R)=>S-R),{n,median_ms:+E[n>>1].toFixed(2),p95_ms:+E[Math.floor(n*.95)].toFixed(2),w:h.W,h:h.H,scale:h.scale,tier:h.tier,msaa:h.msaa}},window.__scene=h,window.__cam=d;let Ue={legendHTML:Ee(),select(n){Kt(n)},flyTo(n){At(),Kt(n);let l=xe(n);l&&vt(l)},getView(){let[n,l]=k(d.t[0],d.t[1]);return{lat:l,lon:n,zoom:Math.round(V(d.d,l)*4)/4}},pause(){$t=!0,cancelAnimationFrame(mt),mt=0,xt(),gt.hidden=!0},resume(){$t=!1,Xt=performance.now()/1e3,B()},destroy(){Yt=!0,cancelAnimationFrame(mt),mt=0,u.forEach(l=>l());let n=h.gl.getExtension("WEBGL_lose_context");n&&n.loseContext(),g.remove(),window.__scene===h&&(delete window.__scene,delete window.__cam,delete window.__bench)}};return await vo,e||so(),Ue}export{Jo as mount};
