# Ghibli-inspired story reel (vork)
- ghibli.py builds each shot, renders it with vork (0.9.x) on Colab, then synthesises sound.
- Renders only on a GPU (Colab T4); vork does not run in Termux. Never try to render here.
- Keep ghibli.py as the single scene file. Do not split it.
- Work only in ~/ghibli-scene. Never edit other folders.
- No Co-Authored-By or Claude-Session lines in commits.
- Follow WORKFLOW.md for every change. Follow ART.md for every visual change; if a request conflicts with ART.md, say so before editing.

## Shots
- The SHOT environment variable picks the shot (default "1"). Each shot is 10 seconds (DUR = 10).
- Output video: /root/ghibli-scene/output/ghibli_shot{SHOT}.mp4.
- Shot 1: outdoor valley; the girl walks the stone path, enters the cottage, the door closes.
- Shot 2: inside the cottage (work in progress).
- A change for one shot must not change any other shot.

## vork rules (learned from errors)
- Every animation track must name a node that exists (m_<material> or the m_g_* girl parts), or vork fails with "unknown node".
- flat() takes no alpha argument.
- Light shapes: "rectangle" (not "rect"); size is a single number; angle is only for sun lights.
- A program used as an environment light needs float3 environment(EnvironmentContext ctx, Inputs inputs).
- A program's Inputs struct must declare every input its materials pass.
- After an edit, confirm it is saved in the file; do not report edits that are only planned.