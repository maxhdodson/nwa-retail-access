// The renderer: a lit "scale model" of the two counties in a dark gallery.
// Hand-written WebGL2 (no map library): terrain from our own elevation grid,
// tract prisms, draped lines, light beacons, arcs, shadows and bloom.
import { program, use, buffer, vao, texture, fbo, m4, hex } from './gl.js';
import { CLASS_COLORS, tractFill, eachRun } from './data.js';
import { decodeDem, distField } from './worker.js';

const MILE = 1609.344;
export const BASE = -0.045;          // bottom of the model slab (world units)
export const HMAX = 0.24;            // tallest prism (world units, 1 = 43.5 km)

// ------------------------------------------------------------------ GLSL
const COMMON = `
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
`;
// the visible surface at p: a raised tract's top, else the ground (needs uId)
const SURF = `
uniform sampler2D uId; uniform float uPrism;   // 1 while whole-tract prisms are up (the extrude option); columns leave the ground visible
float surfZ(vec2 p){
  float id = floor(texture(uId, uvOf(p)).r*255. + .5);
  return uPrism > .5 && id > .5 && tractRow(id).x > 0. ? topZ(id, p) : groundZ(p);
}
`;

const SHADOW = `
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
`;

const LIGHT = `
uniform vec3 uSun; uniform float uLight;
vec3 shade(vec3 base, vec3 n, float sh, float ao){
  float d = max(dot(n, uSun), 0.) * sh;
  vec3 sky = mix(vec3(.60,.605,.615), vec3(.74,.745,.755), n.z*.5 + .5);
  return base * (sky*ao*(0.6 + 0.4*uLight) + vec3(1.,.99,.97)*.36*d*uLight);
}
`;

// --- terrain (the model's top surface) ---
const TERRAIN_VS = COMMON + `
in vec2 aPos; uniform mat4 uVP; out vec2 vP; out vec3 vW;
void main(){ vP = aPos; vW = vec3(aPos, groundZ(aPos)); gl_Position = uVP * vec4(vW, 1.); }`;

const TERRAIN_FS = COMMON + SHADOW + LIGHT + `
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
    float dm = distance(vP, c.xy) * ${(43500 / MILE).toFixed(4)};   // miles
    float R = c.z;
    float edge = 1. - min(abs(dm - R)/(fwidth(dm)*1.5), 1.);
    float disk = (1. - smoothstep(R*.85, R, dm)) * .10;
    col = mix(col, vec3(1.), disk*c.w);
    col = mix(col, vec3(.016,.118,.259), clamp(edge*.75*c.w, 0., 1.));
  }
  col += gcol;
  o = vec4(col, clamp(glow, 0., 1.));
}`;

// --- slab walls around the island (cut-away "cake" sides with strata) ---
const SKIRT_VS = COMMON + `
in vec2 aPos; in float aSide; in vec2 aN; uniform mat4 uVP; uniform float uBase;
out vec3 vW; out vec2 vN; out float vTop;
void main(){
  float top = groundZ(aPos);
  vW = vec3(aPos, mix(uBase, top, aSide)); vN = aN; vTop = top;
  gl_Position = uVP * vec4(vW, 1.);
}`;
const SKIRT_FS = COMMON + LIGHT + `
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
}`;

// --- floor of the gallery: soft spotlight pool, faint grid, island shadow ---
const FLOOR_VS = `in vec2 aPos; uniform mat4 uVP; uniform float uZ; out vec3 vW;
void main(){ vW = vec3(aPos, uZ); gl_Position = uVP * vec4(vW, 1.); }`;
const FLOOR_FS = SHADOW + `
in vec3 vW; out vec4 o; uniform vec3 uBg; uniform float uLight;
void main(){
  float r = length(vW.xy);
  vec2 g = abs(fract(vW.xy*4. + .5) - .5) / fwidth(vW.xy*4.);
  float grid = (1. - min(min(g.x, g.y), 1.)) * .05 * exp(-r*.35);
  float sh = mix(.82, 1., shadowAt(vW, 0.002));
  vec3 col = mix(uBg*sh, vec3(.80,.81,.83), grid*2.);
  o = vec4(col, 0.);
}`;

// --- tract prisms: walls + tops in one program ---
const PRISM_VS = COMMON + `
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
}`;
const PRISM_FS = COMMON + SHADOW + LIGHT + `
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
}`;

// --- hex columns at each tract's population centre (instanced) ---
const COLUMN_VS = COMMON + `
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
}`;

// --- screen-space wide lines (instanced quads) ---
const LINE_VS = COMMON + SURF + `
in vec2 aCorner; in vec3 aA; in vec3 aB; in float aId; in vec2 aT;
uniform mat4 uVP; uniform vec2 uRes; uniform float uWidth, uMode, uLift, uHover, uSel;
out float vT; out float vAlong; flat out float vId; out float vEdge;
vec3 place(vec3 p, float t){
  if (uMode < .5) return vec3(p.xy, groundZ(p.xy) + uLift);
  if (uMode < 1.5) return vec3(p.xy, topZ(aId, p.xy) + uLift);
  if (uMode > 2.5) {   // arc: straight in plan from site S to tract E; a low bump (12% of its length) over the visible surface
    vec2 dir = (aB.xy - aA.xy) / max(aT.y - aT.x, 1e-5);
    vec2 S = aA.xy - dir*aT.x, E = S + dir;
    float base = max(mix(surfZ(S), surfZ(E), t), surfZ(p.xy));
    return vec3(p.xy, base + 4.*.12*length(dir)*t*(1. - t) + .0015);
  }
  return p;
}
void main(){
  vId = aId;
  if (uMode > .5 && uMode < 1.5) { vec4 t = tractRow(aId); if (t.x <= 0. || riseOf(t) < .001) { gl_Position = vec4(2.,2.,2.,1.); return; } }
  vec4 ca = uVP * vec4(place(aA, aT.x), 1.), cb = uVP * vec4(place(aB, aT.y), 1.);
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
}`;
const LINE_FS = `
in float vT; flat in float vId; in float vEdge; out vec4 o;
uniform vec4 uColor; uniform vec3 uHiColor; uniform float uHover, uSel, uFlow, uTime, uGlow, uProg;
uniform float uCandOn[10]; uniform float uCandIdx; uniform float uDash;
void main(){
  float a = uColor.a;
  if (uDash > 0. && fract(vT * uDash) > .55) discard;   // dashed (opportunity-area outlines): vT is the distance along the ring
  vec3 c = uColor.rgb;
  if (abs(vId - uHover) < .5 || abs(vId - uSel) < .5) { c = uHiColor; a = 1.; }
  if (uFlow > 0.) {               // arcs: draw in from the site, fade toward the tract end (direction reads without motion)
    int ci = int(vId + .5);
    float on = 0.;
    for (int i = 0; i < 10; i++) if (i == ci) on = uCandOn[i];
    if (vT > on*1.02 || on < .01) discard;
    a *= mix(1., .3, vT) * min(on*1.5, 1.) * (1. - smoothstep(.5, 1., abs(vEdge)));
  }
  o = vec4(c*a, a);              // premultiplied
}`;

// --- store points ---
const POINT_VS = COMMON + `in vec2 aPos; uniform mat4 uVP; uniform float uSize; uniform sampler2D uId;
void main(){ if (texture(uId, uvOf(aPos)).r < .002) { gl_Position = vec4(2.,2.,2.,1.); gl_PointSize = 0.; return; }
  gl_Position = uVP * vec4(aPos, groundZ(aPos) + .001, 1.); gl_Position.z -= .001*gl_Position.w; gl_PointSize = uSize; }`;
const POINT_FS = `out vec4 o; uniform float uAlpha;
void main(){ vec2 q = gl_PointCoord*2. - 1.; float r = length(q);
  float a = 1. - smoothstep(.85, 1., r);
  vec3 c = r < .58 ? vec3(.114,.114,.122) : vec3(1.);
  o = vec4(c*a*uAlpha, a*uAlpha); if (a*uAlpha < .01) discard; }`;

