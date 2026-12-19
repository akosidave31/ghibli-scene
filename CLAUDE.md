# Ghibli-inspired story reel (vork)
- ghibli.py builds each shot, renders it with vork (0.9.x) on Colab, then synthesises sound.
- Renders only on a GPU (Colab T4); vork does not run in Termux. Never try to render here.
- style.py holds the shared look (shaders, PALETTE, STYLE). Scene files import it. Never change style.py for one scene; override in the scene file if needed.
- Work only in ~/ghibli-scene. Never edit other folders.
- No Co-Authored-By or Claude-Session lines in commits.
- Follow WORKFLOW.md for every change. Follow ART.md for every visual change; if a request conflicts with ART.md, say so before editing.

## Shots
- The SHOT environment variable picks the shot (default "1"). Each shot is 10 seconds (DUR = 10).
- Output video: /root/ghibli-scene/output/ghibli_shot{SHOT}.mp4.
- Shot 1: outdoor valley; the girl walks the stone path, enters the cottage, the door closes.
- Shot 2: inside the cottage (work in progress).
- A change for one shot must not change any other shot.

## "fix the system"
When I say "fix the system": look back over this session for errors, wrong edits or wasted render runs. For each new lesson, add one short rule line to the right section of CLAUDE.md (or WORKFLOW.md for process steps, ART.md for style). Do not repeat rules already there, do not edit ghibli.py, and show me the lines you added.

## vork rules (learned from errors)
- Every animation track must name a node that exists (m_<material> or the m_g_* girl parts), or vork fails with "unknown node".
- flat() takes no alpha argument.
- Light shapes: "rectangle" (not "rect"); size is a single number; angle is only for sun lights.
- A program used as an environment light needs float3 environment(EnvironmentContext ctx, Inputs inputs).
- A program's Inputs struct must declare every input its materials pass.
- After an edit, confirm it is saved in the file; do not report edits that are only planned.
- A refactor adds only the keys the prompt lists and never turns every constant into a setting; if the list looks incomplete, ask before adding more.
- A refactor never reuses an existing PALETTE entry unless its hex value is exactly the same.
- Shader colours are never typed in as numbers: they come from PALETTE through C() and are passed in as material inputs (struct defaults are zero).
- If a requested change gives the same numbers as before, say so instead of reporting it as a fix.

## Camera and placement rules (learned from errors)
- Before changing a camera or placing objects near it, check the girl's position from walk() for t from 0 to 9: she must stay in frame and at least 2 units in front of the camera.
- Objects must stay at least 0.5 units from the girl's walk path and the stone path.
- Check framing with the lens field of view (35mm: about 54 degrees across, 32 degrees up and down) at the object's distance from the camera.
- Foreground framing plants cover at most about 20% of the frame width per side, with tops in the bottom third.
## scene_farm.py (mountain farm)
- Story: a farmer feeds his chickens beside his bahay kubo. Concept image: refs/farm_concept.webp.
- FEATURES dict at the top turns parts on and off. Colours live only in FARM_PALETTE (hex, used through C()). Sun and sky are in FARM_STYLE.
- Order of sections: ground and dirt yard, terraces (rings around HILL_C), far layers (ridge()), trees (pine, small_pine, banana), grass, kubo (KUBO, box6, hip_roof), coop (COOP), chickens (CHICKENS list, chicken() builds a body group and a head group), farmer (FARMER, SHOULDER, FARMER_NODES, ARM_NODES), throw (ARM_KEYS, RELEASES, CORN), lights and camera, tracks (camera push, arm, corn, chickens), write_scene, then the post-pass (NO_SHADOW and node translations), then render.
- Keep the post-pass right after write_scene. Every track must name a node that exists (m_<material>).

Lessons:
- Dark things near the camera (door/window openings, eyes, hair) use the flat_pure program. flat adds a pale haze to near objects and toon shade gets the blue-grey shadow tint, so both turn dark colours grey.
- kit.write_scene only turns off shadows for ghibli.py's material names. Each scene turns off its own after write_scene with a NO_SHADOW list.
- Big leaves near the camera (banana, pine) cast long shadows that can put a character in shade. Put them in NO_SHADOW when the character must be in sunlight.
- Anything that moves on its own (a chicken, its head, an arm, a handful of corn) gets its own materials, so it becomes its own node m_<material>. Build it around its pivot at (0,0,0) and set the node translation after write_scene.
- A scene that needs a different shadow tint swaps it in its own copy of the programs, never in style.py.
