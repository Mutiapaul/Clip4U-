"""Original, prewritten Clip4U pilot. No model or video rendering is implied."""

TITLE = 'The Girl Who Stole the Storm'


def pilot_package():
    return {
        'mode': 'curated_pilot',
        'kind': 'movie',
        'research': ('Original Clip4U power fantasy pilot. Visual target: cinematic 9:16, 48–54 seconds, '
                     'six shots, photoreal period-fantasy acting, warm palace interiors, emotional close-ups. '
                     'A partial viewing of the linked Reel showed warm period interiors, tearful close-ups and court reaction shots; its full edit and effects '
                     'cannot be matched until a video or screenshots are provided.'),
        'script': '''THE GIRL WHO STOLE THE STORM — Episode 1: The First Spark
Genre: power fantasy. Running time: approximately 51 seconds.

1 (0–7s) HOOK. In a candlelit palace hall above a rain-soaked cliff city, a massive black bell silences the sky. Street courier Ilya Venn kneels beside her little brother Ren as his lantern goes out. VO: “In Veyra, the king owned every storm.”
2 (7–15s) DISCOVERY. A tear runs down Ilya's cheek. A gold fracture appears under her palm. Rain dripping through the hall's cracked roof stops midair. Ren whispers: “Ilya… what did you do?”
3 (15–23s) THREAT. Courtiers recoil as three faceless Bellguard descend the palace stairway. Their captain points a soundless blade at Ren. Ilya stands between them. VO: “Then he came for the only light I had left.”
4 (23–32s) FIRST POWER. Ilya catches one falling raindrop. It blossoms into a ring of gold lightning; every suspended drop becomes a tiny star. The captain charges. Ilya: “Then take mine.”
5 (32–42s) PAYOFF. After a close-up of Ren's fearful face, a low tracking shot follows Ilya's step. She sweeps her hand upward; a luminous storm wing lifts the blade away and shatters the black bell overhead. The city hears thunder for the first time in years.
6 (42–51s) END / SERIES HOOK. Dawn pours through the broken bell into the hall. The stunned court watches Ren laugh. On a distant tower, six more black bells answer with a single ominous pulse. Ilya looks up; a second wing flickers. VO: “One bell down. Six skies to free.”

End card: THE GIRL WHO STOLE THE STORM · PART 1 · Clip4U.''',
        'scene_prompts': '''CONSISTENCY BIBLE
Ilya Venn: original 22-year-old courier, warm brown skin, short textured black hair, thin scar across left brow, weathered charcoal cloak with a gold stitch on its right shoulder, brass satchel. Her magic is gold lightning shaped from suspended rain; no fire or purple energy.
Ren: original 11-year-old boy, close-cropped curls, ochre scarf, small unlit glass lantern. Bellguard: three anonymous figures in matte dark armor with smooth masks; captain carries one straight dark blade.
Veyra: original vertical cliff city with a candlelit palace hall, carved stone stairway, arched windows and enormous black bells. Night rain shifts toward dawn. Color lock: warm amber faces and candlelight, cool silver rain outside, restrained molten gold magic. Photoreal period-fantasy styling and expressive human performances. No logos, famous faces, text in generated footage or borrowed footage.

Generate six separate 9:16 shots. Reuse the same character reference images, wardrobe and location references for every shot. Each prompt contains one main motion; keep screen direction left-to-right and Ilya's gold stitch visible.

1 · 7s · Establish the original candlelit palace hall in a photoreal wide shot, then push toward Ilya kneeling with Ren and his dying lantern; a colossal black bell hangs beyond an arched window in the rain. Warm faces, natural fabric, stone detail, expressive acting. End with Ilya's hand near the ground.
2 · 8s · Intimate close-up on Ilya's tearful face, then tilt to her palm: a thin gold fracture glows under skin, roof-drip raindrops freeze, Ren's surprised face comes into focus behind her. Warm candlelight on skin, restrained gold bounce, one continuous move.
3 · 8s · Brief court reaction shot, then low angle behind Ilya's charcoal cloak as three Bellguard descend the palace stairs; their captain raises a dark blade toward Ren. Keep Ren safely behind Ilya, expressive faces, no injury shown.
4 · 9s · Close-up on Ilya catching one suspended raindrop, then orbit 90 degrees as a clean ring of gold lightning expands and frozen drops glint like stars. Keep her face, left brow scar, cloak and brass satchel consistent; legible hands and anatomy.
5 · 10s · Low lateral tracking shot of Ilya stepping forward and lifting her arm. One gold storm wing arcs upward, disarms the captain and fractures the enormous black bell into harmless light and stone dust overhead. One continuous action, grounded camera shake only on impact.
6 · 9s · Medium shot at dawn inside the hall: the court falls silent, Ren's lantern lights gold as he smiles, Ilya faces six distant towers through the arch;  a faint second wing forms behind her while the remaining bells pulse. Slow dolly out to a strong cliffhanger composition; leave clean lower area for editor-added title.''',
        'edit_plan': '''Timeline: 0:00 bell impact and instant visual hook; hold close-ups long enough for emotion, then hard cuts on movement at 0:07, 0:15 and 0:23; brief speed ramp only into the bell strike at 0:38; sound drop for 6 frames before thunder; cut to warm dawn at 0:42; title card after 0:51.
Sound: original or licensed low pulse, rain bed, brass bell, restrained magical crackle, one thunder hit, then warm resolving chord. Record original dialogue/VO; do not clone a real person's voice. Mix dialogue clearly above effects; make captions in the editor with safe margins.
Quality gate: compare face, scar, cloak stitch and satchel in all six shots; check hands and geometry frame by frame, consistent action direction, no flicker or warped props, safe sound levels, legible captions and a full 1080×1920 master. Re-render failed shots before assembling. This package is a storyboard, not rendered footage.''',
        'distribution': '''YouTube Shorts title: She Stole the Storm to Save Her Brother | Clip4U Fantasy Short
YouTube: The king took the sky. Ilya took it back. Part 1 of an original power fantasy series. #ShortFilm #Fantasy #Clip4U
Facebook: What if one raindrop could break a kingdom? The Girl Who Stole the Storm — Part 1. Would you watch Part 2?
Instagram: One bell down. Six skies to free. Original fantasy short by Clip4U. #FantasyReels #AIShortFilm
TikTok: She caught ONE raindrop and changed everything ⚡ Part 1 of The Girl Who Stole the Storm. #FantasyTok #Clip4U
Disclosure: Original fictional story; visuals created with AI-assisted production when rendered. Adjust disclosure to each platform's current controls before posting.''',
        'platforms': ['youtube', 'facebook', 'instagram', 'tiktok'],
        'review_checklist': ['Review original character continuity', 'Generate and inspect six original scene clips',
                             'Record or license sound', 'Add captions and platform AI labels',
                             'Approve final export before publishing'],
    }
