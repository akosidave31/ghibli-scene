"""Ghibli-inspired countryside for vork: writes /content/frame/ghibli.json (10 s, 24 fps per shot)."""
import json, math, random, os
import numpy as np
random.seed(11)
OUT = os.path.expanduser("~/ghibli-scene/output")
GEO = os.path.join(OUT, "geo")
os.makedirs(GEO, exist_ok=True)
CAM = np.array([0, 3.0, 15.0])
FPS = 24
DUR = 10
SHOT = os.environ.get("SHOT", "1")

# Indoor camera for SHOT 2
if SHOT == "2":
    CAM = np.array([0.7, 1.2, -0.5])  # Just inside front doorway, child eye height, slightly right

def C(h):  # hex colour to linear RGB
    v = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return [round(x/12.92 if x <= 0.04045 else ((x+0.055)/1.055)**2.4, 5) for x in v]

# ------------------------------------------------------------------ PALETTE (all material colours as named hex)
PALETTE = {
    # Cottage
    "wall_sun":       "f4e3b8", "wall_shade":      "b9a58c",
    "roofA_sun":      "d9643f", "roofA_shade":     "8e3f45",
    "roofB_sun":      "c4503a", "roofB_shade":     "7c3542",
    "roofD_sun":      "e58450", "roofD_shade":     "96485a",
    # Wood / vegetation
    "wood_sun":       "8a5a3a", "wood_shade":      "4f3636",
    "leaf_sun":       "93bd48", "leaf_shade":      "356248",
    "leafHi_sun":     "c6dc5e", "leafHi_shade":    "74a04a",
    "fg_sun":         "5c9446", "fg_shade":        "2b5442",
    "bush_sun":       "86b473", "bush_shade":      "4f8274",
    "grassA_sun":     "a6cc58", "grassA_shade":    "4f7f52",
    "grassB_sun":     "86b348", "grassB_shade":    "46754f",
    "stone_sun":      "cfc6b2", "stone_shade":     "85808e",
    # Cloth
    "cloth1_sun":     "fbf6ea", "cloth1_shade":    "b9c3d8",
    "cloth2_sun":     "7fb2d6", "cloth2_shade":    "4f6f9c",
    "cloth3_sun":     "eda0a0", "cloth3_shade":    "a4667a",
    # Characters
    "cat_sun":        "eba04c", "cat_shade":       "a4604a",
    "dress_sun":      "de5a4e", "dress_shade":     "8e3c52",
    "skin_sun":       "f4cba2", "skin_shade":      "b97f6e",
    "hair_sun":       "6a4232", "hair_shade":      "3f2a33",
    "hat_sun":        "f0d584", "hat_shade":       "ab8a5c",
    "girl_shadow":    "2f5a2a",
    # Flat emissive / UI
    "glow":           "ffd878", "trim":            "5a3a33",
    "white":          "fff8e8", "yellow":          "ffd23f",
    # Far / mid hills (flat with mist)
    "far_sun":        "8fb8c8", "far_mist":        "d3eaee",
    "mid_sun":        "6ea27f", "mid_mist":        "bcdccd",
    # Ground shader
    "ground_g1":      "9cc454", "ground_g2":       "83b04a",
    "ground_path":    "dcc08a", "ground_shade":    "4a7a54",
    # Doorway / cottage accents
    "doorway":        "ffcc70",
    # Butterflies
    "butterfly_wing": "ff7a1a", "butterfly_edge":  "cc5500", "butterfly_dot":   "7a3010",
    # Smoke puffs
    "puff_white":     "f4f6f8", "puff_sky":        "a9c9e2",
    # Sky light (environment)
    "sky_top":        "1f64b4", "sky_low":         "d6eee4", "sky_white":       "fffaf0", "sky_shade":      "bccde6",
    # Shot 2 - indoor room
    "room_floor":     "8b5e3c", "room_wall_cream": "f5f0e1", "room_window_glow": "ffe8a0",
    "room_table_leg_sun": "6b4426", "room_table_leg_shade": "3d2a1f",
}

# ------------------------------------------------------------------ STYLE (shader constants and sun params)
STYLE = {
    # Shader constants (strings for placeholder replacement)
    "shadow_tint":         "float3(0.25,0.44,0.47)",
    "shadow_tint_amount":  "0.35",
    "gust_speed":          "1.6",
    "gust_push":           "0.9",
    "gust_boost":          "2.5",
    "rim_color":           "float3(1.0, 0.85, 0.5)",
    "rim_amount":          "0.18",
    "dab_amount":          "0.22",
    # Sun node (Python values used directly)
    "sun_translation":     [-12, 5, 8],
    "sun_energy":          5.0,
}

# ------------------------------------------------------------------ shaders
COMMON = """import vork;
float hash21(int2 p){ uint h=uint(p.x)*374761393u+uint(p.y)*668265263u;
  h=(h^(h>>13))*1274126177u; return float(h&0xffffffu)/16777215.0; }
float noise(float2 p){ int2 i=int2(floor(p)); float2 f=frac(p); f=f*f*(3.0-2.0*f);
  return lerp(lerp(hash21(i),hash21(i+int2(1,0)),f.x),
              lerp(hash21(i+int2(0,1)),hash21(i+int2(1,1)),f.x),f.y); }
float fbm(float2 p){ float s=0.0,a=0.5; for(int k=0;k<4;k++){ s+=a*noise(p); p*=2.03; a*=0.5; } return s/0.9375; }
float dab(float2 p){ int2 i=int2(floor(p)); float best=9.0, v=0.5;
  for(int y=-1;y<=1;y++) for(int x=-1;x<=1;x++){ int2 c=i+int2(x,y);
    float2 d=p-float2(c)-float2(hash21(c),hash21(c+int2(17,43)));
    d=float2(d.x+d.y*0.6,(d.y-d.x*0.6)*2.2); float l=length(d);
    if(l<best){ best=l; v=hash21(c+int2(91,7)); } }
  return v; }
"""

SKY = """
struct Inputs { float3 top=float3(0.1,0.3,0.7); float3 low=float3(0.55,0.78,0.88);
  float3 white=float3(1,0.95,0.87); float3 shade=float3(0.55,0.65,0.8); };
static const float3 K[13]={float3(-0.14,0.07,0.09),float3(-0.03,0.06,0.08),float3(-0.23,0.055,0.065),
  float3(0.06,0.045,0.055),float3(-0.12,0.15,0.085),float3(-0.05,0.13,0.065),float3(-0.19,0.13,0.055),
  float3(-0.10,0.23,0.065),float3(-0.06,0.205,0.045),float3(-0.11,0.27,0.04),
  float3(0.16,0.27,0.035),float3(0.20,0.263,0.026),float3(0.12,0.262,0.024)};
float3 environment(EnvironmentContext ctx, Inputs inputs){
  float3 d=ctx.direction;
  float2 p=float2(atan2(d.x,-d.z), asin(clamp(d.y,-1.0,1.0)));
  float3 col=lerp(inputs.low,inputs.top,smoothstep(0.0,0.36,p.y));
  col*=1.0+(fbm(p*float2(5.0,22.0))-0.5)*0.12;
  float2 pm=p-float2(ctx.time*0.004,0.0);
  float2 q=pm+(float2(fbm(pm*30.0),fbm(pm*30.0+7.3))-0.5)*0.028;
  float m=-1.0, h=-1.0;
  for(int i=0;i<13;i++){
    m=max(m,K[i].z-length(q-K[i].xy));
    h=max(h,K[i].z*0.8-length(q-K[i].xy-float2(-0.012,0.02)));
  }
  float3 cloud=lerp(inputs.shade,inputs.white,smoothstep(-0.007,0.007,h));
  cloud=lerp(cloud,lerp(inputs.shade,inputs.white,0.55),smoothstep(0.48,0.66,fbm(q*38.0))*0.75);
  cloud=lerp(cloud,cloud*float3(1.0,0.93,0.92),1.0-smoothstep(0.03,0.13,p.y));
  // darken cloud underside toward cool blue-grey
  float underside = smoothstep(-0.02, 0.02, d.y);
  cloud = lerp(cloud, float3(0.62, 0.7, 0.85), underside * 0.35);
  return lerp(col,cloud,smoothstep(-0.002,0.003,m));
}
"""

