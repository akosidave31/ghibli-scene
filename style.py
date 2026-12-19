"""Shared Ghibli look: colour helper, palette, style knobs, shaders, programs."""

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
    "bark_sun":       "7d5030", "bark_shade":      "422d22",
    "leaf_sun":       "93bd48", "leaf_shade":      "356248",
    "leafHi_sun":     "c6dc5e", "leafHi_shade":    "74a04a",
    "leafDeep_sun":   "2e5141", "leafDeep_shade":  "1c3530",
    "fg_sun":         "5c9446", "fg_shade":        "2b5442",
    "bush_sun":       "86b473", "bush_shade":      "4f8274",
    "grassA_sun":     "a6cc58", "grassA_shade":    "4f7f52",
    "grassB_sun":     "86b348", "grassB_shade":    "46754f",
    # Grass blade colour ramp (5 materials, deep cool → warm sunlit)
    "blade1_sun":     "2f5d4a", "blade1_shade":    "1a3a30",
    "blade2_sun":     "3e7a42", "blade2_shade":    "25552e",
    "blade3_sun":     "4f8a3c", "blade3_shade":    "33602c",
    "blade4_sun":     "7db84a", "blade4_shade":    "5a8c35",
    "blade5_sun":     "a8c95a", "blade5_shade":    "7fa845",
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
    "ground_g1":        "9cc454", "ground_g2":         "83b04a",
    "ground_path":      "dcc08a", "ground_shade":      "4a7a54",
    "ground_near":      "3d6b3f",  # deep cool green for near-camera ground
    "ground_band_sun":  "a9c45a", "ground_band_shade": "4f7f45",  # warm/cool streaks along wind
    # Doorway / cottage accents
    "doorway":        "ffcc70",
    # Wooden door (new)
    "door_plank1_sun": "a06840", "door_plank1_shade": "5d3d2a",
    "door_plank2_sun": "965f38", "door_plank2_shade": "573827",
    "door_plank3_sun": "8d5630", "door_plank3_shade": "523324",
    "door_plank4_sun": "9c663e", "door_plank4_shade": "5a3b28",
    "door_plank5_sun": "a56d44", "door_plank5_shade": "60402c",
    "door_gap_sun":    "3d2518", "door_gap_shade":    "251810",
    "door_frame_sun":  "6b3f25", "door_frame_shade":  "3d2418",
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
  float hi=0.0; float sway=0.0; float top=0.0; float field=0.0; float3 band_sun=float3(0,0,0); float3 band_shade=float3(0,0,0); };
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
  // field streaks: same band as ground, tint blade colour toward band_shade/band_sun
  if(inputs.field > 0.0){
    float band = fbm(ctx.POSITION.xz*float2(0.08, 0.6));
    band = smoothstep(0.45, 0.55, band);
    col = lerp(col, lerp(inputs.band_shade, inputs.band_sun, band), inputs.field * 0.45);
  }
  return unlit(col*(1.0+(fbm(p*inputs.grain*0.4+3.1)-0.5)*0.2));
}
"""

GROUND = """
struct Inputs { float3 g1=float3(0.35,0.5,0.12); float3 g2=float3(0.25,0.4,0.09);
  float3 path=float3(0.7,0.5,0.25); float3 shade=float3(0.08,0.18,0.2);
  float3 near=float3(0.24,0.42,0.25); float3 band_sun=float3(0.66,0.77,0.35);
  float3 band_shade=float3(0.31,0.5,0.27); };  // warm/cool streaks along wind (x axis)
