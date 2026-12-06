# Clip4U paid video generation

The original 150-second pilot can use fal's Kling 3.0 Standard text-to-video model to generate 12 vertical clips with native audio. Clips are produced one at a time, saved to the Railway volume, normalized by FFmpeg, and assembled into a review MP4. The owner sees and approves the output before publishing. There is no automatic retry after a failed submission, to avoid duplicate charges.

The published audio-on price checked on 2026-12-06 was $0.126 per second. The 150-second pilot is estimated at $18.90 in model charges, before any rerenders, fees or price changes. Output quality and consistent faces, voices or dialogue are not guaranteed by text prompts. The studio's final movie still needs human inspection and may need regenerated clips and caption/sound correction. This is not a free part of ChatGPT Plus or Railway hosting.

To enable a paid run, create a fal API key in your own fal account. Add `FAL_KEY` and `CLIP4U_MAX_VIDEO_COST_USD` as Railway service variables. The cap must be at least `18.90` for this pilot; choose a cap you can afford and check current pricing before starting. Never put the key in the source repo or chat. The studio's **Generate review video (paid)** button starts exactly one run for a draft in review; it does not run automatically each day. The dashboard shows when scenes are generating and offers an authenticated preview once all finish.

The current studio does not auto-publish to social platforms. It uses model-generated audio and does not yet guarantee subtitle timing or final sound mixing. Before posting, review the entire film, add/correct captions, confirm rights and use each platform's AI disclosure controls. If a scene fails, inspect the provider account's charges before starting another run.

The reference video is analyzed for broad cinematic techniques. Its footage, dialogue, characters and marks must not be sent as scene generation input or included in the finished film.
