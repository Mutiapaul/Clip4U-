# Clip4U original AI movie workflow

Clip4U uses a reference only to study broad filmmaking techniques, then creates a new original story. It must not reuse someone else's footage, characters, plot, dialogue, voice, or distinctive shots. Upload a reference video you are permitted to analyze (up to 80 MB), or enter technique notes instead.

1. Create a movie brief with a premise and direction. If there are no written reference notes, the brief waits for a reference upload. Reference clips are stored privately on the server; they are never included in the exported movie.
2. With `OPENAI_API_KEY`, a vision-capable model examines up to three small frames from the clip. The Reference Analyst records general pacing, composition, color, lighting, and mood. Without a key, the draft is clearly labeled a starter template and the owner supplies their own notes.
3. Story Writer builds a 45–60 second original screenplay; Visual Director writes a character bible and six consistent scene prompts; Editor writes the assembly and sound plan; Distributor writes platform captions and AI disclosure. Review and edit these drafts in the dashboard.
4. Generate or film original scene clips with a video tool of your choice. This version does not call a video generation API, and ChatGPT Plus does not include API credits for the hosted app. Upload pilot scene clips 1–12 in order (up to 40 MB each) and approve the package.
5. Assemble at least two consecutive scenes into a silent 720×1280 MP4 review cut. Add original/licensed music, voice and effects in an editing tool before publication. The tool does not auto-publish.

The original power fantasy pilot was updated using the full 150-second video supplied by the owner. The hosted app still does not fetch Facebook links directly. Other new briefs without a video may use written notes or wait for an upload. The pilot is a prewritten 12-scene package; other generated briefs currently use 6 scenes.

The original creator-tool brief mode remains available through the API with `kind: "creator"`, but the dashboard now defaults to original movie projects. Existing jobs are preserved with their original kind.