TOON = """
struct Inputs { float3 sun=float3(0.4,0.5,0.15); float3 shade=float3(0.06,0.14,0.16); float grain=5.0;
  float hi=0.0; float sway=0.0; float top=0.0; };
float3 displace(DisplacementContext ctx, Inputs inputs){
  float3 p=ctx.POSITION;
  float w=inputs.top>0.0 ? max(0.0,inputs.top-p.y) : max(0.0,p.y);
  float a=sin(ctx.time*1.8+p.x*1.1+p.z*0.7)+0.35*sin(ctx.time*4.3+p.x*3.7+p.y*2.9);
  // slow travelling gust band: rolls left-to-right every ~4s, soft band shape
  float gust = pow(0.5+0.5*sin(p.x*0.25 - ctx.time*@GUST_SPEED@), 4.0);
  a += 0.25*sin(p.x*0.35 - ctx.time*1.4) * (1.0 + @GUST_BOOST@*gust);
  // one-way push: grass leans in wind direction when gust passes
  a += @GUST_PUSH@*gust;
  return float3(inputs.sway*w*a,0.0,0.0);
}
Closure surface(ShadingContext ctx, Inputs inputs){ Closure c={}; c.specular_weight=0.0; return c; }
Closure lit(ShadingContext ctx, Inputs inputs, Lighting light){
  float lum=dot(light.direct,float3(0.2126,0.7152,0.0722));
  float2 p=ctx.rest_position.xy+ctx.rest_position.z*float2(0.7,1.3);
  float a=smoothstep(0.12,0.3,lum+(fbm(p*inputs.grain)-0.5)*0.22);
  float3 col=lerp(inputs.shade,inputs.sun,a);
  float shadow = 1.0 - a;
  col = lerp(col, @SHADOW_TINT@, shadow * @SHADOW_TINT_AMOUNT@);
  float hi=smoothstep(0.5,0.7,lum+(fbm(p*inputs.grain*1.8+9.0)-0.5)*0.5);
  col=lerp(col,col*float3(1.4,1.3,0.85),hi*inputs.hi);
  col*=1.0+(dab(p*inputs.grain*2.0)-0.5)*@DAB_AMOUNT@;
  col*=lerp(float3(0.92,0.97,1.08),float3(1.08,1.02,0.9),dab(p*inputs.grain*0.7+5.0));
  float rim = pow(1.0 - saturate(dot(ctx.NORMAL, ctx.incoming)), 3.0);
  col += @RIM_COLOR@ * rim * @RIM_AMOUNT@ * inputs.hi;
  return unlit(col*(1.0+(fbm(p*inputs.grain*0.4+3.1)-0.5)*0.2));
}
"""

GROUND = """
struct Inputs { float3 g1=float3(0.35,0.5,0.12); float3 g2=float3(0.25,0.4,0.09);
  float3 path=float3(0.7,0.5,0.25); float3 shade=float3(0.08,0.18,0.2); };
Closure surface(ShadingContext ctx, Inputs inputs){ Closure c={}; c.specular_weight=0.0; return c; }
Closure lit(ShadingContext ctx, Inputs inputs, Lighting light){
  float2 p=ctx.POSITION.xz;
  float3 col=lerp(inputs.g1,inputs.g2,smoothstep(0.44,0.56,fbm(p*0.45)));
  float s=saturate((p.y-1.2)/9.0);
  float cx=2.2-2.6*s+0.9*sin(s*4.7), w=0.28+0.5*s;
  float d=abs(p.x-cx)+(fbm(p*3.0)-0.5)*0.3;
  if(p.y>1.2) col=lerp(col,inputs.path,1.0-smoothstep(w-0.06,w+0.06,d));
  float t=length((p-float2(-3.6,0.2))/float2(2.4,1.3))+(fbm(p*2.5)-0.5)*0.5;
  float lum=dot(light.direct,float3(0.2126,0.7152,0.0722));
  float a=min(smoothstep(0.1,0.35,lum),smoothstep(0.85,1.0,t));
  float3 base = lerp(lerp(col,inputs.shade,0.65),col,a);
  float shadow = 1.0 - a;
  base = lerp(base, @SHADOW_TINT@, shadow * @SHADOW_TINT_AMOUNT@);
  col = base;
  col*=1.0+(fbm(p*float2(0.45,3.2))-0.5)*0.42;
  col*=1.0+(dab(p*float2(3.0,6.0))-0.5)*0.3;
  float cs=smoothstep(0.42,0.6,fbm(p*float2(0.14,0.28)+4.0-float2(ctx.time*0.07,0.0)));
  col*=lerp(float3(0.68,0.78,0.92),float3(1.1,1.06,0.94),cs);
  return unlit(col*(1.0+(fbm(p*5.0)-0.5)*0.2));
}
"""

FLAT = """
struct Inputs { float3 col=float3(1,1,1); float3 mist=float3(1,1,1); float mist_h=0.0; float alpha=1.0; };
Closure surface(ShadingContext ctx, Inputs inputs){
  float3 p=ctx.POSITION;
  float3 c=inputs.col*(1.0+(fbm(p.xy*1.4)-0.5)*0.16);
  if(inputs.mist_h>0.0) c=lerp(inputs.mist,c,smoothstep(0.0,inputs.mist_h,p.y));
  if(inputs.mist_h>0.0) c*=1.0+(dab(p.xy*float2(1.7,2.6))-0.5)*0.24*smoothstep(0.5,3.0,p.y);
  else c*=1.0+(dab(p.xy*14.0)-0.5)*0.1;
  // soft depth haze: blend toward pale blue-white near horizon
  float haze = smoothstep(-0.15, 0.15, p.y) * smoothstep(-40.0, -10.0, p.z);
  c = lerp(c, float3(0.85, 0.92, 1.0), haze * 0.35);
  return unlit(c,inputs.alpha);
}
"""

FLAT_PURE = """
struct Inputs { float3 col=float3(1,1,1); float3 mist=float3(1,1,1); float mist_h=0.0; float alpha=1.0; };
Closure surface(ShadingContext ctx, Inputs inputs){
  return unlit(inputs.col, inputs.alpha);
}
float3 environment(EnvironmentContext ctx, Inputs inputs){ return inputs.col; }
"""

# Placeholder replacements after all shaders are defined
TOON = TOON.replace("@SHADOW_TINT@", STYLE["shadow_tint"]).replace("@SHADOW_TINT_AMOUNT@", STYLE["shadow_tint_amount"])
TOON = TOON.replace("@GUST_SPEED@", STYLE["gust_speed"]).replace("@GUST_PUSH@", STYLE["gust_push"]).replace("@GUST_BOOST@", STYLE["gust_boost"])
TOON = TOON.replace("@RIM_COLOR@", STYLE["rim_color"]).replace("@RIM_AMOUNT@", STYLE["rim_amount"])
TOON = TOON.replace("@DAB_AMOUNT@", STYLE["dab_amount"])

GROUND = GROUND.replace("@SHADOW_TINT@", STYLE["shadow_tint"]).replace("@SHADOW_TINT_AMOUNT@", STYLE["shadow_tint_amount"])

programs = {k: {"source": COMMON+v} for k, v in
            {"sky": SKY, "toon": TOON, "ground": GROUND, "flat": FLAT, "flat_pure": FLAT_PURE}.items()}
materials, buffers, geometry, nodes, M = {}, {}, {}, [], {}

# ------------------------------------------------------------------ helpers
def toon(n, sun, shade, grain=5.0):
    materials[n] = {"program": "toon", "inputs": {"sun": C(sun), "shade": C(shade), "grain": grain}}
def flat(n, col, mist="ffffff", h=0.0):
    materials[n] = {"program": "flat", "inputs": {"col": C(col), "mist": C(mist), "mist_h": h}}
def clone(n, src, **extra):
    materials[n] = {"program": materials[src]["program"], "inputs": dict(materials[src]["inputs"], **extra)}