Closure surface(ShadingContext ctx, Inputs inputs){ Closure c={}; c.specular_weight=0.0; return c; }
Closure lit(ShadingContext ctx, Inputs inputs, Lighting light){
  float2 p=ctx.POSITION.xz;
  float3 col=lerp(inputs.g1,inputs.g2,smoothstep(0.44,0.56,fbm(p*0.45)));
  // Add long soft streaks along x (wind direction): scale x down, y up for elongated bands
  float band = fbm(p*float2(0.08, 0.6));
  col = lerp(col, lerp(inputs.band_shade, inputs.band_sun, smoothstep(0.45, 0.55, band)), 0.5);
  // Blend toward deep cool green as world z goes from 6 (far field) to 13 (near camera)
  float near_blend = smoothstep(6.0, 13.0, p.y);
  col = lerp(col, inputs.near, near_blend);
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

WATER = """
struct Inputs { float3 deep=float3(0.15,0.4,0.4); float3 shallow=float3(0.25,0.55,0.55);
  float3 sky=float3(0.55,0.78,0.88); float3 glint=float3(1.0,0.85,0.5); };
Closure surface(ShadingContext ctx, Inputs inputs){
  Closure c={}; c.specular_weight=0.0; return c;
}
Closure lit(ShadingContext ctx, Inputs inputs, Lighting light){
  // Expect river geometry to have a 'd_center' attribute (0 at center, 1 at edges)
  // Passed via vertex buffer or computed from position.x relative to river center
  float d = 0.0;
  // We encode distance from center in a custom attribute; fallback to world x position relative to river
  // For now use POSITION.x as proxy (river flows roughly along -z)
  float3 p = ctx.POSITION;
  // Soft elongated ripple streaks along flow direction (z axis)
  float ripple = fbm(float2(p.x*0.8 - ctx.time*0.3, p.z*0.08 + ctx.time*0.12));
  // Distance from river center: estimate from width (~1.25 to 1.75 half-width)
  // We build river as center + edges so d comes from which strip we're on
  // Use rest_position.x as distance proxy (center strip has small |x|, edge strips have large |x|)
  float d_center = abs(ctx.rest_position.x) / 1.75; // 0 at center, ~1 at edges
  d = saturate(d_center);
  // Base colour: deep in center, shallow toward edges
  float3 base = lerp(inputs.deep, inputs.shallow, smoothstep(0.3, 0.8, d));
  // Ripple modulation: slight colour shift along streaks
  base += (ripple - 0.5) * 0.04;
  // Sky reflection: grows at glancing angles (low view dot normal)
  float view_dot_n = abs(dot(ctx.NORMAL, ctx.incoming));
  float fresnel = pow(1.0 - view_dot_n, 3.0);
  float3 refl = lerp(base, inputs.sky, fresnel * 0.6);
  // Sun glints: small bright specks at high fresnel, driven by noise
  float glint_noise = fbm(float2(p.x*12.0 + ctx.time*0.7, p.z*2.0 - ctx.time*0.5));
  float glint = smoothstep(0.96, 1.0, fresnel + (glint_noise - 0.5) * 0.08);
  float3 col = lerp(refl, inputs.glint, glint * 0.5);
  // Shadow tint from environment
  float shadow = 1.0 - dot(light.direct, float3(0.2126,0.7152,0.0722));
  col = lerp(col, @SHADOW_TINT@, shadow * @SHADOW_TINT_AMOUNT@);
  return unlit(col);
}
"""


# Placeholder replacements after all shaders are defined
TOON = TOON.replace("@SHADOW_TINT@", STYLE["shadow_tint"]).replace("@SHADOW_TINT_AMOUNT@", STYLE["shadow_tint_amount"])
TOON = TOON.replace("@GUST_SPEED@", STYLE["gust_speed"]).replace("@GUST_PUSH@", STYLE["gust_push"]).replace("@GUST_BOOST@", STYLE["gust_boost"])
TOON = TOON.replace("@RIM_COLOR@", STYLE["rim_color"]).replace("@RIM_AMOUNT@", STYLE["rim_amount"])
TOON = TOON.replace("@DAB_AMOUNT@", STYLE["dab_amount"])

GROUND = GROUND.replace("@SHADOW_TINT@", STYLE["shadow_tint"]).replace("@SHADOW_TINT_AMOUNT@", STYLE["shadow_tint_amount"])
WATER = WATER.replace("@SHADOW_TINT@", STYLE["shadow_tint"]).replace("@SHADOW_TINT_AMOUNT@", STYLE["shadow_tint_amount"])

PROGRAMS = {k: {"source": COMMON+v} for k, v in
            {"sky": SKY, "toon": TOON, "ground": GROUND, "flat": FLAT, "flat_pure": FLAT_PURE, "water": WATER}.items()}