// --- arc end dots: a small navy dot where each arc meets its tract ---
const ADOT_VS = COMMON + SURF + `in vec3 aPos; uniform mat4 uVP; uniform float uSize; uniform float uCandOn[10]; out float vOn;
void main(){ int ci = int(aPos.z + .5); float on = 0.; for (int i = 0; i < 10; i++) if (i == ci) on = uCandOn[i];
  vOn = smoothstep(.85, 1., on);
  gl_Position = uVP * vec4(aPos.xy, surfZ(aPos.xy) + .0015, 1.); gl_Position.z -= .001*gl_Position.w; gl_PointSize = vOn > 0. ? uSize : 0.; }`;
const ADOT_FS = `in float vOn; out vec4 o; uniform float uAlpha;
void main(){ vec2 q = gl_PointCoord*2. - 1.; float r = length(q);
  float a = (1. - smoothstep(.75, 1., r)) * vOn * uAlpha;   // hollow: white centre, navy ring (store dots are solid)
  vec3 c = r < .38 ? vec3(1.) : r < .72 ? vec3(.016,.118,.259) : vec3(1.);
  if (a < .01) discard; o = vec4(c*a, a); }`;

// --- site rings: a flat Sun-yellow disc with a navy edge on the surface at each site (constant screen size) ---
const GLOW_VS = COMMON + SURF + `
in vec2 aCorner; in vec3 aBase; in float aIdx;
uniform mat4 uVP; uniform vec3 uEye; uniform float uRingK, uSelIdx, uHovIdx, uGrow; uniform float uCandOn[10];
out vec2 vQ; out float vOn; flat out float vIdx; flat out float vS;
void main(){
  int ci = int(aIdx + .5); float on = 0.;
  for (int i = 0; i < 10; i++) if (i == ci) on = uCandOn[i];
  vOn = on; vIdx = aIdx;
  float z = surfZ(aBase.xy);
  float px = uRingK * distance(uEye, vec3(aBase.xy, z));                 // world units per CSS pixel here
  float sc = abs(aIdx - uSelIdx) < .5 ? 1. + .3*uGrow : abs(aIdx - uHovIdx) < .5 ? 1.12 : 1.;
  vS = sc; vQ = aCorner * 11. * sc;                                       // in CSS px from the site
  gl_Position = uVP * vec4(aBase.xy + vQ*px, z + .0008, 1.);
  gl_Position.z -= .0015*gl_Position.w;                                   // stay on top of the slope it sits on
}`;
const GLOW_FS = `
in vec2 vQ; in float vOn; flat in float vIdx; flat in float vS; out vec4 o;
void main(){
  float r = length(vQ) / vS, aa = max(fwidth(r), .5);
#ifdef PICK
  if (vOn < .05 || r > 10.) discard; o = vec4((200. + vIdx)/255., 0., 0., 1.); return;
#endif
  vec3 navy = vec3(.016,.118,.259);
  float fill = 1. - smoothstep(5.6 - aa, 5.6 + aa, r);                   // white disc at the true point (the chip above is yellow)
  float edge = 1. - smoothstep(7.8 - aa, 7.8 + aa, r);                   // navy edge
  float key = 1. - smoothstep(9.2 - aa, 9.2 + aa, r);                    // white keyline: reads on any drape colour
  vec3 c = mix(mix(vec3(1.), navy, edge), vec3(1.), fill);
  float a = key * min(vOn*1.4, 1.);
  if (a < .01) discard;
  o = vec4(c*a, a);
}`;

// --- id map (tract id + water flag), rendered once at load ---
const IDMAP_VS = `in vec2 aPos; in float aId; flat out float vId; void main(){ vId = aId; gl_Position = vec4(aPos.x, -aPos.y, 0., 1.); }`;
const IDMAP_FS = `flat in float vId; out vec4 o; void main(){ o = vec4(vId/255., 1., 0., 1.); }`;

// --- post: background, bloom (dual filter), composite ---
const QUAD_VS = `out vec2 vUv; void main(){ vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2); vUv = p; gl_Position = vec4(p*2. - 1., 0., 1.); }`;
const BG_FS = `in vec2 vUv; out vec4 o; uniform vec3 uBg; uniform float uLight;
void main(){ o = vec4(mix(uBg, vec3(1.), smoothstep(.35, 1., vUv.y)), 0.); }`;
const DOWN_FS = `in vec2 vUv; out vec4 o; uniform sampler2D uTex; uniform vec2 uTexel; uniform float uFirst;
vec3 s(vec2 uv){ vec4 c = texture(uTex, uv); return uFirst > .5 ? c.rgb*c.a : c.rgb; }
void main(){ vec2 h = uTexel*.5;
  vec3 c = s(vUv)*4. + s(vUv - h) + s(vUv + h) + s(vUv + vec2(h.x, -h.y)) + s(vUv - vec2(h.x, -h.y));
  o = vec4(c/8., 1.); }`;
const UP_FS = `in vec2 vUv; out vec4 o; uniform sampler2D uTex; uniform vec2 uTexel;
void main(){ vec2 h = uTexel*.5; vec3 c =
  texture(uTex, vUv + vec2(-h.x*2., 0.)).rgb + texture(uTex, vUv + vec2(-h.x, h.y)).rgb*2. +
  texture(uTex, vUv + vec2(0., h.y*2.)).rgb + texture(uTex, vUv + vec2(h.x, h.y)).rgb*2. +
  texture(uTex, vUv + vec2(h.x*2., 0.)).rgb + texture(uTex, vUv + vec2(h.x, -h.y)).rgb*2. +
  texture(uTex, vUv + vec2(0., -h.y*2.)).rgb + texture(uTex, vUv + vec2(-h.x, -h.y)).rgb*2.;
  o = vec4(c/12., 1.); }`;
const COMP_FS = `in vec2 vUv; out vec4 o; uniform sampler2D uScene, uBloom; uniform float uBloomK, uFade, uTime; uniform vec2 uRes;
void main(){
  vec3 c = texture(uScene, vUv).rgb + texture(uBloom, vUv).rgb * uBloomK;
  vec2 q = vUv - .5; c *= 1. - dot(q, q)*.08;                       // faint vignette
  c = c / (1. + max(c - 1., 0.));                                    // soft shoulder for blown highlights
  float n = fract(sin(dot(vUv*uRes + fract(uTime)*91., vec2(12.9898, 78.233)))*43758.5453);
  c += (n - .5) / 160.;                                              // grain / dither (kills gradient banding)
  o = vec4(mix(vec3(.961,.961,.969), c, uFade), 1.);
}`;