def tri(m, a, b, c, n=None):
    a, b, c = np.array(a, float), np.array(b, float), np.array(c, float)
    f = np.cross(b-a, c-a)
    if np.dot(f, CAM-a) < 0: b, c, f = c, b, -f
    n = f/(np.linalg.norm(f)+1e-12) if n is None else np.array(n, float)
    P, N = M.setdefault(m, ([], []))
    P.extend([a, b, c]); N.extend([n, n, n])

def poly(m, pts, n=None):
    for i in range(1, len(pts)-1): tri(m, pts[0], pts[i], pts[i+1], n)

def disc(m, x, y, z, rx, ry, k=14):
    poly(m, [(x+rx*math.cos(t*math.tau/k), y+ry*math.sin(t*math.tau/k), z) for t in range(k)])

def rect(m, x0, y0, x1, y1, z, n=None):
    poly(m, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], n)

def box(name, mat, size, pos, tilt=0.0):
    geometry[name] = {"std": "box", "size": size}
    nodes.append({"name": name, "type": "mesh", "geometry": name, "materials": [mat],
                  "translation": pos, "rotation": [0, 0, math.sin(tilt/2), math.cos(tilt/2)]})

def limb(pts, z):
    for (x0, y0, w0), (x1, y1, w1) in zip(pts, pts[1:]):
        poly("wood", [(x0-w0, y0, z), (x0+w0, y0, z), (x1+w1, y1, z), (x1-w1, y1, z)])

def clump(cx, cy, cz, r, n, size, mat="leaf"):
    done = 0
    while done < n:
        d = np.array([random.gauss(0, 1) for _ in range(3)]); d /= np.linalg.norm(d)
        if d[2] < -0.25: continue
        p = np.array([cx, cy, cz])+d*r*random.uniform(0.82, 1.1)
        a = random.uniform(0, math.tau); s = size*random.uniform(0.7, 1.3)
        u = np.array([math.cos(a), math.sin(a), 0])*s; v = np.array([-math.sin(a), math.cos(a), 0])*s*0.55
        poly(mat, [p-u, p-u*0.4-v*1.2, p+u*0.5-v, p+u, p+u*0.5+v, p-u*0.4+v*1.2], d)
        done += 1

# ------------------------------------------------------------------ materials
toon("wall", PALETTE["wall_sun"], PALETTE["wall_shade"], 3)
toon("roofA", PALETTE["roofA_sun"], PALETTE["roofA_shade"], 7)
toon("roofB", PALETTE["roofB_sun"], PALETTE["roofB_shade"], 7)
toon("roofD", PALETTE["roofD_sun"], PALETTE["roofD_shade"], 7)
toon("wood", PALETTE["wood_sun"], PALETTE["wood_shade"], 9)
toon("leaf", PALETTE["leaf_sun"], PALETTE["leaf_shade"], 3)
toon("leafHi", PALETTE["leafHi_sun"], PALETTE["leafHi_shade"], 4)
toon("fg", PALETTE["fg_sun"], PALETTE["fg_shade"], 4)
toon("bush", PALETTE["bush_sun"], PALETTE["bush_shade"], 2)
toon("grassA", PALETTE["grassA_sun"], PALETTE["grassA_shade"], 2)
toon("grassB", PALETTE["grassB_sun"], PALETTE["grassB_shade"], 2)
toon("stone", PALETTE["stone_sun"], PALETTE["stone_shade"], 8)
toon("cloth1", PALETTE["cloth1_sun"], PALETTE["cloth1_shade"])
toon("cloth2", PALETTE["cloth2_sun"], PALETTE["cloth2_shade"])
toon("cloth3", PALETTE["cloth3_sun"], PALETTE["cloth3_shade"])
toon("cat", PALETTE["cat_sun"], PALETTE["cat_shade"], 9)
toon("dress", PALETTE["dress_sun"], PALETTE["dress_shade"], 8)
toon("skin", PALETTE["skin_sun"], PALETTE["skin_shade"], 8)
toon("hair", PALETTE["hair_sun"], PALETTE["hair_shade"], 9)
toon("hat", PALETTE["hat_sun"], PALETTE["hat_shade"], 12)
flat("glow", PALETTE["glow"])
flat("trim", PALETTE["trim"])
flat("white", PALETTE["white"])
flat("yellow", PALETTE["yellow"])
flat("far", PALETTE["far_sun"], PALETTE["far_mist"], 6)
flat("mid", PALETTE["mid_sun"], PALETTE["mid_mist"], 4)
materials["ground"] = {"program": "ground", "inputs": {"g1": C(PALETTE["ground_g1"]), "g2": C(PALETTE["ground_g2"]),
                       "path": C(PALETTE["ground_path"]), "shade": C(PALETTE["ground_shade"])}}
for n in ("leaf", "bush", "grassA", "stone"): materials[n]["inputs"]["hi"] = 1.0
for n, a in [("leaf", 0.012), ("leafHi", 0.012), ("bush", 0.01), ("fg", 0.015), ("grassA", 0.12), ("grassB", 0.12)]:
    materials[n]["inputs"]["sway"] = a
for n in ("cloth1", "cloth2", "cloth3"):
    materials[n]["inputs"].update(sway=0.1, top=1.7)

geometry["ground"] = {"std": "grid", "size": [120, 120]}
nodes.append({"name": "ground", "type": "mesh", "geometry": "ground", "materials": ["ground"]})

