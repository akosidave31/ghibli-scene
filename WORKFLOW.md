# Ghibli scene workflow

**Legend:** [TERMUX] = Termux shell · [COLAB] = Colab cell · [CLAUDE CODE] = prompt for Claude Code

## The loop
Diagram (mermaid):
```mermaid
flowchart LR
  START["New session"] --> SETUP["Colab setup cell see Copy-paste prompts"]
  SETUP --> C["Colab clone repo"]
  C --> D["Colab STILL=6 still render"]
  D --> E["Phone look at screenshot"]
  E -->|good| F["Next round"]
  E -->|broken| G["Termux git revert HEAD push"]
  G --> A["Termux Claude Code edits ghibli.py"]
  F --> A
  A --> B["Termux syntax check commit push"]
  B --> C
```

## Where each step runs
Table with columns Step | Where | Command:
- Edit one change | Termux, Claude Code | prompt "Edit only ghibli.py"
- Syntax check | Termux | python -c "import ast; ast.parse(open('ghibli.py').read()); print('syntax OK')"
- Save | Termux | git add -A && git commit -m "[message]" && git push
- Colab setup | Colab | run once per new session
- Get the new code | Colab | %cd /content then rm -rf ghibli-scene and git clone -q https://github.com/akosidave31/ghibli-scene
- Still preview (about 1 min) | Colab | !STILL=6 VORK_BIN=/root/.local/bin/vork python ghibli-scene/ghibli.py
- Show still | Colab | IPython Image on /content/still.png
- Full film with sound (about 5 min) | Colab | python ghibli-scene/ghibli.py, then copy /root/ghibli-scene/output/ghibli_final.mp4 to /content and download
- Undo last round | Termux | git revert HEAD && git push

## Adding a new object
Diagram (mermaid):
```mermaid
flowchart TD
  M[1. Material: toon, flat or clone] --> G[2. Geometry: tri, poly, disc or box into M]
  G --> N[3. Node: static, or move it with an animation track]
  N --> T{Animated?}
  T -->|yes| TR[Track path must be nodes m_NAME, same name as the node]
  T -->|no| S[Skip]
  TR --> C[4. Syntax check and still render]
  S --> C
```

## Rules
- One visible change per round.
- Every animation track must name an existing node.
- Each per-object material slows the render, so reuse materials where you can.
- Always render a still before the full film.
- style.py holds the shared look (shaders, PALETTE, STYLE). Scene files import it. Never change style.py for one scene; override in the scene file if needed.
- Never add Co-Authored-By or Claude-Session lines to commits.
- For camera or framing changes, render stills at 1 s and 5 s (STILL=1 and STILL=5) before the full film.
- For refactors, run the Colab identity check (before rendering).

## Copy-paste prompts
[CLAUDE CODE] Start session:
```
Read CLAUDE.md and WORKFLOW.md, then wait for my change.
```

[CLAUDE CODE] One change:
```
Edit only ghibli.py. Do not run any commands. <describe one change>. Keep everything else identical and show a short diff summary.
```

[COLAB] Session setup:
```
%cd /content
!nvidia-smi -L
!git clone -q https://github.com/voyager-so/vork /content/vork
!cd /content/vork && bash install.sh
!ls -l /root/.local/bin/vork
```

[TERMUX] Check and save:
```
cd ~/ghibli-scene && python -c "import ast; ast.parse(open('ghibli.py').read()); print('syntax OK')" && git add -A && git commit -m "[message]" && git push
```

[COLAB] Still preview:
```
%cd /content
!rm -rf ghibli-scene && git clone -q https://github.com/akosidave31/ghibli-scene
!STILL=6 VORK_BIN=/root/.local/bin/vork python ghibli-scene/ghibli.py
```
Then show /content/still.png with IPython Image.
```
from google.colab import files
files.download('/content/still.png')
```

[COLAB] Full film:
```
!python ghibli-scene/ghibli.py
!cp /root/ghibli-scene/output/ghibli_final.mp4 /content/ghibli_final.mp4
```
Then download with `from google.colab import files; files.download('/content/ghibli_final.mp4')`.

[TERMUX] Undo last round:
```
cd ~/ghibli-scene && git revert --no-edit HEAD && git push
```