// ===================================================================== JS
const BG = [0.961, 0.961, 0.969];      // #F5F5F7 sky / floor
const NAVY = [0.016, 0.118, 0.259];    // #041E42
export class Scene {
  constructor(canvas, doc, opts) {
    this.canvas = canvas; this.doc = doc; this.opts = opts;
    const gl = canvas.getContext('webgl2', { antialias: false, alpha: false, depth: false, stencil: false, premultipliedAlpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: false, failIfMajorPerformanceCaveat: !opts.force });
    if (!gl) throw new Error('webgl2');
    // software rasterisers: use the 2D map unless 3D was asked for
    const dbg = gl.getExtension('WEBGL_debug_renderer_info');
    const rname = dbg ? String(gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL)) : '';
    this.rendererName = rname;
    if (!opts.force && /swiftshader|llvmpipe|softpipe|software|basic render/i.test(rname)) throw new Error('software renderer: ' + rname);
    this.gl = gl;
    gl.getExtension('KHR_parallel_shader_compile');
    this.tier = opts.tier;                        // 'high' | 'mid' | 'low'
    const HQ = this.tier === 'high' ? '#define HQ\n' : '';
    const P = (vs, fs, d, at) => () => program(gl, vs, fs, HQ + (d || ''), at || []);
    const POS = ['aPos'], SK = ['aPos', 'aSide', 'aN'], PR = ['aPos', 'aId', 'aSide', 'aN'];
    const CO = ['aLocal', 'aSide', 'aNrm', 'aInst'];
    const LN = ['aCorner', 'aA', 'aB', 'aId', 'aT'], GL = ['aCorner', 'aBase', 'aIdx'];
    // Programs are compiled one per task (Chrome validates WebGL shaders on
    // the main thread), in the order the opening shot needs them.
    this.defs = {
      idmap: P(IDMAP_VS, IDMAP_FS, '', ['aPos', 'aId']),
      terrain: P(TERRAIN_VS, TERRAIN_FS, '', POS), terrainDepth: P(TERRAIN_VS, TERRAIN_FS, '#define DEPTH', POS),
      skirt: P(SKIRT_VS, SKIRT_FS, '', SK), skirtDepth: P(SKIRT_VS, SKIRT_FS, '#define DEPTH', SK),
      floor: P(FLOOR_VS, FLOOR_FS, '', POS), line: P(LINE_VS, LINE_FS, '', LN),
      bg: P(QUAD_VS, BG_FS), down: P(QUAD_VS, DOWN_FS), up: P(QUAD_VS, UP_FS), comp: P(QUAD_VS, COMP_FS),
      column: P(COLUMN_VS, PRISM_FS, '', CO), columnDepth: P(COLUMN_VS, PRISM_FS, '#define DEPTH', CO),
      point: P(POINT_VS, POINT_FS, '', POS), adot: P(ADOT_VS, ADOT_FS, '', POS), glow: P(GLOW_VS, GLOW_FS, '', GL),
      terrainPick: P(TERRAIN_VS, TERRAIN_FS, '#define PICK', POS), columnPick: P(COLUMN_VS, PRISM_FS, '#define PICK', CO),
      glowPick: P(GLOW_VS, GLOW_FS, '#define PICK', GL),
      prism: P(PRISM_VS, PRISM_FS, '', PR), prismPick: P(PRISM_VS, PRISM_FS, '#define PICK', PR), prismDepth: P(PRISM_VS, PRISM_FS, '#define DEPTH', PR),
    };
    // any program not compiled yet is compiled on first use
    this.p = new Proxy({}, { get: (c, k) => c[k] || (c[k] = this.defs[k]()) });
    // Programs proven compiled and linked. Layers whose program isn't warm yet are skipped,
    // so the first frame waits only for the core set (see ready() and warmRest()).
    this.warm = new Set();
    this.emptyVao = gl.createVertexArray();
    this.state = {
      light: 1, sunAz: 315, sunAlt: 32, drape: 0, sonar: 0, rise: 0, exag: 1, roads: 1, stores: 0, arcs: 0,
      cand: new Float32Array(10), arcOn: new Float32Array(10), ringSel: -1, ringHover: -1, ringGrow: 0, focus: 0, extrude: 0, hover: -1, sel: -1, fade: 1, bloom: 0, areas: 0,
    };
    this.colRad = 0.0105;
    this.E = 4.0;                                 // vertical exaggeration
    this.shadowDirty = true;
    this.scale = 1;                               // dynamic resolution
    this.pick = { pending: null, result: -1 };
  }

  // --------------------------------------------------------- geometry
  build() {
    const gl = this.gl, g = this.doc.geo, doc = this.doc;
    // Tract data textures
    const n = 128;
    this.tractData = new Float32Array(n * 4);
    this.colorData = new Uint8Array(n * 4);
    this.tractTex = texture(gl, n, 1, gl.RGBA32F, gl.RGBA, gl.FLOAT, null, gl.NEAREST);
    this.colorTex = texture(gl, n, 2, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, null, gl.NEAREST);   // row 0 class colour + column style, row 1 focus (R)
    this.focusData = new Uint8Array(n * 4).fill(255);
    gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 1, n, 1, gl.RGBA, gl.UNSIGNED_BYTE, this.focusData);
    this.setTractValues();

    // Ring stream: SNORM16 positions straight from the file
    const ringBuf = buffer(gl, g.ring_pos), ridBuf = buffer(gl, g.vert_id);
    const triIdx = buffer(gl, g.tri_idx, gl.ELEMENT_ARRAY_BUFFER);
    this.nTri = g.tri_idx.length;
    // prism tops
    this.topsVao = vao(gl, [
      { buf: ringBuf, loc: 0, size: 2, type: gl.SHORT, norm: true },
      { buf: ridBuf, loc: 1, size: 1, type: gl.UNSIGNED_BYTE },
    ], triIdx);

    // prism walls: one quad per ring edge
    const pos = g.ring_pos, Q = 32767;
    const walls = [], widx = [];
    let wv = 0;
    eachRun(g.ring_len, (s, cnt) => {
      for (let i = 0; i < cnt; i++) {
        const a = s + i, b = s + ((i + 1) % cnt);
        const ax = pos[a * 2] / Q, ay = pos[a * 2 + 1] / Q, bx = pos[b * 2] / Q, by = pos[b * 2 + 1] / Q;
        let nx = by - ay, ny = -(bx - ax); const l = Math.hypot(nx, ny) || 1; nx /= l; ny /= l;
        const id = g.vert_id[a];
        walls.push(ax, ay, id, 0, nx, ny, bx, by, id, 0, nx, ny, ax, ay, id, 1, nx, ny, bx, by, id, 1, nx, ny);
        widx.push(wv, wv + 1, wv + 2, wv + 2, wv + 1, wv + 3); wv += 4;
      }
    });
    const wb = buffer(gl, new Float32Array(walls));
    this.wallsVao = vao(gl, [
      { buf: wb, loc: 0, size: 2, stride: 24, off: 0 }, { buf: wb, loc: 1, size: 1, stride: 24, off: 8 },
      { buf: wb, loc: 2, size: 1, stride: 24, off: 12 }, { buf: wb, loc: 3, size: 2, stride: 24, off: 16 },
    ], buffer(gl, new Uint32Array(widx), gl.ELEMENT_ARRAY_BUFFER));
    this.nWall = widx.length;

    // hex column mesh (walls + cap), instanced per tract
    const cm = [];
    for (let k = 0; k < 6; k++) {
      const a0 = (k / 6) * Math.PI * 2 + Math.PI / 6, a1 = ((k + 1) / 6) * Math.PI * 2 + Math.PI / 6, am = (a0 + a1) / 2;
      const c0 = Math.cos(a0), s0 = Math.sin(a0), c1 = Math.cos(a1), s1 = Math.sin(a1), nx = Math.cos(am), ny = Math.sin(am);
      cm.push(c0, s0, 0, nx, ny, 0, c1, s1, 0, nx, ny, 0, c0, s0, 1, nx, ny, 0, c0, s0, 1, nx, ny, 0, c1, s1, 0, nx, ny, 0, c1, s1, 1, nx, ny, 0);
      cm.push(0, 0, 1, 0, 0, 1, c0, s0, 1, 0, 0, 1, c1, s1, 1, 0, 0, 1);
    }
    const cmb = buffer(gl, new Float32Array(cm));
    const inst = doc.tracts.filter((t) => t.h > 0 || t.h2 > 0 || t.h3 > 0).flatMap((t) => [t.cx, t.cy, t.id]);
    this.nCol = inst.length / 3;
    this.colVao = vao(gl, [
      { buf: cmb, loc: 0, size: 2, stride: 24, off: 0 }, { buf: cmb, loc: 1, size: 1, stride: 24, off: 8 },
      { buf: cmb, loc: 2, size: 3, stride: 24, off: 12 }, { buf: buffer(gl, new Float32Array(inst)), loc: 3, size: 3, div: 1 },
    ]);
    this.nColVerts = cm.length / 6;

    // terrain grid (denser on capable GPUs)
    const N = this.tier === 'low' ? 192 : this.tier === 'mid' ? 288 : 400;
    const gv = new Float32Array((N + 1) * (N + 1) * 2);
    for (let j = 0, k = 0; j <= N; j++) for (let i = 0; i <= N; i++) { gv[k++] = i / N * 2 - 1; gv[k++] = j / N * 2 - 1; }
    const gi = new Uint32Array(N * N * 6);
    for (let j = 0, k = 0; j < N; j++) for (let i = 0; i < N; i++) {
      const a = j * (N + 1) + i, b = a + 1, c = a + N + 1, d = c + 1;
      gi[k++] = a; gi[k++] = b; gi[k++] = c; gi[k++] = c; gi[k++] = b; gi[k++] = d;
    }
    this.gridN = N;
    this.gridIdx = gi;
    this.gridIbo = buffer(gl, gi, gl.ELEMENT_ARRAY_BUFFER);
    this.terrainVao = vao(gl, [{ buf: buffer(gl, gv), loc: 0, size: 2 }], this.gridIbo);
    this.nGrid = gi.length;

    // island skirt
    const sk = [], si = []; let sv = 0;
    eachRun(g.isl_len, (s, cnt) => {
      const p = g.isl_pos;
      for (let i = 0; i < cnt; i++) {
        const a = s + i, b = s + ((i + 1) % cnt);
        const ax = p[a * 2] / Q, ay = p[a * 2 + 1] / Q, bx = p[b * 2] / Q, by = p[b * 2 + 1] / Q;
        let nx = by - ay, ny = -(bx - ax); const l = Math.hypot(nx, ny) || 1; nx /= l; ny /= l;
        sk.push(ax, ay, 0, nx, ny, bx, by, 0, nx, ny, ax, ay, 1, nx, ny, bx, by, 1, nx, ny);
        si.push(sv, sv + 1, sv + 2, sv + 2, sv + 1, sv + 3); sv += 4;
      }
    });
    const skb = buffer(gl, new Float32Array(sk));
    this.skirtVao = vao(gl, [
      { buf: skb, loc: 0, size: 2, stride: 20, off: 0 }, { buf: skb, loc: 1, size: 1, stride: 20, off: 8 }, { buf: skb, loc: 2, size: 2, stride: 20, off: 12 },
    ], buffer(gl, new Uint32Array(si), gl.ELEMENT_ARRAY_BUFFER));
    this.nSkirt = si.length;

    // floor
    this.floorVao = vao(gl, [{ buf: buffer(gl, new Float32Array([-8, -8, 8, -8, -8, 8, 8, 8])), loc: 0, size: 2 }]);

    // lines
    this.cornerBuf = buffer(gl, new Float32Array([0, -1, 1, -1, 0, 1, 1, 1]));
    const segs = (posArr, lens, idOf, filter) => {
      const out = [];
      eachRun(lens, (s, cnt) => {
        if (filter && !filter(s)) return;
        const closed = idOf !== null;
        const m = closed ? cnt : cnt - 1;
        for (let i = 0; i < m; i++) {
          const a = s + i, b = s + ((i + 1) % cnt);
          out.push(posArr[a * 2] / Q, posArr[a * 2 + 1] / Q, 0, posArr[b * 2] / Q, posArr[b * 2 + 1] / Q, 0, idOf ? idOf(a) : 0, 0, 0);
        }
      });
      return new Float32Array(out);
    };
    this.lines = {
      tract: this.lineSet(segs(pos, g.ring_len, (a) => g.vert_id[a])),
      roads1: this.lineSet(segs(g.road_pos, g.road_len, null, (() => { const m = new Set(); let k = 0; g.road_len.forEach((l, i) => { if (g.road_cls[i] === 1) m.add(k); k += l; }); return (s) => m.has(s); })())),
      roads2: this.lineSet(segs(g.road_pos, g.road_len, null, (() => { const m = new Set(); let k = 0; g.road_len.forEach((l, i) => { if (g.road_cls[i] !== 1) m.add(k); k += l; }); return (s) => m.has(s); })())),
      county: this.lineSet(segs(g.cl_pos, g.cl_len, null)),
      edge: this.lineSet(segs(g.isl_pos, g.isl_len, () => 0)),
      // opportunity areas (meta.areas): closed rings in model units; aT carries the distance along the ring, for the dash
      areas: (doc.meta.areas || []).length ? this.lineSet(new Float32Array((doc.meta.areas || []).flatMap((a) => {
        const r = a.ring, n = r.length / 2, out = []; let d = 0;
        for (let i = 0; i < n; i++) {
          const j = (i + 1) % n, L = Math.hypot(r[j * 2] - r[i * 2], r[j * 2 + 1] - r[i * 2 + 1]);
          out.push(r[i * 2], r[i * 2 + 1], 0, r[j * 2], r[j * 2 + 1], 0, 0, d, d + L); d += L;
        }
        return out;
      }))) : null,
    };

    // stores
    this.storeVao = vao(gl, [{ buf: buffer(gl, new Float32Array(doc.stores.flatMap((s) => [s.x, s.y]))), loc: 0, size: 2 }]);
    this.nStores = doc.stores.length;

    // beacons
    const cands = doc.candidates.slice(0, 10);
    this.nCand = cands.length;
    const cb = buffer(gl, new Float32Array(cands.flatMap((c, i) => [c.x, c.y, 0, i])));
    this.glowVao = vao(gl, [
      { buf: this.cornerQuad(), loc: 0, size: 2 },
      { buf: cb, loc: 1, size: 3, stride: 16, div: 1 },
      { buf: cb, loc: 2, size: 1, stride: 16, off: 12, div: 1 },
    ]);
    this.arcSet = null;

    this.fullscreen();
  }

  cornerQuad() { return this._cq || (this._cq = buffer(this.gl, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]))); }

  lineSet(data) {
    const gl = this.gl;
    const b = buffer(gl, data);
    const v = vao(gl, [
      { buf: this.cornerBuf, loc: 0, size: 2 },
      { buf: b, loc: 1, size: 3, stride: 36, off: 0, div: 1 }, { buf: b, loc: 2, size: 3, stride: 36, off: 12, div: 1 },
      { buf: b, loc: 3, size: 1, stride: 36, off: 24, div: 1 }, { buf: b, loc: 4, size: 2, stride: 36, off: 28, div: 1 },
    ]);
    return { vao: v, n: data.length / 9, buf: b };
  }

  setTractValues() {
    const gl = this.gl;
    for (const t of this.doc.tracts) {
      const o = t.id * 4;
      this.tractData[o] = t.h || 0;
      this.tractData[o + 1] = t.emax;
      this.tractData[o + 2] = 0;
      this.tractData[o + 3] = t.cls;
    }
    this.setColorMode(this.colorMode || (this.doc.meta.spend_labels ? 'spend' : 'dist'), false);
    this.setMetric(this.metric || 1);
  }

  // tract fill: 'spend' (food-at-home spending per sq mi, as 2D's base), 'reach' (grey miles to a store) or 'dist'
  setColorMode(mode, upload = true) {
    this.colorMode = mode;
    for (const t of this.doc.tracts) {
      const o = t.id * 4, c = hex(tractFill(t, mode));
      this.colorData[o] = c[0] * 255; this.colorData[o + 1] = c[1] * 255; this.colorData[o + 2] = c[2] * 255;
    }
    if (upload) { const gl = this.gl; gl.bindTexture(gl.TEXTURE_2D, this.colorTex); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, 128, 1, gl.RGBA, gl.UNSIGNED_BYTE, this.colorData); }
  }

  // column style per tract, in the colour texture's alpha: 255 firm, 170 uncertain (hatched), 85 neutral
  styleColumns(which) {
    for (const t of this.doc.tracts) {
      const a = which === 3 ? 255 : which === 2 ? (t.veh_uncert ? 170 : t.veh_flag ? 255 : 85) : (t.la_uncert ? 170 : 255);
      this.colorData[t.id * 4 + 3] = a;
    }
    const gl = this.gl;
    gl.bindTexture(gl.TEXTURE_2D, this.colorTex);
    gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, 128, 1, gl.RGBA, gl.UNSIGNED_BYTE, this.colorData);
  }

  uploadTract() {
    const gl = this.gl;
    gl.bindTexture(gl.TEXTURE_2D, this.tractTex);
    gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, 128, 1, gl.RGBA, gl.FLOAT, this.tractData);
    this.shadowDirty = true;
  }

  // which height: 1 = the analysis's access metric, 2 = no-car households far from a store, 3 = residents' food-at-home spending
  // dens: with whole tracts extruded, the market height is spending per square mile (h3d), not the total (h3)
  setMetric(which, dens = this.metricDens) {
    this.metric = which; this.metricDens = !!dens;
    for (const t of this.doc.tracts) this.tractData[t.id * 4] = (which === 3 ? (dens && t.h3d != null ? t.h3d : t.h3) : which === 2 ? t.h2 : t.h) || 0;
    this.uploadTract();
    this.styleColumns(which);
  }

  // focus: tracts in `ids` stay bright, the rest recede; amount (0..1) is tweened via state.focus
  setFocus(ids) {
    this.focusData.fill(ids ? 0 : 255);
    if (ids) for (const id of ids) this.focusData[id * 4] = 255;
    const gl = this.gl;
    gl.bindTexture(gl.TEXTURE_2D, this.colorTex);
    gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 1, 128, 1, gl.RGBA, gl.UNSIGNED_BYTE, this.focusData);
    this.shadowDirty = true;
  }

  // stagger: 0..1 per tract, controls when it rises (wave from a point)
  setStagger(fx, fy) {
    let mx = 0;
    const d = this.doc.tracts.map((t) => { const v = Math.hypot(t.cx - fx, t.cy - fy); mx = Math.max(mx, v); return v; });
    this.doc.tracts.forEach((t, i) => { this.tractData[t.id * 4 + 2] = d[i] / mx; });
    this.uploadTract();
  }

  // --------------------------------------------------------- textures
  async loadDem(url, size) {
    const gl = this.gl;
    const { h, rg } = await decodeDem(url, size);
    const tex = texture(gl, size, size, gl.RG16F, gl.RG, gl.FLOAT, rg, gl.LINEAR);
    if (this.demTex) gl.deleteTexture(this.demTex);
    this.demTex = tex; this.demSize = size; this.heights = h;
    this.shadowDirty = true;
  }

  // CPU bilinear ground height in metres (for arcs, labels)
  heightAt(x, y) {
    const n = this.demSize, h = this.heights;
    const u = (0.5 + 0.5 * x) * n - 0.5, v = (0.5 - 0.5 * y) * n - 0.5;
    const i = Math.max(0, Math.min(n - 2, Math.floor(u))), j = Math.max(0, Math.min(n - 2, Math.floor(v)));
    const fx = Math.min(Math.max(u - i, 0), 1), fy = Math.min(Math.max(v - j, 0), 1);
    const a = h[j * n + i], b = h[j * n + i + 1], c = h[(j + 1) * n + i], d = h[(j + 1) * n + i + 1];
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy;
  }
  zm() { return this.E * this.state.exag / 43500; }
  groundZ(x, y) { return this.heightAt(x, y) * this.zm(); }
  // CPU twin of the shaders' surfZ for one tract id: prism top while prisms are up, else the ground
  surfaceAt(id, x, y) {
    const s = this.state, g = this.groundZ(x, y), o = id * 4, h = this.tractData[o];
    if (!(s.extrude > 0.5 && s.rise > 0) || !id || !(h > 0)) return g;
    let r = Math.min(1, Math.max(0, (s.rise - this.tractData[o + 2] * 0.55) / 0.45)); r = r * r * (3 - 2 * r);
    return g + 0.0004 + (this.tractData[o + 1] * this.zm() + h * HMAX * Math.max(s.exag, 0.02) - g - 0.0004) * r;
  }

  buildIdMap() {
    const gl = this.gl, g = this.doc.geo;
    const S = this.tier === 'low' ? 1024 : 2048;
    this.idTex = texture(gl, S, S, gl.RG8, gl.RG, gl.UNSIGNED_BYTE, null, gl.NEAREST);
    const f = fbo(gl, this.idTex);
    gl.bindFramebuffer(gl.FRAMEBUFFER, f);
    gl.viewport(0, 0, S, S);
    gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
    const u = use(gl, this.p.idmap);
    gl.disable(gl.DEPTH_TEST); gl.disable(gl.BLEND);
    gl.colorMask(true, false, false, false);
    gl.bindVertexArray(this.topsVao);
    gl.drawElements(gl.TRIANGLES, this.nTri, gl.UNSIGNED_SHORT, 0);
    // lakes -> green channel
    const lv = vao(gl, [{ buf: buffer(gl, g.lake_pos), loc: 0, size: 2, type: gl.SHORT, norm: true }], buffer(gl, g.lake_idx, gl.ELEMENT_ARRAY_BUFFER));
    gl.colorMask(false, true, false, false);
    gl.bindVertexArray(lv);
    gl.vertexAttrib1f(1, 0);
    gl.drawElements(gl.TRIANGLES, g.lake_idx.length, gl.UNSIGNED_SHORT, 0);
    gl.colorMask(true, true, true, true);
    gl.bindVertexArray(null);
    // low-res readback of the island mask to skip terrain cells outside it
    const M = 128, mt = texture(gl, M, M, gl.RG8, gl.RG, gl.UNSIGNED_BYTE, null, gl.NEAREST), mf = fbo(gl, mt);
    gl.bindFramebuffer(gl.FRAMEBUFFER, mf); gl.viewport(0, 0, M, M); gl.clear(gl.COLOR_BUFFER_BIT);
    gl.colorMask(true, false, false, false);
    gl.bindVertexArray(this.topsVao);
    gl.drawElements(gl.TRIANGLES, this.nTri, gl.UNSIGNED_SHORT, 0);
    gl.colorMask(true, true, true, true);
    const px = new Uint8Array(M * M * 4);
    gl.readPixels(0, 0, M, M, gl.RGBA, gl.UNSIGNED_BYTE, px);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.deleteFramebuffer(f); gl.deleteFramebuffer(mf); gl.deleteTexture(mt);
    // keep grid cells whose (dilated) mask cell is inside
    const dil = new Uint8Array(M * M);
    for (let j = 0; j < M; j++) for (let i = 0; i < M; i++) {
      if (!px[(j * M + i) * 4]) continue;
      for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) {
        const ii = i + di, jj = j + dj;
        if (ii >= 0 && jj >= 0 && ii < M && jj < M) dil[jj * M + ii] = 1;
      }
    }
    const N = this.gridN, gi = this.gridIdx, kept = new Uint32Array(gi.length);
    let nk = 0;
    for (let j = 0; j < N; j++) {
      const mj = Math.floor((1 - ((j + 0.5) / N * 2 - 1)) * 0.5 * M) * M;
      for (let i = 0; i < N; i++) {
        if (!dil[mj + Math.floor((i + 0.5) / N * M)]) continue;
        const k = (j * N + i) * 6;
        for (let q = 0; q < 6; q++) kept[nk++] = gi[k + q];
      }
    }
    gl.bindVertexArray(this.terrainVao);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, this.gridIbo);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, kept.subarray(0, nk), gl.STATIC_DRAW);
    gl.bindVertexArray(null);
    this.nGrid = nk; this.gridIdx = null;
  }

  // straight-line miles to the nearest store, as a texture (computed, not shipped)
  async buildDistField() {
    const N = 256, d = await distField(this.doc.stores, N);
    this.distTex = texture(this.gl, N, N, this.gl.R16F, this.gl.RED, this.gl.FLOAT, d, this.gl.LINEAR);
  }

  // Compile every program, one per task, then wait (without blocking) for
  // the driver's parallel compile to finish the ones the first frame needs.
  // First frame: only the 7 core programs (terrain, sides, floor, sky, lines, composite, id map).
  // On a phone each program can cost hundreds of ms to compile (ANGLE/Metal), so compiling all
  // 20 up front held the first frame for seconds. The rest are warmed after it (warmRest).
  async ready(maxMs = 400) {   // never wait long for a "done" flag: a driver that reports it lazily would hold the first frame
    const gl = this.gl, ext = gl.getExtension('KHR_parallel_shader_compile');
    const pause = () => new Promise((r) => (window.scheduler && scheduler.yield ? scheduler.yield().then(r) : setTimeout(r, 0)));
    const core = ['idmap', 'terrain', 'skirt', 'floor', 'bg', 'line', 'comp'];
    for (const k of core) { this.p[k]; await pause(); }           // queue the compiles
    if (ext) {
      const t0 = performance.now();
      while (performance.now() - t0 < maxMs && !core.every((k) => gl.getProgramParameter(this.p[k], ext.COMPLETION_STATUS_KHR))) {
        await new Promise((r) => requestAnimationFrame(r));
      }
    }
    for (const k of core) { this.warmOne(k); await pause(); }
  }
  warmOne(k) { const p = this.p[k]; if (p._check) p._check(); this.warm.add(k); }
  // Warm the rest one per idle task, most needed first; onEach() is told after each.
  async warmRest(onEach) {
    const order = ['terrainDepth', 'skirtDepth', 'point', 'glow', 'adot', 'column', 'columnDepth', 'terrainPick', 'columnPick', 'glowPick', 'prism', 'prismDepth', 'prismPick', 'down', 'up'];
    const idle = () => new Promise((r) => (window.requestIdleCallback ? requestIdleCallback(r, { timeout: 120 }) : setTimeout(r, 16)));
    for (const k of order) {
      if (this.warm.has(k)) continue;
      await idle();
      this.warmOne(k);
      if (k === 'skirtDepth' || k === 'columnDepth' || k === 'prismDepth') this.shadowDirty = true;
      onEach && onEach(k);
    }
  }

  setArcs(arcs) {          // arcs: [{cand, x0,y0, x1,y1}]; heights are placed on the GPU (line mode 3)
    const data = [], dots = [];
    for (const a of arcs) {
      const S = 32;
      for (let i = 1; i <= S; i++) {
        const t0 = (i - 1) / S, t = i / S;
        data.push(a.x0 + (a.x1 - a.x0) * t0, a.y0 + (a.y1 - a.y0) * t0, 0, a.x0 + (a.x1 - a.x0) * t, a.y0 + (a.y1 - a.y0) * t, 0, a.cand, t0, t);
      }
      dots.push(a.x1, a.y1, a.cand);
    }
    if (this.arcSet) this.gl.deleteVertexArray(this.arcSet.vao);
    this.arcSet = data.length ? this.lineSet(new Float32Array(data)) : null;
    this.arcDots = dots.length ? { vao: vao(this.gl, [{ buf: buffer(this.gl, new Float32Array(dots)), loc: 0, size: 3 }]), n: dots.length / 3 } : null;
  }

  // ------------------------------------------------------- framebuffers
  fullscreen() {
    const gl = this.gl;
    this.msaa = this.tier === 'high' ? Math.min(4, gl.getParameter(gl.MAX_SAMPLES)) : 0;
    this.shadowSize = this.tier === 'low' ? 1024 : 2048;
    this.shadowTex = texture(gl, this.shadowSize, this.shadowSize, gl.DEPTH_COMPONENT24, gl.DEPTH_COMPONENT, gl.UNSIGNED_INT, null, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_FUNC, gl.LEQUAL);
    this.shadowFbo = fbo(gl, null, this.shadowTex);
    // pick target: 1x1 colour + depth
    this.pickTex = texture(gl, 1, 1, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, null, gl.NEAREST);
    const prb = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, prb); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, 1, 1);
    this.pickFbo = fbo(gl, this.pickTex, prb);
    this.pbo = gl.createBuffer(); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, this.pbo); gl.bufferData(gl.PIXEL_PACK_BUFFER, 4, gl.STREAM_READ); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null);
    this.W = 0; this.H = 0;
  }

  resize(w, h) {
    const gl = this.gl;
    if (w === this.W && h === this.H) return;
    this.W = w; this.H = h;
    const del = (k, f) => { if (this[k]) f.call(gl, this[k]); };
    del('sceneTex', gl.deleteTexture); del('sceneFbo', gl.deleteFramebuffer); del('msFbo', gl.deleteFramebuffer);
    del('msColor', gl.deleteRenderbuffer); del('depthRb', gl.deleteRenderbuffer);
    this.sceneTex = texture(gl, w, h, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, null, gl.LINEAR);
    this.depthRb = gl.createRenderbuffer();
    gl.bindRenderbuffer(gl.RENDERBUFFER, this.depthRb);
    if (this.msaa) {
      gl.renderbufferStorageMultisample(gl.RENDERBUFFER, this.msaa, gl.DEPTH_COMPONENT24, w, h);
      this.msColor = gl.createRenderbuffer();
      gl.bindRenderbuffer(gl.RENDERBUFFER, this.msColor);
      gl.renderbufferStorageMultisample(gl.RENDERBUFFER, this.msaa, gl.RGBA8, w, h);
      this.msFbo = gl.createFramebuffer();
      gl.bindFramebuffer(gl.FRAMEBUFFER, this.msFbo);
      gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.RENDERBUFFER, this.msColor);
      gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, this.depthRb);
      this.sceneFbo = fbo(gl, this.sceneTex);
    } else {
      gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, w, h);
      this.sceneFbo = fbo(gl, this.sceneTex, this.depthRb);
    }
    // bloom chain
    (this.bloomTex || []).forEach((t) => gl.deleteTexture(t));
    (this.bloomFbo || []).forEach((f) => gl.deleteFramebuffer(f));
    this.bloomTex = []; this.bloomFbo = []; this.bloomSz = [];
    let bw = w, bh = h;
    const levels = this.tier === 'low' ? 3 : 5;
    for (let i = 0; i < levels; i++) {
      bw = Math.max(1, bw >> 1); bh = Math.max(1, bh >> 1);
      const t = texture(gl, bw, bh, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, null, gl.LINEAR);
      this.bloomTex.push(t); this.bloomFbo.push(fbo(gl, t)); this.bloomSz.push([bw, bh]);
    }
  }

  // ------------------------------------------------------------ frame
  sunDir() {
    const s = this.state, az = s.sunAz * Math.PI / 180, al = s.sunAlt * Math.PI / 180;
    return [Math.sin(az) * Math.cos(al), Math.cos(az) * Math.cos(al), Math.sin(al)];
  }

  sunVP() {
    const L = this.sunDir(), c = [0, 0, 0.05];
    const e = [c[0] + L[0] * 3, c[1] + L[1] * 3, c[2] + L[2] * 3];
    const view = m4.look(e, c, Math.abs(L[2]) > 0.99 ? [0, 1, 0] : [0, 0, 1]);
    return m4.mul(m4.ortho(-1.45, 1.45, -1.45, 1.45, 0.5, 6), view);
  }

  bindCommon(u, vp, eye) {
    const gl = this.gl, s = this.state;
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.demTex); gl.uniform1i(u.uDem, 0);
    gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, this.tractTex); gl.uniform1i(u.uTract, 1);
    gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, this.shadowTex); gl.uniform1i(u.uShadow, 2);
    gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, this.colorTex); gl.uniform1i(u.uColors, 3);
    gl.activeTexture(gl.TEXTURE4); gl.bindTexture(gl.TEXTURE_2D, this.idTex); gl.uniform1i(u.uId, 4);
    gl.activeTexture(gl.TEXTURE5); gl.bindTexture(gl.TEXTURE_2D, this.distTex || (this.distTex0 || (this.distTex0 = texture(gl, 1, 1, gl.R16F, gl.RED, gl.FLOAT, new Float32Array([99]), gl.NEAREST)))); gl.uniform1i(u.uDist, 5);
    gl.uniform1f(u.uZm, this.zm());
    gl.uniform1f(u.uRise, s.rise); gl.uniform1f(u.uHmax, HMAX * Math.max(s.exag, 0.02));
    gl.uniform1f(u.uPrism, s.extrude > 0.5 && s.rise > 0 ? 1 : 0);
    gl.uniformMatrix4fv(u.uVP, false, vp);
    if (eye) gl.uniform3fv(u.uEye, eye);
    gl.uniformMatrix4fv(u.uSunVP, false, this.sunMat);
    gl.uniform1f(u.uShadowTexel, 1 / this.shadowSize);
    gl.uniform3fv(u.uSun, this.sunDir());
    gl.uniform1f(u.uLight, s.light);
    gl.uniform1f(u.uHover, s.hover); gl.uniform1f(u.uSel, s.sel);
    gl.uniform1f(u.uTime, this.time);
    gl.uniform1f(u.uBase, BASE);
  }

  drawVolumes(vp, eye, variant) {   // variant: '' | 'Pick' | 'Depth'
    const gl = this.gl, s = this.state;
    if (s.rise <= 0) return;
    if (!this.warm.has((s.extrude > 0.5 ? 'prism' : 'column') + variant)) return;   // not compiled yet: skip this layer
    let u;
    if (s.extrude > 0.5) {
      u = use(gl, this.p['prism' + variant]); this.bindCommon(u, vp, eye);
      if (variant === 'Depth') { gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, null); }
      gl.uniform1f(u.uTop, 0); gl.bindVertexArray(this.wallsVao); gl.drawElements(gl.TRIANGLES, this.nWall, gl.UNSIGNED_INT, 0);
      gl.uniform1f(u.uTop, 1); gl.bindVertexArray(this.topsVao); gl.vertexAttrib1f(2, 1); gl.vertexAttrib2f(3, 0, 0);
      gl.drawElements(gl.TRIANGLES, this.nTri, gl.UNSIGNED_SHORT, 0);
    } else if (this.nCol) {
      u = use(gl, this.p['column' + variant]); this.bindCommon(u, vp, eye);
      if (variant === 'Depth') { gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, null); }
      gl.uniform1f(u.uTop, -1); gl.uniform1f(u.uRad, this.colRad); gl.uniform1f(u.uFocus, s.focus);
      gl.bindVertexArray(this.colVao); gl.drawArraysInstanced(gl.TRIANGLES, 0, this.nColVerts, this.nCol);
    }
  }

  drawShadow() {
    const gl = this.gl;
    this.sunMat = this.sunVP();
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.shadowFbo);
    gl.viewport(0, 0, this.shadowSize, this.shadowSize);
    gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.disable(gl.BLEND);
    gl.clear(gl.DEPTH_BUFFER_BIT);
    if (!this.warm.has('terrainDepth') || !this.warm.has('skirtDepth')) { this.shadowDirty = false; return; }   // lit everywhere for now
    // the shadow sampler must not be bound while we render into it
    let u = use(gl, this.p.terrainDepth); this.bindCommon(u, this.sunMat);
    gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, null);
    gl.bindVertexArray(this.terrainVao); gl.drawElements(gl.TRIANGLES, this.nGrid, gl.UNSIGNED_INT, 0);
    u = use(gl, this.p.skirtDepth); this.bindCommon(u, this.sunMat);
    gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, null);
    gl.bindVertexArray(this.skirtVao); gl.drawElements(gl.TRIANGLES, this.nSkirt, gl.UNSIGNED_INT, 0);
    this.drawVolumes(this.sunMat, null, 'Depth');
    this.shadowDirty = false;
  }

  drawLines(set, mode, color, width, opts = {}) {
    if (!set || !set.n) return;
    const gl = this.gl;
    const u = use(gl, this.p.line);
    this.bindCommon(u, this.vp, this.eye);
    gl.uniform2f(u.uRes, this.W / 2, this.H / 2);
    gl.uniform1f(u.uMode, mode); gl.uniform1f(u.uLift, opts.lift ?? 0.0006);
    gl.uniform1f(u.uWidth, width * this.pxScale);
    gl.uniform4fv(u.uColor, color);
    gl.uniform3fv(u.uHiColor, opts.hi || [1, 1, 1]);
    gl.uniform1f(u.uFlow, opts.flow ? 1 : 0);
    gl.uniform1f(u.uGlow, opts.glow || 0);
    gl.uniform1fv(u.uCandOn, opts.on || this.state.cand);
    gl.uniform1f(u.uDash, opts.dash || 0);
    if (!opts.hover) { gl.uniform1f(u.uHover, -1); gl.uniform1f(u.uSel, -1); }
    gl.bindVertexArray(set.vao);
    gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, set.n);
  }

  // site rings: constant on-screen size (ringK = world units per CSS px per unit of distance, set by the caller)
  drawRings(prog, vp, eye) {
    const gl = this.gl, s = this.state, u = use(gl, prog);
    this.bindCommon(u, vp, eye);
    gl.uniform1fv(u.uCandOn, s.cand);
    gl.uniform1f(u.uRingK, this.ringK || 0.001);
    gl.uniform1f(u.uSelIdx, s.ringSel); gl.uniform1f(u.uHovIdx, s.ringHover); gl.uniform1f(u.uGrow, s.ringGrow);
    gl.bindVertexArray(this.glowVao);
    gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, this.nCand);
  }

  drawSolids(vp, eye, pick) {
    const gl = this.gl, s = this.state;
    let u;
    gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.disable(gl.BLEND);
    u = use(gl, pick ? this.p.terrainPick : this.p.terrain);
    this.bindCommon(u, vp, eye);
    if (!pick) {
      gl.uniform1f(u.uDemTexel, 1 / this.demSize); gl.uniform1f(u.uEmin, this.doc.meta.emin);
      const br = (this.doc.meta.breaks || [1, 2, 5, 10]).concat([0, 0, 0, 0]).slice(0, 4); gl.uniform4fv(u.uBreaks, br);
      gl.uniform1f(u.uDrape, s.drape); gl.uniform1f(u.uSonar, s.sonar);
      gl.uniform4fv(u.uCand, this.candUniform); gl.uniform1i(u.uNC, this.nCand);
    }
    gl.bindVertexArray(this.terrainVao); gl.drawElements(gl.TRIANGLES, this.nGrid, gl.UNSIGNED_INT, 0);
    this.drawVolumes(vp, eye, pick ? 'Pick' : '');
    if (!pick) {
      u = use(gl, this.p.skirt); this.bindCommon(u, vp, eye);
      gl.bindVertexArray(this.skirtVao); gl.drawElements(gl.TRIANGLES, this.nSkirt, gl.UNSIGNED_INT, 0);
    }
  }

  render(cam, time) {
    const gl = this.gl, s = this.state;
    this.time = time;
    const w = this.W, h = this.H;
    this.vp = cam.vp; this.eye = cam.eye;
    this.pxScale = this.pixelRatio * this.scale;
    this.candUniform = this.candUniform || new Float32Array(40);
    this.doc.candidates.slice(0, 10).forEach((c, i) => {
      this.candUniform.set([c.x, c.y, c.radius_mi || 2, s.cand[i]], i * 4);
    });
    if (this.shadowDirty || !this.sunMat) this.drawShadow();

    gl.bindFramebuffer(gl.FRAMEBUFFER, this.msaa ? this.msFbo : this.sceneFbo);
    gl.viewport(0, 0, w, h);
    gl.clearColor(0, 0, 0, 0); gl.clearDepth(1);
    gl.depthMask(true);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    // background
    gl.disable(gl.DEPTH_TEST);
    let u = use(gl, this.p.bg);
    gl.uniform3fv(u.uBg, BG); gl.uniform1f(u.uLight, s.light);
    gl.bindVertexArray(this.emptyVao); gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.enable(gl.DEPTH_TEST);
    // floor
    u = use(gl, this.p.floor); this.bindCommon(u, this.vp, this.eye);
    gl.uniform1f(u.uZ, BASE - 0.002); gl.uniform3fv(u.uBg, BG);
    gl.bindVertexArray(this.floorVao); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    this.drawSolids(this.vp, this.eye, false);

    // lines (premultiplied alpha, keep destination alpha = glow mask)
    gl.enable(gl.BLEND); gl.depthMask(false);
    gl.blendFuncSeparate(gl.ONE, gl.ONE_MINUS_SRC_ALPHA, gl.ZERO, gl.ONE);
    const L = this.lines;
    if (s.roads > 0) {
      this.drawLines(L.roads2, 0, [0.68, 0.68, 0.7, 0.5 * s.roads], 1.1);
      this.drawLines(L.roads1, 0, [0.56, 0.56, 0.58, 0.85 * s.roads], 2.0);
    }
    this.drawLines(L.tract, 0, [1, 1, 1, 0.35 + 0.4 * s.drape], 0.9, { hover: true, hi: NAVY });
    this.drawLines(L.county, 0, [0.43, 0.43, 0.45, 0.9], 2.2);
    if (L.areas && s.areas > 0) this.drawLines(L.areas, 0, [0.016, 0.118, 0.259, 0.85 * s.areas], 1.8, { dash: 150, lift: 0.0012 });
    if (s.rise > 0 && s.extrude > 0.5) this.drawLines(L.tract, 1, [1, 1, 1, 0.9 * Math.min(1, s.rise * 2)], 1.0, { hover: true, hi: NAVY, lift: 0.0003 });
    // stores
    if (s.stores > 0 && this.warm.has('point')) {
      u = use(gl, this.p.point); this.bindCommon(u, this.vp, this.eye);
      gl.uniform1f(u.uSize, 7 * this.pxScale); gl.uniform1f(u.uAlpha, s.stores);
      gl.bindVertexArray(this.storeVao); gl.drawArrays(gl.POINTS, 0, this.nStores);
    }
    // arcs + beacons (same premultiplied blending)
    const arcOn = this.arcOnNow || (this.arcOnNow = new Float32Array(10));
    for (let i = 0; i < 10; i++) arcOn[i] = s.arcOn[i] * s.arcs;
    if (this.arcSet && s.arcs > 0) {
      this.drawLines(this.arcSet, 3, [...NAVY, 0.9], 1.6, { flow: true, on: arcOn });
      if (this.arcDots && this.warm.has('adot')) {
        u = use(gl, this.p.adot); this.bindCommon(u, this.vp, this.eye);
        gl.uniform1f(u.uSize, 8 * this.pxScale); gl.uniform1f(u.uAlpha, 1); gl.uniform1fv(u.uCandOn, arcOn);
        gl.bindVertexArray(this.arcDots.vao); gl.drawArrays(gl.POINTS, 0, this.arcDots.n);
      }
    }
    if (this.nCand && this.warm.has('glow')) this.drawRings(this.p.glow, this.vp, this.eye);
    gl.disable(gl.BLEND); gl.depthMask(true);

    if (this.msaa) {
      gl.bindFramebuffer(gl.READ_FRAMEBUFFER, this.msFbo);
      gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, this.sceneFbo);
      gl.blitFramebuffer(0, 0, w, h, 0, 0, w, h, gl.COLOR_BUFFER_BIT, gl.NEAREST);
    }
    gl.disable(gl.DEPTH_TEST);
    gl.bindVertexArray(this.emptyVao);
    // bloom: downsample chain (first pass extracts rgb * glow mask)
    const lv = this.bloomTex.length;
    if (s.bloom > 0 && this.warm.has('up')) {
      u = use(gl, this.p.down);
      let src = this.sceneTex, sw = w, sh = h;
      for (let i = 0; i < lv; i++) {
        gl.bindFramebuffer(gl.FRAMEBUFFER, this.bloomFbo[i]);
        gl.viewport(0, 0, this.bloomSz[i][0], this.bloomSz[i][1]);
        gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, src); gl.uniform1i(u.uTex, 0);
        gl.uniform2f(u.uTexel, 1 / sw, 1 / sh); gl.uniform1f(u.uFirst, i === 0 ? 1 : 0);
        gl.drawArrays(gl.TRIANGLES, 0, 3);
        src = this.bloomTex[i]; [sw, sh] = this.bloomSz[i];
      }
      u = use(gl, this.p.up);
      gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);
      for (let i = lv - 1; i > 0; i--) {
        gl.bindFramebuffer(gl.FRAMEBUFFER, this.bloomFbo[i - 1]);
        gl.viewport(0, 0, this.bloomSz[i - 1][0], this.bloomSz[i - 1][1]);
        gl.bindTexture(gl.TEXTURE_2D, this.bloomTex[i]); gl.uniform1i(u.uTex, 0);
        gl.uniform2f(u.uTexel, 1 / this.bloomSz[i][0], 1 / this.bloomSz[i][1]);
        gl.drawArrays(gl.TRIANGLES, 0, 3);
      }
      gl.disable(gl.BLEND);
    }
    // composite to screen
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.viewport(0, 0, this.canvas.width, this.canvas.height);
    u = use(gl, this.p.comp);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.sceneTex); gl.uniform1i(u.uScene, 0);
    gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, this.bloomTex[0]); gl.uniform1i(u.uBloom, 1);
    gl.uniform1f(u.uBloomK, s.bloom > 0 ? 0.85 * s.bloom : 0);
    gl.uniform1f(u.uFade, s.fade); gl.uniform1f(u.uTime, time); gl.uniform2f(u.uRes, w, h);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    this.resolvePick();
  }

  // GPU picking into a 1x1 target, read back asynchronously (no pipeline stall)
  requestPick(px, py, cam) {
    if (this.pick.fence || !this.warm.has('terrainPick') || !this.warm.has('glowPick')) return false;   // busy: caller retries
    const gl = this.gl;
    const W = this.canvas.clientWidth, H = this.canvas.clientHeight;
    const nx = px / W * 2 - 1, ny = 1 - py / H * 2, sx = W, sy = H;
    const A = new Float32Array([sx, 0, 0, 0, 0, sy, 0, 0, 0, 0, 1, 0, -nx * sx, -ny * sy, 0, 1]);
    const vp = m4.mul(A, cam.vp);
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.pickFbo);
    gl.viewport(0, 0, 1, 1);
    gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    this.drawSolids(vp, cam.eye, true);
    if (this.nCand) { gl.enable(gl.DEPTH_TEST); this.drawRings(this.p.glowPick, vp, cam.eye); }
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, this.pbo);
    gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, 0);
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    this.pick.fence = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0);
    gl.flush();
    return true;
  }

  resolvePick() {
    const gl = this.gl, f = this.pick.fence;
    if (!f) return;
    const st = gl.clientWaitSync(f, 0, 0);
    if (st === gl.TIMEOUT_EXPIRED) return;
    gl.deleteSync(f); this.pick.fence = null;
    const out = new Uint8Array(4);
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, this.pbo);
    gl.getBufferSubData(gl.PIXEL_PACK_BUFFER, 0, out);
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null);
    this.pick.result = out[3] ? out[0] : 0;
    if (this.onPick) this.onPick(this.pick.result);
  }
}