if SHOT == "1":
    # ------------------------------------------------------------------ far hills
    for mat, z, base, amp, ph in [("far", -45, 5.2, 2.0, 1.0), ("mid", -24, 2.4, 1.2, 3.4)]:
        top = lambda x: base+amp*math.sin(x*0.13+ph)+0.35*amp*math.sin(x*0.41+ph*2)+random.uniform(-0.08, 0.08)
        xs = np.arange(-50, 50.1, 0.8); ys = [top(x) for x in xs]
        for i in range(len(xs)-1):
            poly(mat, [(xs[i], -1, z), (xs[i+1], -1, z), (xs[i+1], ys[i+1], z), (xs[i], ys[i], z)], (0, 0, 1))

    # ------------------------------------------------------------------ cottage
    box("house", "wall", [3.2, 2.2, 2.4], [2.8, 1.1, 0])
    box("chimney", "roofB", [0.42, 1.2, 0.42], [3.8, 3.5, 0.1], 0.06)
    def R(u, t, lift):
        x = (0.75+0.5*t)*(1-u)+(4.85-0.5*t)*u
        y = 2.12+1.55*t-0.17*math.sin(math.pi*u)*(0.3+0.7*t)
        return (x, y, 1.55*(1-t)+lift)
    for r in range(7):
        n, off = 14, 0.5*(r % 2)
        for i in range(n+1):
            u0, u1 = max(0, (i-off)/n), min(1, (i+1-off)/n)
            if u1 <= u0: continue
            j = random.uniform(-0.014, 0.014)
            t0, t1, L = r/7, min(1.02, (r+1.3)/7), 0.012*r
            poly(random.choice(["roofA", "roofA", "roofB", "roofD"]),
                 [R(u0, t0+0.025, L), R(u0*0.8+u1*0.2, t0-0.018+j, L), R((u0+u1)/2, t0-0.036+j, L),
                  R(u0*0.2+u1*0.8, t0-0.018+j, L), R(u1, t0+0.025, L), R(u1, t1, L), R(u0, t1, L)])
    tri("wall", (1.2, 2.2, 1.2), (1.2, 2.2, -1.2), (1.2, 3.55, 0))
    DOOR = [(0, 0), (0.8, 0), (0.8, 1.2), (0.67, 1.42), (0.4, 1.52), (0.13, 1.42), (0, 1.2)]
    flat("doorway", PALETTE["doorway"]); flat("knob", PALETTE["yellow"]); clone("door", "trim")
    poly("doorway", [(1.75+x, y, 1.22) for x, y in DOOR])     # warm light behind the door
    poly("door", [(x, y, 1.235) for x, y in DOOR])            # hinge at x=0, so it can swing
    disc("knob", 0.67, 0.72, 1.245, 0.045, 0.045)
    for wx in (3.0, 3.75):
        rect("trim", wx-0.04, 0.79, wx+0.56, 1.54, 1.22); rect("glow", wx+0.03, 0.86, wx+0.49, 1.47, 1.23)
        rect("trim", wx+0.24, 0.86, wx+0.28, 1.47, 1.24); rect("trim", wx+0.03, 1.15, wx+0.49, 1.19, 1.24)
        rect("wood", wx-0.1, 0.62, wx+0.62, 0.8, 1.3)
        for i in range(14):
            disc(random.choice(["cloth3", "leaf", "yellow"]), wx-0.06+i*0.052, 0.83+random.uniform(-0.02, 0.05), 1.32, 0.05, 0.05, 7)

    # laundry line
    for px in (4.75, 6.95):
        rect("wood", px-0.04, 0, px+0.04, 1.75, 1.0)
    rope = lambda x: 1.7-0.14*math.sin(math.pi*(x-4.75)/2.2)
    for i in range(16):
        a, b = 4.75+i*0.1375, 4.75+(i+1)*0.1375
        poly("trim", [(a, rope(a), 1.01), (b, rope(b), 1.01), (b, rope(b)+0.018, 1.01), (a, rope(a)+0.018, 1.01)])
    for mat, x, w, h in [("cloth1", 4.95, 0.55, 0.75), ("cloth2", 5.62, 0.45, 0.55), ("cloth3", 6.2, 0.55, 0.65)]:
        poly(mat, [(x, rope(x), 1.03), (x+w, rope(x+w), 1.03), (x+w+0.09, rope(x+w)-h, 1.03),
                   (x+w*0.55, rope(x)-h+0.07, 1.03), (x+0.06, rope(x)-h-0.02, 1.03)], (-0.2, 0.3, 0.93))

    # ------------------------------------------------------------------ trees and bushes
    limb([(-4.2, 0, 0.42), (-4.05, 0.7, 0.24), (-4.3, 2.0, 0.2), (-4.1, 3.4, 0.1)], 0.2)
    limb([(-4.25, 1.8, 0.11), (-5.0, 2.7, 0.07), (-5.4, 3.2, 0.03)], 0.21)
    limb([(-4.2, 2.1, 0.11), (-3.5, 2.9, 0.06), (-3.1, 3.3, 0.03)], 0.22)
    for c in [(-4.2, 3.9, 0, 1.2), (-5.3, 3.25, 0.2, 0.9), (-3.1, 3.3, 0.3, 0.85), (-4.8, 4.8, -0.2, 0.85),
              (-3.4, 4.55, -0.1, 0.8), (-4.0, 3.0, 0.5, 0.75)]:
        clump(*c, n=int(1200*c[3]**2), size=0.11)
    limb([(7.6, 0, 0.2), (7.55, 2.0, 0.09)], -4)
    for c in [(7.6, 2.5, -4, 0.9), (6.9, 2.0, -3.9, 0.65), (8.3, 2.1, -3.9, 0.7)]:
        clump(*c, n=int(700*c[3]**2), size=0.12)
    for gx, gz in [(-13, -13), (-8, -16), (-1.5, -18), (2, -11), (10, -14), (15, -10)]:
        for _ in range(random.randint(3, 6)):
            r = random.uniform(0.4, 1.5)
            clump(gx+random.uniform(-2, 2), r*random.uniform(0.6, 1.3), gz+random.uniform(-1, 1), r, int(300*r), 0.15, "bush")

    # ------------------------------------------------------------------ FOREGROUND BUSH CLUMPS (frame bottom corners)
    # 35mm FOV: at f=0.4 (z≈8.9, ~4.6m ahead of cam start), frame half-width ≈ 2.38.
    # Left frame edge x≈-2.36, right edge x≈2.42. Stone path at z=8.9 is [-1.55, 0.11].
    # Place bushes at frame edges, low (y≈0.1-0.15), radius 0.25-0.45 for ≤20% frame coverage.
    # REMOVED: three foreground bush clumps at z=8.9 per request

    # ------------------------------------------------------------------ grass and flowers
    def blocked(x, z):
        if 1.0 < x < 4.6 and -1.4 < z < 1.5: return True
        s = min(1, max(0, (z-1.2)/9))
        return z > 1.2 and abs(x-(2.2-2.6*s+0.9*math.sin(s*4.7))) < 0.4+0.5*s
    made = 0
    while made < 1100:
        x, z = random.uniform(-10, 10), random.uniform(-6, 10)
        if blocked(x, z): continue
        base_mat = random.choice(["grassA", "grassB"])
        base_sun = materials[base_mat]["inputs"]["sun"]
        base_shade = materials[base_mat]["inputs"]["shade"]
        tip = [min(1.0, c*1.4) for c in base_sun]  # lighter tip
        clone("gblade"+str(made), base_mat, sun=tip)
        n_blades = random.randint(6, 9)
        for _ in range(n_blades):
            bx, bz = x+random.uniform(-0.14, 0.14), z+random.uniform(-0.08, 0.08)
            h = random.uniform(0.06, 0.27)
            tri("gblade"+str(made), (bx-0.022, 0, bz), (bx+0.022, 0, bz), (bx+h*random.uniform(0.1, 0.55), h, bz), (-0.3, 0.8, 0.5))
        made += 1
    made = 0
    while made < 70:
        x, z = random.uniform(-8, 8), random.uniform(0, 8.5)
        if blocked(x, z): continue
        mat = random.choice(["white", "white", "yellow", "cloth3"])
        for _ in range(7):
            disc(mat, x+random.uniform(-0.3, 0.3), random.uniform(0.14, 0.27), z+random.uniform(-0.15, 0.15), 0.035, 0.03, 6)
        made += 1


    # ------------------------------------------------------------------ FOREGROUND FLOWER CLUSTERS
    random.seed(73)

    # Dense flower patches in the near foreground
    flower_patches = [
        (-7.0, -4.0, 1.5, 24),
        (-3.8, -5.0, 1.2, 20),
        (0.0, -5.2, 1.4, 22),
        (4.0, -4.8, 1.4, 23),
        (7.0, -3.8, 1.5, 24),
    ]

    for cx, cz, radius, count in flower_patches:
        for _ in range(count):
            x = cx + random.uniform(-radius, radius)
            z = cz + random.uniform(-0.65, 0.65)

            if blocked(x, z):
                continue

            height = random.uniform(0.28, 0.75)
            size = random.uniform(0.055, 0.105)

            stem_mat = random.choice(["grassA", "grassB"])
            lean = random.uniform(-0.12, 0.12)

            tri(
                stem_mat,
                (x-0.012, 0, z),
                (x+0.012, 0, z),
                (x+lean, height, z),
                (-0.3, 0.8, 0.5)
            )

            flower_mat = random.choice([
                "white", "white", "yellow", "cloth3"
            ])

            petals = random.randint(6, 8)

            for k in range(petals):
                a = k * math.tau / petals
                disc(
                    flower_mat,
                    x + size*0.85*math.cos(a),
                height + size*0.85*math.sin(a),
                z + 0.015,
                size*0.58,
                size*0.48,
                8
            )

        disc(
            "yellow",
            x,
            height,
            z + 0.025,
            size*0.32,
            size*0.32,
            10
        )

    # ------------------------------------------------------------------ details
    for _ in range(38):   # leaf sprigs around the big tree
        a = random.uniform(0, math.tau)
        clump(-4.2+1.85*math.cos(a)*random.uniform(0.85, 1.1), 3.9+1.45*math.sin(a)*random.uniform(0.85, 1.1),
              0.1, random.uniform(0.16, 0.32), 45, 0.09)
    x = 1.2   # stone footing
    while x < 4.4:
        w = random.uniform(0.09, 0.17)
        if not 1.7 < x+w < 2.65:
            disc("stone", x+w, random.uniform(0.08, 0.13), 1.27, w, random.uniform(0.09, 0.13), 9)
        x += w*1.8
    for bx in (1.2, 4.3):
        rect("wood", bx, 0.1, bx+0.1, 2.15, 1.25)
    rect("wood", 1.2, 1.68, 4.4, 1.76, 1.25)
    for _ in range(260):   # ivy
        t = random.random()**1.4
        disc("leaf", 1.22+random.uniform(-0.1, 0.42)*(1-t*0.6), t*1.9, 1.29+random.random()*0.04, 0.06, 0.045, 6)
    # cat, right of the door; its head is separate so it can tilt
    CATX = 2.92
    disc("cat", CATX, 0.25, 1.75, 0.19, 0.25)
    for i in range(9):
        disc("cat", CATX+0.18+0.045*i, 0.08+0.004*i*i, 1.74, 0.05, 0.045, 8)
    clone("cathead", "cat"); clone("cateyes", "trim")
    disc("cathead", 0, 0.1, 1.77, 0.14, 0.12)                 # relative to the neck
    for dx in (-0.09, 0.09):
        tri("cathead", (dx-0.06, 0.17, 1.78), (dx+0.06, 0.17, 1.78), (dx*1.3, 0.32, 1.78))
    for dx in (-0.05, 0.05):
        disc("cateyes", dx, 0.12, 1.8, 0.015, 0.022, 8)
    for _ in range(260):   # tall grass in front
        x, z = random.uniform(-8, 8), random.uniform(4, 7.5)
        if blocked(x, z): continue
        for k in range(7):
            bx, h = x+random.uniform(-0.15, 0.15), random.uniform(0.12, 0.3)
            tri(random.choice(["grassA", "grassB"]), (bx-0.03, 0, z), (bx+0.03, 0, z), (bx+h*random.uniform(0.1, 0.5), h, z), (-0.3, 0.8, 0.5))
    for cx, cy, cz, r in [(-4.8, 5.1, 0.7, 0.7), (-3.7, 4.8, 0.8, 0.55), (-5.4, 3.9, 0.9, 0.5),
                          (7.2, 2.9, -3.2, 0.45), (-9, 1.6, -12, 0.9)]:
        clump(cx, cy, cz, r, int(330*r), 0.09, "leafHi")
    limb([(-8.6, 7.6, 0.14), (-7.2, 6.9, 0.08), (-6.2, 6.8, 0.02)], 1.0)   # overhanging branch
    for c in [(-7.8, 7.4, 1.1, 0.85), (-6.8, 7.55, 1.1, 0.6), (-7.6, 6.5, 1.2, 0.5), (-5.9, 7.0, 1.1, 0.38)]:
        clump(*c, n=int(520*c[3]), size=0.15, mat="fg")
    for x0, x1 in [(-5.4, -3.0), (3.4, 5.4)]:   # corner plants
        for _ in range(130):
            x, z = random.uniform(x0, x1), random.uniform(5.8, 7.0)
            h, lean = random.uniform(0.35, 1.0), random.uniform(-0.3, 0.45)
            tri(random.choice(["fg", "grassB", "grassA"]), (x-0.05, 0, z), (x+0.05, 0, z), (x+lean*h, h, z), (-0.3, 0.8, 0.5))
        for _ in range(16):
            x, z, h = random.uniform(x0, x1), random.uniform(6.0, 7.0), random.uniform(0.55, 1.0)
            rect("fg", x-0.008, 0, x+0.008, h, z)
            col = random.choice(["white", "yellow", "cloth3"])
            for k in range(6):
                disc(col, x+0.055*math.cos(k), h+0.04*math.sin(k), z+0.01, 0.042, 0.03, 8)
            disc("yellow", x, h, z+0.02, 0.025, 0.02, 8)
    for i in range(10):   # fence
        x, h, lean = -2.7+i*0.4, random.uniform(0.55, 0.72), random.uniform(-0.04, 0.04)
        poly("wood", [(x-0.045, 0, -1.5), (x+0.045, 0, -1.5), (x+0.045+lean, h, -1.5),
                      (x+lean, h+0.07, -1.5), (x-0.045+lean, h, -1.5)])
    for y in (0.25, 0.48):
        poly("wood", [(-2.8, y, -1.47), (1.0, y+0.04, -1.47), (1.0, y+0.1, -1.47), (-2.8, y+0.06, -1.47)])

