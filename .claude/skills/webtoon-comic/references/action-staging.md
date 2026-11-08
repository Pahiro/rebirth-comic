# Action staging: making fight and power panels hit

Image generators draw beautiful *illustrations of* an action: centred, side-on, eye level, at the
moment of contact. That is the weakest way to stage action. This guide is what to write into a
panel's `shot`, `pose`, `action` and `lighting` instead. It applies to any comic; the comic's own
bible defines what its magic looks like (see "The power's visual grammar" below).

Research notes behind it: Maple Lam on Naruto's camera work, Clip Studio effect tutorials
(PavaJuega, O_kids), animation principles (anticipation, follow-through, line of action), and
generator prompting guides (Runway and others). Sources at the end.

## 1. Pick the right instant (`beat`)

Contact frozen in a still looks static. Choose one of three beats per panel, and say it in the action:

| Beat | What the panel shows | Why it works | Prompt words |
|---|---|---|---|
| **windup** | The instant before: weight loaded, blade drawn back, mana gathering, the enemy's mouth opening | Tension; the reader's mind finishes the blow | "the instant before the strike", "coiled", "drawn back to the limit" |
| **impact** | Contact, but shown through what *reacts*: a shockwave ring, stone cracking outward, dust and debris thrown, hair and cloth snapping away from the hit | The world's reaction sells the force, not the pose | "at the moment of impact", "a ring of shockwave", "debris blasting outward" |
| **aftermath** | Just after: follow-through, a body skidding back with heels ploughing the ground, a blade at the end of its arc, debris still hanging in the air, smoke | Shows how much force there was | "a split second after", "still sliding back", "debris still in the air" |

A fight sequence alternates them: windup → impact → aftermath → reaction close-up. Never three
"impact" panels in a row.

## 2. Move the camera

- **Never default to side-on eye level for action.** Choose one, and say it plainly:
  - *worm's-eye*: camera at ground level looking up; makes the attacker towering, the blow crushing.
  - *bird's-eye / high angle*: looking down on someone being hit or knocked down; vulnerability, scale.
  - *Dutch tilt*: give a number ("the whole frame tilted about 20 degrees"). Vague "dutch angle" is ignored.
  - *Foreshortened toward the lens*: "her sword point thrust straight at the viewer, huge in the
    foreground, her body small behind it". Strongest single trick for a thrust, a punch or a spell.
  - *Over the shoulder / reverse*: from behind the defender, so the attack comes at us.
