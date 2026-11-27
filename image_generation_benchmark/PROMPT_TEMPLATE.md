# Reusable lesson illustration prompt

Use one scene per teaching beat. Name a visible action, the object it affects, and a location a learner can recognize. Put critical objects and gestures above the bottom caption area.

```text
[One style sentence with medium, shapes, palette and detail level]. [Who does what to which object, in what setting]. [Specify two or three distinct visual cues]. Wide 16:9 scene. Use one focal action and clear silhouettes. Keep subjects inside the frame. No lettering, captions, logos or watermarks. Illustration, never a photograph or 3D render.
```

For a series, keep palette, line weight, character description and medium identical across prompts. Change shot size, placement, pose or setting as needed. Use [prompts.json](prompts.json) for the literal prompts and the 20 overthinking scenes. The experiment uses text plus a seed. Identity and style consistency are scored separately from prompt meaning.

The SDXL Base comparison supplies a negative prompt. Lightning and the two FLUX configurations use their documented no-negative or CFG-1 paths, so the shared positive prompt carries visual exclusions.