# ------------------------------------------------------------------ indoor scene (SHOT 2)
if SHOT == "2":
    # Room dimensions: 4 wide (-2 to 2), 3 deep (0 to -3), 2.5 tall (0 to 2.5)
    # Helper for quads in XZ plane (floor/ceiling)
    def rect_xz(m, x0, z0, x1, z1, y, n=None):
        poly(m, [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], n)
    # Helper for quads in YZ plane (left/right walls)
    def rect_yz(m, y0, z0, y1, z1, x, n=None):
        poly(m, [(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)], n)
    # Helper for quads in XY plane (back/front walls)
    def rect_xy(m, x0, y0, x1, y1, z, n=None):
        poly(m, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], n)

    # Warm wooden floor (XZ plane at y=0)
    flat("floor", PALETTE["room_floor"])
    rect_xz("floor", -2.0, 0.0, 2.0, -3.0, 0.0, (0, 1, 0))

    # Ceiling (XZ plane at y=2.5)
    flat("wall_cream", PALETTE["room_wall_cream"])
    rect_xz("wall_cream", -2.0, 0.0, 2.0, -3.0, 2.5, (0, -1, 0))

    # Back wall (XY plane at z=-3)
    rect_xy("wall_cream", -2.0, 0.0, 2.0, 2.5, -3.0, (0, 0, 1))

    # Left wall (YZ plane at x=-2) - with window opening y=0.7 to 1.2
    rect_yz("wall_cream", 1.2, 0.0, 2.5, -3.0, -2.0, (1, 0, 0))  # above window
    rect_yz("wall_cream", 0.0, 0.0, 0.7, -3.0, -2.0, (1, 0, 0))  # below window

    # Right wall (YZ plane at x=2)
    rect_yz("wall_cream", 0.0, 0.0, 2.5, -3.0, 2.0, (-1, 0, 0))

    # Window on left wall - glass pane at x=-2.01 (slightly in front of wall)
    flat("window_glass", PALETTE["white"])
    rect_yz("window_glass", 0.7, 0.0, 1.2, -3.0, -2.01, (1, 0, 0))

    # Window frame (trim) around the window opening
    flat("trim", PALETTE["trim"])
    # Left frame (vertical at z=0)
    rect_yz("trim", 0.7, 0.0, 1.2, -0.02, -2.02, (1, 0, 0))
    # Right frame (vertical at z=-3)
    rect_yz("trim", 0.7, -3.0, 1.2, -3.02, -2.02, (1, 0, 0))
    # Top frame (horizontal at y=1.2)
    rect_xy("trim", -2.0, 1.16, -2.0, 1.2, -3.0, (1, 0, 0))  # along back edge
    rect_xy("trim", -2.0, 1.16, -2.0, 1.2, 0.0, (1, 0, 0))   # along front edge
    # Bottom frame (horizontal at y=0.7)
    rect_xy("trim", -2.0, 0.7, -2.0, 0.74, -3.0, (1, 0, 0))
    rect_xy("trim", -2.0, 0.7, -2.0, 0.74, 0.0, (1, 0, 0))

    # Window glow (emissive) behind the glass - at x=-2.03
    flat("window_glow", PALETTE["room_window_glow"])
    rect_yz("window_glow", 0.7, 0.0, 1.2, -3.0, -2.03, (1, 0, 0))

    # Small wooden table in middle
    toon("table_top", PALETTE["wood_sun"], PALETTE["wood_shade"], 9)
    toon("table_leg", PALETTE["room_table_leg_sun"], PALETTE["room_table_leg_shade"], 9)
    # Table top
    box("table_top_geo", "table_top", [1.0, 0.05, 0.7], [0, 0.75, -1.5])
    # Table legs
    for lx, lz in [(-0.4, -1.85), (0.4, -1.85), (-0.4, -1.15), (0.4, -1.15)]:
        box(f"table_leg_{lx}_{lz}", "table_leg", [0.06, 0.7, 0.06], [lx, 0.35, lz])

    # Teapot on table
    toon("teapot", PALETTE["roofB_sun"], PALETTE["roofB_shade"], 7)
    box("teapot_body", "teapot", [0.2, 0.18, 0.2], [0, 0.95, -1.5])
    # Teapot spout
    box("teapot_spout", "teapot", [0.1, 0.04, 0.06], [0.25, 0.95, -1.5], 0.0)
    # Teapot handle
    box("teapot_handle", "teapot", [0.04, 0.1, 0.04], [-0.22, 1.0, -1.5])
    # Teapot lid
    box("teapot_lid", "teapot", [0.14, 0.04, 0.14], [0, 1.12, -1.5])

    # Camera for indoor scene - fixed, looking into room
    # (CAM already set at top)