- **Change angle between consecutive action panels** (attacker's side, then the reverse), but keep
  left and right consistent within an exchange so the reader stays oriented (use the location map
  and `camera`).
- **Scale contrast**: a small figure against a huge enemy reads as danger. Put both in frame, and
  name the size relation with a body landmark ("its head alone as big as she is").

## 3. Pose: a line of action

- One strong curve or diagonal through the whole body: "her body one long diagonal from back foot to
  sword point". Twisted torso, weight clearly on one foot, limbs at full extension.
- Off-centre subject, cropped by the panel edge on the side it's moving toward.
- Hair, cloak, ribbons and loose cloth all streaming the *same* way, along the motion or away from
  the blast. Say which way.
- Hands in contact are where generators break (see SKILL.md rule 14). In fast action, frame hands
  out or blur them.

## 4. Make the world react

Every impact panel names at least two reactions: cracking stone, a crater, dust or ash thrown in a
ring, sparks, splinters, water spraying, grass flattened outward, a shockwave ring distorting the air,
torn cloth. Mass comes from what moves, not from the hitter.

## 5. Motion

- "Directional motion blur on the background, streaking left to right; the face and blade razor sharp."
  The subject stays sharp; the world smears.
- Speed lines and impact flashes are art, not text: "radiating speed lines drawn in ink behind her",
  "a stark white impact flash". (Lettered SFX stay ours, rule 6.)
- An after-image or smear trail behind a fast limb or blade: "a pale smear trail along the sword's arc".

## 6. Energy and magic: how to draw it

From the effect tutorials, in prompt terms:
- **A source and a direction.** Power comes *from* somewhere (the chest, a palm, the blade) and goes
  *somewhere*. Name both: "ember light pours out of her chest along her arms into the blade".
- **A layered build**: a near-white core, a coloured body, a soft glow, then particles thrown along
  the direction of travel. Prompt: "a white-hot core, ember-orange flame around it, a soft orange glow,
  sparks streaming off along the swing".
- **Jagged, asymmetric shapes**, never a smooth even halo. Thin-thick-thin strokes.
- **The power is the key light.** It lights the face and body from its side and kills the shadows
  there; everything away from it falls dark. Say "lit from below by the ember light in her hands".
- **Foreshortened power** (a blast at the viewer): small and tight at the source, widening as it comes.
- **Keep it off the face.** Swirl power around the figure, not across the eyes; the expression carries
  the panel.
- **Escalate by stage.** The bible's stage table decides how much light leaves the body (see the
  comic's own grammar).

## 7. Panels and pacing (we compose the page)

- The biggest blow gets a `tall` or `bleed` panel with a gap before it; the reader scrolls into it.
- Before the big one, slow down: two or three tight `inset` close-ups (eyes, a hand tightening, the
  enemy's mouth glowing). Then the release.
- After it, a quiet reaction panel: someone's face, a small sound.
- Keep text out of action panels; at most one SFX and one short line.
- Use `tilt` on the frame for chaos, sparingly (not every panel).

## What our A/B test showed (rebirth comic, part 5 drake fight, 2026-11-08)

- **Followed well:** what is close and in front (a reaching hand, a figure filling the foreground),
  world reactions (debris, cracked stone), and the power as the only light. p55 and p72 were clear wins.
- **Ignored:** camera roll in degrees and extreme camera positions ("camera under its chest" stayed
  beside her). So: put roll in the panel's `tilt:` (the letterer slants the frame) and get
  foreshortening from `foreground:`, not from a camera position.
- These rules are built into the panel fields `beat`, `react`, `foreground`, `blur` and `fx`
  (panel-schema.yaml); the checker warns on vague action words and on tilts written into the shot.

## 8. Prompt checklist for an action panel

1. Beat: windup / impact / aftermath, stated in the action.
2. Camera: one named angle (worm's-eye, high, tilted N degrees, foreshortened at the lens).
3. Pose: one line of action; which way hair and cloth stream.
4. Reaction: two things the world does.
5. Power (if any): source → direction, the layered build, what it lights.
6. Motion: what is blurred, what is sharp.
7. Scale: one landmark comparison if two sizes meet.

Avoid the vague words ("dynamic", "epic", "cinematic shot", "intense action"): generators ignore
them. Concrete camera and physics words work.

## Sources

- Maple Lam, "Naruto and the Fun Use of Camera Angles": https://maplelam.substack.com/p/naruto-and-the-fun-use-of-camera
- PavaJuega, "How to draw magic effects" (Clip Studio Tips): https://tips.clip-studio.com/en-us/articles/4514
- O_kids, "How to Make Fantasy Effect Webtoon" (Clip Studio Tips): https://tips.clip-studio.com/en-us/articles/15368
- "Webtoon 101" (Clip Studio Tips, on impact panels and two panels per screen): https://tips.clip-studio.com/en-us/articles/4143
- Toons Mag, "How to capture motion in a single panel": https://www.toonsmag.com/how-to-capture-motion-in-a-single-panel/
- Runway, camera angle and shot type tips (worm's-eye and foreshortening prompts): https://runwayml.com/resources/ai-camera-angle-shot-type-tips
- ImagineFX, "Learn to draw an epic fight scene" (S-curves and foreshortening over speed lines): https://magzter.com/stories/Entertainment/ImagineFX/LEARN-TO-DRAW-AN-EPIC-FIGHT-SCENE
- Line of action: https://design.tutsplus.com/tutorials/cartoon-fundamentals-how-to-create-movement-and-action--vector-19904