# ------------------------------------------------------------------ animation
times = [i/FPS for i in range(FPS*DUR+1)]
tracks = []
def track(node, prop, fn):
    tracks.append({"path": ["nodes", node, prop],
                   "keys": [[round(t, 5), [round(float(v), 5) for v in fn(t)]] for t in times]})

if SHOT == "1":
    # girl, built at the origin so she can walk
    clone("g_dress", "dress", sway=0.06, top=0.92); clone("g_skin", "skin")
    clone("g_hair", "hair"); clone("g_lock", "hair", sway=0.14, top=1.0)
    clone("g_hat", "hat"); clone("g_band", "dress"); clone("g_ribbon", "dress", sway=0.18, top=1.2)
    clone("g_armL", "skin"); clone("g_armR", "skin")
    for side, dx in (("L", -0.08), ("R", 0.08)):
        clone("g_leg"+side, "skin"); clone("g_shoe"+side, "hair")
        rect("g_leg"+side, dx-0.035, 0.08, dx+0.035, 0.4, 0)
        disc("g_shoe"+side, dx, 0.08, 0.01, 0.065, 0.05)
    poly("g_dress", [(-0.3, 0.32, 0.02), (0.32, 0.36, 0.02), (0.13, 0.92, 0.02), (-0.13, 0.92, 0.02)])
    for k, tag in ((-1, "L"), (1, "R")):   # arms are relative to the shoulder so they can swing
        poly("g_arm"+tag, [(0, 0.01, 0.01), (k*0.05, -0.01, 0.01), (k*0.19, -0.35, 0.01), (k*0.14, -0.37, 0.01)])
    disc("g_hair", 0, 1.05, 0.04, 0.17, 0.18)
    poly("g_lock", [(-0.08, 1.0, 0.05), (0.08, 1.0, 0.05), (0.03, 0.72, 0.05), (-0.06, 0.75, 0.05)])
    disc("g_hat", 0, 1.17, 0.06, 0.34, 0.11, 24)
    disc("g_hat", 0, 1.24, 0.07, 0.17, 0.13, 20)
    rect("g_band", -0.165, 1.19, 0.165, 1.235, 0.09)
    poly("g_ribbon", [(0.03, 1.18, 0.1), (0.09, 1.18, 0.1), (0.17, 0.99, 0.1), (0.11, 1.02, 0.1)])
    poly("g_ribbon", [(-0.01, 1.18, 0.1), (0.05, 1.18, 0.1), (0.07, 0.95, 0.1), (0.01, 0.99, 0.1)])

    # head/neck for g_skin
    disc("g_skin", 0, 0.95, 0.02, 0.11, 0.13)        # neck
    disc("g_skin", 0, 1.08, 0.03, 0.14, 0.12)        # head

    # girl's shadow: soft low-contrast flat disc
    flat("g_shadow", PALETTE["girl_shadow"])  # 2f5a2a
    disc("g_shadow", 0, 0.12, 0, 0.245, 0.084)

    def ease(t, a, b):
        u = min(1, max(0, (t-a)/(b-a)))
        return u*u*(3-2*u)
    def walk(t):
        e, s = ease(t, 0.5, 7.0), ease(t, 7.0, 9.0)   # to the door, then into the doorway (inside by 9s)
        mv = max(min(1, 9*v*(1-v)) for v in (min(1, max(0, (t-0.5)/6.5)), min(1, max(0, (t-7.0)/2.0))))
        # follow stone path centre line exactly: cx = 2.2 - 2.6*s + 0.9*sin(s*4.7) where s = clamp((z-1.2)/9, 0, 1)
        z = 10.2 - 9.0*e - 0.27*s
        sp = max(0.0, min(1.0, (z - 1.2) / 9.0))
        x = 2.2 - 2.6*sp + 0.9*math.sin(sp * 4.7)
        ph = (3.04*e + 0.27*s)/0.23*math.pi
        return (x, z, ph, mv)
    def cottage_entry(t):
        # Move girl into cottage (negative z, away from camera) between 8.0-8.5
        return -1.0 * ease(t, 8.0, 8.5)

    def body(t):
        x, z, ph, mv = walk(t)
        return (x, 0.03*abs(math.sin(ph))*mv, z + cottage_entry(t))
    for part in ("dress", "skin", "hair", "lock", "hat", "band", "ribbon"):
        track("m_g_"+part, "translation", body)
    # girl's shadow follows x,z only
    track("m_g_shadow", "translation", lambda t: (body(t)[0], 0, body(t)[2]))
    for side, k in (("L", 1), ("R", -1)):
        def leg(t, k=k):
            x, z, ph, mv = walk(t)
            return (x, 0.09*max(0, k*math.sin(ph))*mv, z + cottage_entry(t))
        track("m_g_leg"+side, "translation", leg)
        track("m_g_shoe"+side, "translation", leg)
    for tag, k in (("L", -1), ("R", 1)):
        def shoulder(t, k=k):
            x, y, z = body(t)
            return (x+k*0.12, y+0.87, z)
        def swing(t, k=k):
            x, z, ph, mv = walk(t)
            a = 0.3*math.sin(ph)*mv
            return (0, 0, math.sin(a/2), math.cos(a/2))
        track("m_g_arm"+tag, "translation", shoulder)
        track("m_g_arm"+tag, "rotation", swing)

    # --- secondary motion: hair, ribbon, dress ---
    # hair (m_g_hair) and hat ribbon (m_g_ribbon): soft sway lagging behind walk + slow wind sway
    # dress (m_g_dress): small side-to-side swing in time with steps
    # all rotations pivot around top of each part (origin at top); small angles (few degrees)
    def hair_sway(t):
        x, z, ph, mv = walk(t)
        # walk sway lags slightly (phase offset ~0.15 rad), scaled by mv; wind sway continues when stopped
        walk_sway = 0.035 * math.sin(ph - 0.15) * mv      # ~2 deg, lags walk
        wind_sway = 0.025 * math.sin(t * 0.7 + 1.3)        # ~1.4 deg, slow wind
        a = walk_sway + wind_sway
        return (0, 0, math.sin(a/2), math.cos(a/2))
    track("m_g_hair", "rotation", hair_sway)
    track("m_g_lock", "rotation", hair_sway)  # lock follows hair

    def ribbon_sway(t):
        x, z, ph, mv = walk(t)
        # ribbon has more sway, lags more, plus wind
        walk_sway = 0.05 * math.sin(ph - 0.25) * mv       # ~2.9 deg, lags more
        wind_sway = 0.035 * math.sin(t * 0.7 + 2.1)       # ~2 deg, slow wind, different phase
        a = walk_sway + wind_sway
        return (0, 0, math.sin(a/2), math.cos(a/2))
    track("m_g_ribbon", "rotation", ribbon_sway)
    track("m_g_band", "rotation", ribbon_sway)  # band follows ribbon

    def dress_sway(t):
        x, z, ph, mv = walk(t)
        # dress swings side-to-side in time with steps (phase from walk), small angle
        a = 0.03 * math.sin(ph) * mv    # ~1.7 deg, in phase with steps
        return (0, 0, math.sin(a/2), math.cos(a/2))
    track("m_g_dress", "rotation", dress_sway)


    # the door swings open and the cat tilts its head to watch; door closes behind her by 9.2s
    for part in ("m_door", "m_knob"):
        track(part, "translation", lambda t: (1.75, 0, 0))
        track(part, "scale", lambda t: (1-0.78*ease(t, 5.7, 6.6) + 0.78*ease(t, 8.4, 9.2), 1, 1))
    def tilt(t):
        a = 0.35*ease(t, 5.9, 6.5)
        return (0, 0, math.sin(a/2), math.cos(a/2))
    for part in ("m_cathead", "m_cateyes"):
        track(part, "translation", lambda t: (CATX, 0.46, 0))
        track(part, "rotation", tilt)

    # smoke: overlapping puffs that fade into the sky
    geometry["puff"] = {"std": "sphere", "radius": 1}
    white, sky = C(PALETTE["puff_white"]), C(PALETTE["puff_sky"])
    for i in range(18):
        name = "puff%d" % i
        materials[name] = {"program": "flat", "inputs": {"col": white, "mist": white, "mist_h": 0.0}}
        nodes.append({"name": name, "type": "mesh", "geometry": "puff", "materials": [name],
                      "translation": [3.85, 4.15, 0.1], "visible_shadow": False})
        ph = lambda t, i=i: (t/5 + i/18) % 1
        track(name, "translation", lambda t, ph=ph, i=i:
              (3.82+1.1*ph(t)**1.3+0.09*math.sin(9*ph(t)+i), 4.15+1.8*ph(t), 0.1+0.02*(i % 3)))
        def size(t, ph=ph, i=i):
            p = ph(t); r = (0.09+0.25*p)*min(1, p*8, (1-p)*3)*(1+0.18*math.sin(i*2.3))
            return (max(0.001, r*1.15), max(0.001, r*0.85), max(0.001, r))
        track(name, "scale", size)
        tracks.append({"path": ["materials", name, "inputs", "col"],
                       "keys": [[round(t, 5), [round(a+(b-a)*ph(t)**1.5, 5) for a, b in zip(white, sky)]] for t in times]})

    # butterflies with flapping wings
    homes = [(-1.3, 1.5, 3.0), (-0.6, 2.2, 2.5), (0.9, 1.7, 3.5), (-2.6, 1.2, 3.2)]
    WING_COL = PALETTE["butterfly_wing"]   # saturated orange
    EDGE_COL = PALETTE["butterfly_edge"]   # darker orange edge
    DOT_COL = PALETTE["butterfly_dot"]     # dark orange-brown dot
    for k, (hx, hy, hz) in enumerate(homes):
        flat("bw%d" % k, WING_COL)
        materials["bw%d" % k]["program"] = "flat_pure"
        clone("bb%d" % k, "trim")
        # edge material for wing outline
        flat("bwe%d" % k, EDGE_COL)
        materials["bwe%d" % k]["program"] = "flat_pure"
        for side, tag in ((-1, "L"), (1, "R")):
            m = "bw%d%s" % (k, tag); clone(m, "bw%d" % k)
            me = "bwe%d%s" % (k, tag); clone(me, "bwe%d" % k)
            # wider wing (~0.2 long) scaled 1.5x, with darker edge behind
            # edge (slightly larger, drawn first) - scaled 0.5x
            poly(me, [(0, 0, 0), (side*0.054, 0.081, 0), (side*0.099, 0.054, 0), (side*0.054, 0.0, 0), (side*0.072, -0.054, 0), (side*0.027, -0.063, 0)])
            # main wing (0.5x scale)
            poly(m, [(0, 0, 0), (side*0.054, 0.081, 0), (side*0.099, 0.054, 0), (side*0.054, 0.0, 0), (side*0.072, -0.054, 0), (side*0.027, -0.063, 0)])
            # darker dot near wing root
            flat("bwdot%d%s" % (k, tag), DOT_COL)
            disc("bwdot%d%s" % (k, tag), side*0.09, 0.06, 0.001, 0.03, 0.03, 6)
        disc("bb%d" % k, 0, 0, 0.02, 0.022, 0.09, 8)
        def fly(t, k=k, hx=hx, hy=hy, hz=hz):
            return (hx+0.6*math.sin(0.8*t+k*1.7), hy+0.25*math.sin(1.9*t+k)+0.05*math.sin(11*t+k), hz)
        for part in ("m_bb%d" % k, "m_bw%dL" % k, "m_bw%dR" % k, "m_bwe%dL" % k, "m_bwe%dR" % k):
            track(part, "translation", fly)
        for tag in ("L", "R"):
            track("m_bw%d%s" % (k, tag), "scale", lambda t, k=k: (0.24+0.96*abs(math.cos(10*t+k)), 1.2, 1.2))
            track("m_bwe%d%s" % (k, tag), "scale", lambda t, k=k: (0.24+0.96*abs(math.cos(10*t+k)), 1.2, 1.2))
            track("m_bwdot%d%s" % (k, tag), "translation", fly)
            track("m_bwdot%d%s" % (k, tag), "scale", lambda t: (1.2, 1.2, 1.2))

    def push(t):
        u = t/DUR; u = u*u*(3-2*u)
        # Camera back so girl starts ~3 units ahead: start z=13.5, end z=12.3
        return (-0.3 + 0.1*u, 1.15 - 0.05*u, 13.5 - 1.2*u)
    track("cam", "translation", push)

# ------------------------------------------------------------------ write scene
for mat, (P, N) in M.items():
    for key, arr, typ in [("p", np.array(P, np.float32), "vec3"), ("n", np.array(N, np.float32), "vec3"),
                          ("i", np.arange(len(P), dtype=np.uint32), "u32")]:
        arr.tofile(os.path.join(GEO, f"{mat}_{key}.bin"))
        buffers[f"{mat}_{key}"] = {"file": f"geo/{mat}_{key}.bin", "type": typ, "count": len(arr)}
    geometry["m_"+mat] = {"attributes": {"POSITION": f"{mat}_p", "NORMAL": f"{mat}_n"}, "indices": f"{mat}_i"}
    node = {"name": "m_"+mat, "type": "mesh", "geometry": "m_"+mat, "materials": [mat]}
    if mat in ("leaf", "leafHi", "fg", "bush", "grassA", "grassB", "far", "mid"): node["visible_shadow"] = False
    nodes.append(node)

if SHOT == "1":
    nodes += [
     {"name": "sun", "type": "light", "shape": "sun", "translation": STYLE["sun_translation"], "target": [0, 0, 0],
      "energy": STYLE["sun_energy"], "angle": 0.01},
     {"name": "sky", "type": "light", "shape": "environment", "energy": 1,
      "material": {"program": "sky", "inputs": {"top": C(PALETTE["sky_top"]), "low": C(PALETTE["sky_low"]),
                   "white": C(PALETTE["sky_white"]), "shade": C(PALETTE["sky_shade"])}}},
     {"name": "cam", "type": "camera", "translation": [-0.3, 1.15, 13.5], "target": [0.5, 1.0, 2.0],
      "material": {"program": "std/camera", "inputs": {"lens": 35}}}]
else:
    # Indoor lighting and camera
    flat("window_light", PALETTE["room_window_glow"])
    # Warm light from window
    nodes += [
     {"name": "window_light", "type": "light", "shape": "rectangle", "translation": [-2.1, 0.95, -1.5], "target": [0, 0.95, -1.5],
      "energy": 4.0, "size": 1.0},
     {"name": "ambient", "type": "light", "shape": "environment", "energy": 0.3,
      "material": {"program": "flat_pure", "inputs": {"col": C(PALETTE["white"])}}},
     {"name": "cam", "type": "camera", "translation": [0.7, 1.2, -0.5], "target": [-0.5, 0.95, -2.0],
      "material": {"program": "std/camera", "inputs": {"lens": 32}}}]

json.dump({"version": 2, "programs": programs, "materials": materials, "buffers": buffers,
           "geometry": geometry, "nodes": nodes, "animation": [{"name": "wind", "tracks": tracks}],
           "render": {"resolution": [1280, 720], "duration": DUR, "fps": FPS},
           "composition": {"space": "3d", "view": {"program": "std/standard"}}},
          open(os.path.join(OUT, "ghibli.json"), "w"))
print("scene written", flush=True)

# ------------------------------------------------------------------ render
import subprocess, wave
VORK = os.environ.get("VORK_BIN")

STILL = os.environ.get("STILL")
if STILL:
    subprocess.run([VORK, "render", os.path.join(OUT, "ghibli.json"), "--profile", "std/final", "--at", STILL, "--set", "resolution=960x540", "--out", "/content/still.png"], check=True)
    print("STILL DONE", flush=True)
    raise SystemExit(0)

if VORK:
    subprocess.run([VORK, "render", os.path.join(OUT, "ghibli.json"), "--profile", "std/final",
                    "--out", os.path.join(OUT, "ghibli_silent.mp4")], check=True)
else:
    print("Scene generated. Rendering skipped: VORK_BIN is not set.", flush=True)
    raise SystemExit(0)

if SHOT == "1":
    # ------------------------------------------------------------------ sound (all synthesised, original melody)
    SR = 44100
    N = SR*DUR
    mix = np.zeros((N, 2))
    rng = np.random.default_rng(5)

    def add(sig, at, pan=0.0, gain=1.0):
        i = int(at*SR); sig = sig[:max(0, N-i)]
        mix[i:i+len(sig), 0] += sig*gain*(1-pan)*0.5
        mix[i:i+len(sig), 1] += sig*gain*(1+pan)*0.5

    def smooth(x, n):
        return np.convolve(x, np.ones(n)/n, mode="same")

    def tone(midi, length, decay, harmonics=((1, 1.0), (2, 0.25), (3, 0.08))):
        t = np.arange(int(length*SR))/SR
        f = 440*2**((midi-69)/12)
        s = sum(a*np.sin(2*np.pi*f*h*t) for h, a in harmonics)
        env = np.minimum(1, t/0.012)*np.exp(-t/decay)*np.minimum(1, (length-t)/0.08)
        return s*env

    t = np.arange(N)/SR
    for ch in (0, 1):   # wind, swelling slowly
        w = smooth(smooth(rng.standard_normal(N), 40), 90)
        w /= np.abs(w).max()
        mix[:, ch] += w*(0.07+0.04*np.sin(2*np.pi*0.21*t+ch))

    for at, pan in [(0.2, -0.7), (1.7, 0.6), (3.3, -0.4), (4.6, 0.8), (7.6, -0.6)]:   # birds
        for k in range(int(rng.integers(2, 5))):
            u = np.arange(int(0.09*SR))/SR
            f = rng.uniform(2600, 3600) + 9000*u*rng.choice([-1, 1])
            chirp = np.sin(2*np.pi*np.cumsum(f)/SR)*np.sin(np.pi*u/0.09)**2
            add(chirp, at+k*0.13, pan, 0.09)

    # footsteps: soft, short grass thump with light rustle (~0.15s each)
    # play at each step using walk() phase timing
    last_step = -1
    for i in range(DUR*1000):
        x, z, ph, mv = walk(i/1000)
        step_idx = int(ph / math.pi)
        if step_idx != last_step and mv > 0.05 and step_idx >= 0:
            u = np.arange(int(0.15*SR))/SR  # 0.15s per step
            # low gentle thump (60-80 Hz) with light rustle
            thump = np.sin(2*np.pi*70*u) * np.exp(-u/0.03)
            rustle = smooth(rng.standard_normal(len(u)), 8) * np.exp(-u/0.05) * 0.3
            step_sound = (thump + rustle) * np.sin(np.pi*u/0.15)**2
            add(step_sound, i/1000, x/5, 0.12)  # low volume, panned by x position
            last_step = step_idx

    # door creak open (5.7-6.6s)
    u = np.arange(int(0.9*SR))/SR
    creak = np.sin(2*np.pi*np.cumsum(180+120*u+25*np.sin(2*np.pi*23*u))/SR)
    creak_env = smooth(creak*(0.6+0.4*np.sin(2*np.pi*31*u)), 4) * np.sin(np.pi*u/0.9)**2
    add(creak_env, 5.7, 0.3, 0.10)

    # door close click (8.4-9.2s) - soft wooden click
    u = np.arange(int(0.12*SR))/SR
    click = np.sin(2*np.pi*220*u) * np.exp(-u/0.015)
    click_env = click * np.sin(np.pi*u/0.12)**2
    add(click_env, 8.4, 0.3, 0.08)

    for at, note in [(0.3, 74), (0.8, 79), (1.3, 83), (2.1, 81), (2.6, 79), (3.1, 76), (3.9, 74), (4.4, 76),
                     (4.9, 79), (5.5, 81), (6.4, 83), (6.8, 86), (7.2, 91), (7.8, 86)]:   # music box
        add(tone(note, 1.6, 0.5), at, 0.15, 0.2)
    for at, chord in [(0.0, (55, 62, 71)), (2.0, (52, 59, 67)), (4.0, (48, 55, 64)), (5.6, (50, 57, 66)),
                      (6.8, (55, 62, 71, 74))]:   # soft pad
        for note in chord:
            add(tone(note, 2.2, 1.4, ((1, 1.0), (2, 0.12))), at, 0.0, 0.07)

    fade = np.minimum(1, t/0.3)*np.minimum(1, (DUR-t)/0.9)
    mix *= fade[:, None]
    mix *= 0.8/np.abs(mix).max()
    with wave.open(os.path.join(OUT, "sound.wav"), "wb") as f:
        f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR)
        f.writeframes((mix*32767).astype(np.int16).tobytes())

else:
    # ------------------------------------------------------------------ indoor sound (gentle ambient)
    SR = 44100
    N = SR*DUR
    mix = np.zeros((N, 2))
    rng = np.random.default_rng(5)

    def add(sig, at, pan=0.0, gain=1.0):
        i = int(at*SR); sig = sig[:max(0, N-i)]
        mix[i:i+len(sig), 0] += sig*gain*(1-pan)*0.5
        mix[i:i+len(sig), 1] += sig*gain*(1+pan)*0.5

    def smooth(x, n):
        return np.convolve(x, np.ones(n)/n, mode="same")

    def tone(midi, length, decay, harmonics=((1, 1.0), (2, 0.25), (3, 0.08))):
        t = np.arange(int(length*SR))/SR
        f = 440*2**((midi-69)/12)
        s = sum(a*np.sin(2*np.pi*f*h*t) for h, a in harmonics)
        env = np.minimum(1, t/0.012)*np.exp(-t/decay)*np.minimum(1, (length-t)/0.08)
        return s*env

    t = np.arange(N)/SR
    # Gentle room ambience - soft wind through window
    for ch in (0, 1):
        w = smooth(smooth(rng.standard_normal(N), 80), 120)
        w /= np.abs(w).max()
        mix[:, ch] += w * 0.03 * (0.8 + 0.2*np.sin(2*np.pi*0.1*t+ch))

    # Occasional subtle creaks
    for at in [2.1, 5.4, 8.7]:
        u = np.arange(int(0.4*SR))/SR
        creak = np.sin(2*np.pi*np.cumsum(120+80*u)/SR)
        creak_env = smooth(creak, 4) * np.sin(np.pi*u/0.4)**2 * 0.05
        add(creak_env, at, 0.0, 0.08)

    # Soft music box melody (quieter, more intimate)
    for at, note in [(1.0, 72), (2.5, 76), (4.0, 79), (5.5, 77), (7.0, 74), (8.5, 76)]:
        add(tone(note, 2.0, 0.8), at, 0.0, 0.12)

    fade = np.minimum(1, t/0.5)*np.minimum(1, (DUR-t)/1.0)
    mix *= fade[:, None]
    mix *= 0.6/np.abs(mix).max()
    with wave.open(os.path.join(OUT, "sound.wav"), "wb") as f:
        f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR)
        f.writeframes((mix*32767).astype(np.int16).tobytes())

subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(OUT, "ghibli_silent.mp4"), "-i", os.path.join(OUT, "sound.wav"),
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", os.path.join(OUT, f"ghibli_shot{SHOT}.mp4")], check=True)
print(f"DONE: /content/ghibli_shot{SHOT}.mp4")
