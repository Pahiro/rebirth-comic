# Arc 2 outline: The Iron Company (v1.0, 15 chapters, signed off by Bennet 2026-11-12)

> **Partly superseded.** `rewrite-framework.md` (2026-12-22) lists which chapters of this arc are rewritten or revised. Chapters it
> doesn't name stay as they are, and the "Edition 2" entries below (old numbers) still describe them.

## Edition 3: Arc 2 (new 16-30)

What changes is in `rewrite-framework.md`; that file is the only place the list is kept. Scene lists are added
here, one chapter at a time, for Bennet's sign-off.
<!--SCENES-->

---

# Edition 2 (old numbers, kept for reference)

Chapters 15–29 of Season 1 (one chapter longer than the arc table first planned). Wren is 15 at the start and 17 at the end; Rook goes from 4 to 6.
About two years, from the summer after the Ashfall to Rook's sixth spring. Narration stays first
person, past tense: Wren. Since Rusk's death the "I" is more Wren than Cassian, and it shows in the
company: she knows these men as Cassian did, but she cares for them as Wren.

Each chapter has its scene list and timeline (CLAUDE.md, steps 8 and 9) under its entry below.
**Bennet asked (2026-11-13) for the scene lists and the prose drafted together, so he can review and
refine them.** None of it is signed off yet. Drafts are in `prose/chapters/ch-15.md` to `ch-29.md`.
Names marked *(new)* are Claude's proposals.

**New names in the drafts** *(new, for Bennet to accept or change)*: **Brindle**, the village with the
tithe barn where the Dawn Sisters' hospice sits, a day east of Ashgrove on the King's Road; **Fallow
Mill**, the Iron Company's first camp; **Ketter's Ford** on the Corran (ch 18) and **the Black Wethers**,
the eighty-man company Halden spends there; **Scarrow**, the Drover's valley (ch 25–26); Ashgrove levy
men **Ned Coster** (lives), **Will Carrow** and **Jem Hatch** (die at the ford); the dawnmilk buyer at
the hospice wears **a red lantern on his sleeve**, a plant for Sefton Marr's Red Lanterns (arc 5).

## Decisions (Bennet, 2026-11-12)

- **The Vales live.** In ch 12 the smith took the southern contract, and the family went south together,
  Brenna (19, unmarried; 4 years older than Wren) with them. Cassian was erased, so the smith only ever had a daughter: Brenna
  works the forge beside him because there's nobody else, and the army work Wren's contract brought
  needs the hands. They live at **Tollard**, a toll-bridge town on the southern road. The Iron
  Company winters there. After the war's first years, when the Eastmarch is safe, the Vales go home and
  rebuild Ember Cross (that's where Brenna is in arc 10).
- **What saving them cost Brenna.** She never meets her miller two valleys over. The four sons and the
  eldest named after Cassian never exist. Only Wren knows, and she feels it once, at the forge, silently.
- **Isolde without the mask, in private.** When Wren volunteers for the Dawn Sisters, Isolde says what
  she has never said: she has nearly lost Wren twice (Wendle, the ash). Her daughters hear for the first
  time what they are to her. She still never learns the truth (arc 10), and she still loses: the house
  can't afford her argument. Arc 3's "the armour fails" stays the public failure, against Edric.
- **Maribel stays, by choice.** She wants to go with Wren; she'd find out within a week that Wren is
  never on the wards, and the house needs her match. She looks at their mother and says somebody has
  to stay. Builds the mother-and-eldest bond that pays at the Sun Altar (arc 9).
- **Edric: the light version.** He owes the Crown a levy. He sends it under **Petch** the gamekeeper
  (Petch comes home in arc 3 with fewer men than he took; Bennet, 2026-11-12) and stays at Ashgrove, which sits on the King's Road two days from the pass, to supply the army
  (remounts, forage, billets). Halden's losses reach him as names in letters, and he reads them to the
  families at the chapel door. He gets bad news on paper, which is how he takes everything. He and Ash
  never meet.
- **The dragon ladder** (in `power-and-seal.md`): drakes, old drakes, true dragons, ancient true
  dragons, Elders. Drake hearts do nothing for her now; old drakes are crumbs. True dragons don't speak
  in balloons.
- **The arc's dragon: the Drover** (the soldiers' name for it). A true dragon of the Cinderlands whose
  one drive is to gather: it herds the drake packs in Vharoth's wake, so where it goes, the drakes come
  in hundreds. Halden's army brings it down in the arc's last battle with the Iron Company sent in as
  the forlorn hope. Old Tam dies there; Ash makes the kill unseen and takes the heart; Halden claims it.
- **The Rusk tears: the carving.** The applewood stays blank for a year; then something comes out of
  it, a little knight with his hilt at his lips. Rook asks "Who's that?" and Wren can't answer.
- **Finances: the stake is laid here, the rescue is arc 3.** See "The money plants" below.

## Production: 85–100 images a chapter (Bennet, 2026-11-12)

Every chapter in this arc is planned to **85–100 panels**, and the extra length goes mostly into the
action, done properly: fights broken into beats that follow on from each other, frame to frame, with
everyone's position planned. So each action chapter gets, before its part script:
- a **battle map** for each fight location in `bible.yaml` (`map` with landmarks and viewpoints), and
  `positions` and `camera` on every action panel, so left and right, distance and facing carry from one
  frame to the next (`check_script.py --map pXX` to check);
- a **beat sheet** per fight: who moves where, in order, windup → impact → aftermath, with reaction
  shots, following `references/action-staging.md`;
- prose that gives the fight enough distinct moves to carry that many panels. Chapter scene lists will
  be reworked for length when each chapter is planned; the chapter shapes below are the story, not the
  final panel budget.

**Re-cut for length (Bennet, 2026-11-17): about 3,400 words a chapter.** Chapters 19–29 were re-cut on
scene breaks: ch 19 ends on the VALE board; the binding closes ch 20; ch 25 ends as the herd comes out of the
mist; ch 26 ends on the ring; ch 27 opens on Tam and ends on Sim Duckett's death; ch 28 opens on Maribel's
letter. New scenes: two lives at Tollard and Sim on the ward (ch 20), Hild at the stillroom door (ch 22),
the burns row (ch 27). Ch 22, 23, 24 and 29 stay short (2,600–2,900): quiet chapters whose panels come
from silent beats. Moved scenes are marked *(moved … 2026-11-17)* in the tables below.

## Through-lines

- **The cover and its costs.** Mother Hild signs her duty rolls and forwards her letters home through
  the Church post. Every letter from Maribel is one Wren answers with lies about the wards. Each one
  costs a little.
- **Ash.** Gage works out within a month that Ash is a girl, and says nothing; he waits for her to tell
  him, and she never does. Dagny is the first to say it aloud and the first to decide she doesn't care.
  Wren knows every man's stories before he tells them, and has to pretend to laugh.
- **Maribel and Rook (Bennet, 2026-11-12: "some kind of relationship while Wren is away").** Wren
  knows from the old life that the company winters in the south, out of reach of Cobb's Ford. So before
  she leaves (ch 15) she trusts Maribel with one secret, the first she's ever told her: there's a child
  on a hill farm at Cobb's Ford who watches the road, and if Wren can't come, go. Maribel: "I don't want
  to know." / "You don't have to. Just go." Maribel's own war work is charity rounds of the burned farms
  (her answer to wanting to contribute, and Isolde's blessing on it), and Cobb's Ford becomes one of her
  stops. The reader and Wren learn it at the spring visit (ch 21), where Maribel is on her round: "the lady"
  came every month all winter, with a groom and a basket, and stayed. Maribel never asks the child's
  name or why, and Rook never learns the lady is the soldier's sister.
  - **Captain.** Wren gives Rook Maribel's wooden horse on the last visit before winter (ch 19): "You
    can have him until I come back" (Maribel's ch 3 line, turned). In the winter Rook shows the lady her
    horse. In spring Rook tells Wren the lady cried when she saw him (before the outburst). Wren knows why; Rook doesn't.
  - **The cost** *(for arc 3)*: an Ashgrove daughter on that lane all winter is a link between the house
    and the child. When Wren's enemies look into "the soldier" and the child, it's one more thread that
    leads them to Ashgrove's door.
  - The relationship carries on through arc 3 in small ways (Maribel's letters mention "the farm" and
    nothing else).
- **The soldier's visits.** Rook (4–6) at the Fenns' farm. A ritual: Rook on the gate, the fox and the
  hare, the thorn tree and the stone at the bottom of the lane, which stays empty. Each visit she's a
  little older and holds on a little harder. The first winter breaks the ritual (Tollard is too far),
  and Rook waits all winter.
- **Halden climbs.** Two victories on the page, both bought with other men: the Iron Company watches the
  first; the second (the Drover) costs them Tam. In between he visits his devout bride at the hospice.
- **The hunger.** Drake hearts are nothing now, and she is Radiant with nothing to feed it. Old drakes
  are crumbs. The Drover's heart is the first real meal since the Wyrmheart woke.
- **The torn channels** bleed into the first months, and a Dawn Sister notices.
- **Her figure, and the binding (Bennet, 2026-11-12).** Between 15 and 17 she fills out: a little more
  womanly, never voluptuous. Slightly fuller in the chest, a hint more curve at the hip and waist, a
  softer jaw. At 15 (ch 15–19) the half-helm, a loose jerkin and the cropped hair are enough. By the
  first winter they aren't, and from year 2 she **binds her chest** flat with a long strip of linen
  under her shirt, every morning before the company wakes. It complicates the disguise in ways the art
  can show:
  - **The ritual.** Binding before dawn, alone, back to the camera, the way Isolde braided her: a daily
    thing done without speaking. A tight shot of the linen being pulled and tucked, the same frame each
    time.
  - **It costs her in a fight.** Bound ribs don't take a full breath; she runs out of wind before a
    Tempered body should, and has to hide that too.
  - **Washing.** She can't bathe or strip with the company, and she can't let the linen be seen drying.
    She washes at night, downstream, alone.
  - **How Dagny knows (ch 19 or 21).** Dagny walks down to the river at the wrong moment and sees her
    rebinding. Dagny turns her back, waits, and says it out loud at the fire the next night: "Ash is a
    girl, and if anybody's got something to say about it, they can say it to my axe." She's the first to
    say it and the first to decide she doesn't care. Gage already knew and said nothing.
  - **At the hospice it's the other way round.** In the novice's grey habit she's unbound and the gown fits a young
    woman. In ch 24 Halden looks at her properly for the first time, as a man looks at a bride. It
    lands differently now.
  - **Sister Agnet** (ch 16) sees the linen strips among her things and says nothing, like the blood.
  - **Comic:** her Ash looks from year 2 need sheets that show a slightly fuller figure bound flat
    under the shirt and jerkin; her novice and dress looks show it unbound. Never sexualised: the camera
    treats the binding as armour, not skin.
  - **She's 15–17 all arc, so nothing here frames her body (Bennet, 2026-11-16).** No nudity, no
    undress, no camera on her figure; the age line is 18 (`concept.md`, "Wren as a woman"). The ch 17
    beech-wood change stays in her shift; the binding ritual (ch 21 on) is drawn in a shift or shirt, on
    the hands and the linen.

## The money plants (Bennet, 2026-11-12: "add the plants for solving the finances")

Arc 3 has her fix Ashgrove's money with future knowledge: a silver claim, war grain contracts, and the
mana spring under the family's worthless marsh, set up through Quill and Maribel, paying out after
she's gone. Arc 2 answers the reader's question (why not sooner?) and lays the stake.

| # | Plant | Chapter | What it sets up |
|---|---|---|---|
| M1 | **Why she couldn't before.** Cassian was a sellsword, not a merchant: what he knows of money is what soldiers know. Which army starved, which quartermaster sold its grain, what the men were paid in. A child with no name and no purse can't trade on any of it. One line of narration, when the war starts to look like the one she remembers | 17 | That the knowledge is a soldier's, and comes back to her inside the war |
| M2 | **The marsh hums.** The night she leaves, riding past Ashgrove's low marsh (the land Edric can't drain, sell or farm), the ground under the grey hums against her (the prose rides the grey; the bay is the company's, ch 18), the way nothing has since she broke through. She doesn't know what it is yet. No narration explains it | 15 | The mana spring (arc 3). It's her Radiant sense that finds it, not memory |
| M3 | **The hungry winter.** In camp she watches a Crown quartermaster sign for grain at a price she remembers as a joke, and remembers the second winter of the old war, when that grain wasn't there and the company ate its horses. Soldier's comparison ("quartermasters stealing grain"), not a lecture | 18 | The grain contracts | (planted ch 18)
| M4 | **The stake.** She takes her Ash wages and the last of the scale money to Quill, and tells him to buy forward grain from the hill farms the fire didn't reach, at today's price, and a dead silver claim in the Ironhills called **Lowrie's Rake**, which a ruined prospector is selling for the price of a mule. "You're mad, little miss." He does it anyway. Quill's ledger gets a new page | 19 | The silver strike and the grain (arc 3). Quill becomes the keeper of the money |
| M5 | **Maribel's letters count the debt.** The burned fields, the levy's horses and harness, the billeting the Crown hasn't paid for, Father up at night with the accounts again. The debts climbing on the page, in her sister's hand, through the Church post | 18, 22, 27 | Arc 3's doubled debts and the Voss sale. Also: Wren can't answer any of it honestly | (planted ch 18)
| M6 | **The price moves.** By the second autumn, grain is dear and rising. Quill sends word through the Fenns' quarter-money that the farms are holding what she bought; for the first time he doesn't call her mad | 27 | The grain pays out in the hungry winter (arc 3), and Quill now believes her |
| M7 | **Lowrie's Rake is near Voss's mines** *(idea)*. Voss's people have been trying to buy it | 19 (one line) | Arc 3: Voss wants the claim; one more reason he wants Ashgrove |

Edric never hears of any of it, and Maribel only joins in arc 3. Wren uses no name: the grain and the
claim are in Quill's.

## Ages and dates

| When | Wren | Rook | Chapters |
|---|---|---|---|
| Summer after the Ashfall (year 1 of the war) | 15 | 4 | 15 |
| Autumn, year 1 | 15 | 4 | 16–19 |
| First winter, Tollard | 15–16 | 4–5 | 20 |
| Spring–summer, year 2 | 16 | 5 | 21–24 (the gate's anniversary in 22) |
| Autumn, year 2 | 16 | 5 | 25–27 |
| Midwinter, year 2, at Ashgrove | 16 | 5 | 28, leave |
| Spring, year 3 | 17 | 6 | 29, the first breath (the day of the Kindling Rite she doesn't go to) |

Wren and Rook stay 11 years apart. Nobody from Cassian's life remembers him: Gage, Dagny, Tam, the
twins, Odo and the Vales are meeting her for the first time.

## Chapters

### 15. The Novice
*(Prose signed off by Bennet 2026-11-15; part 15 script built the same day, 99 panels.)*
Late summer, a few weeks after the burying. The war is real now: the King's Road full of soldiers, the
Crown's call for levies. Noble daughters are sent away from the front, and the house can't afford to keep
a Ninth Grade one safe. Wren proposes novice service with the Dawn Sisters' field hospitals: pious, paid (the Dawn's call, read
at Dawnday, asks for ladies particularly — her source on the page), and Halden's own letter has already put
the wedding after the war. Maribel's horror ("you'll shave your head", ch 8) is funny and sad, and Wren
corrects it: no shaving, short for under the coif. Isolde fights it with forms, then says the true thing: she has nearly lost Wren twice. The mask comes
off in front of both daughters. She loses the argument anyway. Edric accepts, because it costs nothing;
Halden's letter agrees (a devout bride looks well on him). Edric sends the levy under Petch and stays to
supply the army. Maribel wants to come; she looks at their mother and stays. The night Wren leaves: the
cap, breeches and sword from the tack room and the nursery board; riding past the marsh, the hum (M2).
Before she goes, she tells Maribel about the child at Cobb's Ford (see "Maribel and Rook"). Maribel at
the window: "Come home." (a deliberate variation on "Come back", Bennet 2026-11-15)

| # | Scene | What changes | What it adds | Lost if cut |
|---|---|---|---|---|
| 1 | **The levy.** A Crown rider reads the call at the gate; the yard full of farm men; Edric names Petch to lead them and says he'll stay to supply the army. The levy marches east (Jem Hatch at the back with the rusty halberd) | The war comes to the house; Edric chooses paper over the field | Petch's men on the page, so the ford (ch 18) has faces; the burned country, a few weeks on | The Ashgrove dead at the ford are strangers |
| 2 | **Halden's letter**, therefore the problem: his own letter puts the wedding after the war, and asks that his bride be kept "safe and suitable" off a road full of soldiers. Edric can't afford either. Wren proposes the Dawn Sisters, citing the Dawnday call (planted in scene 1's road section: fed, clothed, paid; ladies asked for particularly): "I could be of use." The narration lays the columns; **Edric** does the sums out loud, to the steward: "There's the wage. Such as it is. And a mouth fewer on the stores till spring" (`wartime-logistics.md`, Bennet 2026-11-13). Maribel: "You'll shave your head" (the ch 8 echo); Wren corrects her: they don't shave, short for under the coif, "It's done." Isolde fights it with forms and loses | Wren gets her cover | The cover's logic on the page; the joke that's sad | No reason for the hospice |
| 3 | **That night, Isolde comes to their room**, therefore: she asks Wren not to go and says the true thing, nearly lost you twice. Wren says she's going. Maribel says she'll go too; Isolde turns to her and can't speak; Maribel looks at her and says somebody has to stay. Isolde goes. In the dark Wren tells Maribel about the child at Cobb's Ford: "I don't want to know." / "You don't have to. Just go." | Isolde unmasks in private and loses; Maribel chooses to stay; Maribel gets the one secret | The arc's Maribel–Rook thread; the mother–eldest bond | The thread with no start; Isolde's turn missing |
| 4 | **Leaving**, therefore: before dawn twelve days later, the cap, breeches and sword into the bottom of her box, and Captain. Edric at the door: "Take the grey." Maribel at the window: "Come home." Past the marsh, the ground hums (M2) | She goes; the arc's money plant laid | The hidden clothes paid; "Come back." | M2; the window |

**Timeline.** Day 1, four weeks after the burying (late summer, year 1): the call in the morning, the
letter at dinner, Isolde at night. Day 6: the levy marches. Day 2–10: Edric writes to Halden and to the
hospice. Day 10: both answers (Halden agrees; Mother Hild will take a baron's daughter). Day 12, before
dawn: Wren leaves with Hob and the cart. **Who knows what:** Wren knows from the old life that the Dawn
Sisters' hospital follows the army, and that companies winter in the south; Gage told her where to find
him (ch 13); the Crown's call says it is hiring companies. Maribel knows there's a child and where, not
why. Isolde and Edric know only the hospice.

### 16. Mother Hild
*(Prose signed off by Bennet 2026-11-15; part 16 script built the same day, 97 panels.)*
The hospice, a hospital in tents and a requisitioned tithe barn behind the army in the Eastmarch. Wren on
the wards: real work, real dying. Her torn channels still bleed; **Sister Agnet** (placeholder), a tired
older nursing sister, notices blood on her pillow and doses her for a lung fever she hasn't got, and asks
nothing. Wren smells lilies in the stock Mother Hild keeps locked (the ch 2 plant), and catches her at
night selling dawnmilk and stolen elixirs to a buyer. She doesn't punish her; she uses her. Hild signs her
duty rolls, forwards her letters, swears she's on the wards. The first small corruption Wren chooses to
keep.

| # | Scene | What changes | What it adds | Lost if cut |
|---|---|---|---|---|
| 1 | **Brindle.** Hild takes in Halden's betrothed (a useful name); "You've saved us the shears." The grey goes into the Sisters' lines; Hob goes home. A burned knight screams; Hild unlocks the stillroom for dawnmilk, and Wren smells lilies | Wren is in; she has a reason to watch the stillroom | The lilies (ch 2) paid without a word of explanation | Nothing leads her to the sale |
| 2 | **The wards**, a week of them: a levy boy dies of a drake burn with her holding his hand; she's too good at it and hides it. Blood on her pillow; Sister Agnet doses her for a lung fever she hasn't got and asks nothing | Agnet becomes a silent ally; the torn channels on the page | Real dying; the cost of the cover is real work | The hospice reads as a costume |
| 3 | **Brother Odo** at the barn door for lint and lamp oil, "for the Iron Company, at Fallow Mill". She watches him from behind the curtain | She learns where the company is | Odo alive; the source for ch 17 | Ch 17 has no source |
| 4 | **The sale**, therefore: she listens for the stillroom at night. Hild sells dawnmilk and elixir flasks to a man with a red lantern on his sleeve. Wren waits for him to go, then names every flask and the price. Terms: her rolls signed, her letters forwarded, the wards supplied first, "I'll count it." Hild takes her for a girl with a lover in the army and Wren lets her | The cover is made; the first corruption she keeps | Hild as arc 9's witness; the Red Lantern plant | The cover has no mechanism |

**Timeline.** Day 1 (the evening of ch 15's day 12): arrival. Days 2–14: the wards; the blood from day 4,
Agnet's syrup day 6. Day 11: Odo. Day 16, night: the sale. **Who knows what:** Hild knows Wren goes
somewhere and thinks it's a man; she knows nothing of Ash. Agnet knows the blood and nothing else.

### 17. Ash
*(Prose signed off by Bennet 2026-11-16, when he asked for the part script; part 17 script built the same day, 102 panels.)*
She rides to the Iron Company, now hired for the Eastmarch campaign, with Gage's "you know where to find
us." Gage takes on the lad from the bridge. The company in full, on the page for the first time: Dagny,
Old Tam and his pot, the Hessel twins, Brother Odo. She knows their stories before they tell them and has
to laugh as if she's never heard them. Fights at Tempered so nobody asks. At night by Tam's fire, the
applewood, and nothing comes out of it (first blank). M1: the war she remembers.

| # | Scene | What changes | What it adds | Lost if cut |
|---|---|---|---|---|
| 1 | **The dead men's pile.** At dawn she takes a dented half-helm and a jerkin from the kit of the hospice dead, changes in the beech wood, and rides to Fallow Mill | Ash has a look; the cover's cost (a dead boy's jerkin) | The Ash costume, sourced | Where the helm came from |
| 2 | **Gage takes on the lad.** "Ash." No questions. The company in full: Dagny, Tam and his pot, the Hessel twins, Odo. She knows their stories and laughs on cue. Dagny wants to see what the lad's got: a short bout, Ash holding herself to Tempered against someone whose every tell she knows | She's in the company; Dagny likes him | The company on the page; the bout as character, not proof | The company arrives unintroduced |
| 3 | **The forage road**, therefore: her first contract work, escorting the army's forage carts through the burned country. A drake pack at a burned farm; Ash saves Corin Hessel at Tempered and nothing more; the torn channels open mid-fight and she swallows it | The twins owe the lad; the company accepts Ash | Action (beat sheet needed); the cost of holding back | Ash never earns a place |
| 4 | **Tam's fire.** Tam's song with the words wrong; stories she knows. No bowman (Pell is thirteen, in Varn, with a name she never knew). The applewood: nothing comes out. M1: what a sellsword knows about money, and why it was no use to a child | First blank carving; M1 | Quiet after the fight | M1; the blank |

**Timeline.** Day 1 (a week after ch 16's sale, early autumn): the helm, Fallow by mid-morning, the bout.
Days 2–3: the forage road; the fight on day 3. Day 3 night: the fire. She's back at Brindle on day 5 to
be seen. **Who knows what:** Gage knows Ash is the lad from the bridge. Nobody knows anything else.

### 18. The Ford
Halden's first victory. He sends a smaller company to force a ford against a drake pack and holds his own
men back; the Iron Company, on the flank, watches them die and is sent in to finish it. Ash holds herself to
Tempered and still saves men. Halden takes the ford and the credit; the dead company's name is never
said in his dispatch. Petch's Ashgrove levy is in the line: Wren sees the Ashgrove men and has to keep her
helm down. Gage knows by now that Ash is a girl, and says nothing. M3: the quartermaster and the grain.
Maribel's letter: Father read the names at the chapel door (M5).
*(Prose signed off by Bennet 2026-11-16, when he asked for the part script; part 18 script built the same day, 100 panels. One prose fix: the drakes spit burning tar across the water, not fire, as in ch 5.)*

| # | Scene | What changes | What it adds | Lost if cut |
|---|---|---|---|---|
| 1 | **The camp at Ketter's Ford.** The army gathers on the Corran; the drakes hold the burned willows on the far bank. The Ashgrove levy is in the line: Petch, Ned Coster, Will Carrow. Helm down. The company bathes in the river; Gage sends Ash to watch the horses before anyone can tease, without looking at her: she knows he knows. The quartermaster signs for grain (M3) | Gage knows, and she knows he knows; the stakes have faces | M3; the Ashgrove men | The ford's dead are strangers; M3 |
| 2 | **The ford**, therefore: Halden sends the Black Wethers in alone and holds his own Radiants on the rise. The Iron Company watches them die. The levy is sent in after them and caught midstream; then the company. Ash at Tempered: drags Ned Coster out from under a drake by the collar (Wat Fenner's river, ch 8), and her old arming sword snaps | Halden's first victory; Ash saves an Ashgrove man; she needs a sword | Action (map, beat sheet) | The arc's first proof of Halden's method |
| 3 | **The dispatch**, therefore: Halden rides down onto a clear bank; the herald reads his dispatch to the army that night; the Black Wethers aren't in it. Gage listens and puts his pipe away | Halden takes the credit; Wren takes the measure | Sets the Drover's forlorn hope | Halden's crime unseen |
| 4 | **Maribel's letter** at Brindle a week later: Father read the names at the chapel door, Will Carrow and Jem Hatch; the levy's horses and harness, billets unpaid (M5); Wren's novice wage the one silver line in a book of paper (`wartime-logistics.md`). Wren writes back about the wards | The cover costs her a lie to Maribel | M5; Edric's paper war | M5; the cost of the cover |

**Timeline.** Day 1 (a month after ch 17, mid-autumn): camp. Day 2, dawn: the ford; the dispatch that night.
Day 3: Wren back at Brindle with the wounded. Day 6: Edric reads the names (a Dawnday). Day 9: the letter
reaches her. **Who knows what:** Gage knows Ash is a girl (since about the second week). Petch has not
seen her face. Ned Coster never knew who pulled him out.

### 19. Until I Come Back
Autumn leave: the first visit to Rook since the gate. Rook on the gate, the stone empty, Wren's hands empty
again, except for Captain: "You can have him until I come back." Then to Quill (M4, M7): the wages, the grain, Lowrie's Rake, "You're mad, little miss." The ghost of
the east road has followed her into the war; Quill has heard it. (Dagny finding her rebinding at the
river could sit here or in 21, once the binding has started; see "Her figure, and the binding".)
**Draft: Dagny at the river goes to ch 23**, the night before Tam's fire, so her line is said at Tam's fire.

| # | Scene | What changes | What it adds | Lost if cut |
|---|---|---|---|---|
| 1 | **Leave, and the gate.** The campaign closes for the year; the companies go south. Rook on the gate, the stone empty. Wren tells her she'll be away until spring; "Are you coming back?" She gives her Captain: "You can have him until I come back." She tells Marta a lady may come on her rounds, and to let her in | Rook has a pledge; the winter's waiting is set up | Captain paid; Maribel's winter visits sourced | Captain unpaid; the winter has no weight |
| 2 | **Quill**, therefore: she has to pay the Fenns through the winter, so she goes to Wendle with her wages and the last scale money. She pays the quarter twice, then the rest: forward grain from the unburned hill farms and Lowrie's Rake for the price of a mule. "You're mad, little miss." An Ironhills factor was sniffing at the Rake too (M7). Quill has heard of the ghost: it's gone for a soldier. Nib on the counter | The stake is laid; Quill keeps the money | M4, M7; Nib; the ghost | The arc 3 rescue has no stake |
| 3 | **The march to Tollard** *(moved from ch 20, 2026-11-17)*. "Tollard. I knew the name" at the orders (she bought the Vales' contract there herself, ch 12). Six days south, the snow a grey wall behind them every afternoon; the green south; the toll-house like a tooth; the barns and the chapel a quarter of an hour apart. Gage: Sim Duckett wants his spare back; get yourself measured for a proper one at the smithy by the bridge, "an old man and his girl" | She has to walk into her family's forge | The march as wide silent panels; Sim planted | No reason to meet them |
| 4 | **The board**, therefore: VALE over the smithy door, the A too big. She stops in the road and can't go on. **Chapter ends here** | The cliffhanger | Mirror of ch 3 | Ch 20 opens cold |

**Timeline.** Day 1 (late autumn): the company paid off at Wendle for the season, two days' leave. Day 1:
Cobb's Ford. Day 2: Wendle. Day 4: the company marches south (six days). Day 10: Tollard. Day 11: Gage's
order and the board. **Who knows what:** Wren knows the hungry winter and the Rake strike from the old life
(soldier's knowledge, M1/M3). Quill knows only that she's "mad". Wren has known the Vales are at Tollard
since she bought the contract (ch 12); the orders tell her the company is going there.

### 20. Tollard
First winter. The company goes south into winter quarters at Tollard, and the hospice winters with the
army, so the cover holds. The Vale forge: the smith alive and grumbling, his wife alive, and Brenna at the
anvil, unmarried, a daughter doing a son's work. Ash needs a real sword; Brenna forges it, a plain
soldier's longsword like the one Cassian forged at 19, without knowing whose it is (`brenna_sword`, first
prop sheet). The miller she'll never meet. Wren's first anonymous letter to her, at midwinter, and it isn't
late. Too far to ride to Rook: the ritual breaks, and Wren counts the weeks.

| # | Scene | What changes | What it adds | Lost if cut |
|---|---|---|---|---|
| 1 | *(moved to ch 19 as scenes 3–4, 2026-11-17; ch 20 opens on her mother with the bucket, "Want something, love?")* | | | |
| 2 | **The forge**, therefore: the smith grumbling, the mother on the bench, Brenna at the anvil. Wren orders the sword and answers Brenna's questions the way Cassian would; "You talk like my father." The mother teases Brenna about lads; there's no time for lads. Wren thinks of the miller two valleys over, once, and says nothing | Brenna takes the work; Wren knows what saving them cost | The miller she'll never meet | The cost of ch 12 never felt |
| 2b | **Two lives in one town** *(new, 2026-11-17)*: Hild, "There are no outlying stations in a town, child." Matins to noon on the chapel-hall ward; the woodshed at the noon bell; afternoons the forge, nights the barn. Week 2: the winter fever brings **Sim Duckett** to the end cot; Wren nurses him in her habit; "You've a look of a lad we've got." Agnet: "They all see somebody, in the fever." Back in the barn he shakes it off | The cover tested from the company's side; Wren learns how near a quarter of an hour is | The clock of the double life; Sim set up for ch 27 | The winter's double life unexplained; Sim's death lands on a stranger |
| 3 | **The forging**, over weeks: Ash works the bellows; her hands know the forge, and she has to be clumsier. The weeks counted on the barn beam; snow on the road north; the ritual broken | The sword exists; Rook waits | `brenna_sword` built on the page | The sword arrives from nowhere |
| 4 | **Midwinter**, therefore: she writes Brenna a letter she can't sign and sends it to arrive on the day. When she collects the sword, it's pinned over the bellows: "Somebody's sweet on me and too shy to say. Or mad." The sword in her hand; Sim's spare given back | The first letter, on time | The anonymous letters ritual | Brenna's letters unpaid |
| 5 | **The binding** *(moved from ch 21, 2026-11-17)*: the morning they march north, in the last stall of the long barn; she turned sixteen in the straw; the linen from the hospice stores, three times round | The disguise gets a daily cost | The ritual frame, to repeat | The binding has no start |

**Timeline.** Day 1 at Tollard (the day after the board): the forge. Week 2: Sim's fever (four days). Weeks
3–4: the forging. Midwinter: the letter. The new year: the sword. Last week of winter: her sixteenth birthday.
The thaw: the binding, the march north. **Who knows what:** the Vales know a lad called Ash who pays in silver
and talks like the smith. Nobody knows the letter's writer. Sim half-saw Ash in a novice's coif and put it down
to the fever; Agnet said so first.

### 21. The Gate in Spring
Year 2. Back to the Eastmarch; the second campaign. The first visit to Rook after the winter: Rook waited
all winter and won't come down off the gate at first. Her wound (being left behind) on the page. Wren
brings nothing again. The binding begins (she's filled out over the winter), and with it Dagny at the
river, if it isn't in 19. The old drakes: a drake contract for the company, and the first old drake's heart is
crumbs; the hunger has nothing to eat. **Maribel sees the soldier (Bennet, 2026-11-12).**
Maribel is at the farm on her monthly round when Wren rides up the lane, and sees her sister in breeches
and a cap with a sword: the hospice is a cover. No anger on either side. Rook has Captain and runs to "the
lady" first; Rook says the lady cried when she saw him. Maribel looks at the breeches and the sword a long
time. "I don't want to know." Then: "Come home at midwinter." She keeps it, and she still never asks what
the soldier does. From here the sisters grow closer, and work as partners: Wren's weapons are on the
battlefield, Maribel's in the courts (it's why the money rescue in arc 3 is theirs together).

| # | Scene | What changes | What it adds | Lost if cut |
|---|---|---|---|---|
| 1 | *(moved to the end of ch 20, 2026-11-17; ch 21 opens on the march north)* | | | |
| 2 | **The old drake**, therefore: the hill farms pay the company to clear the drakes that wintered in the burned country. An old drake leads a pack out of a quarry; the bound ribs cost her breath for the first time; she makes the kill at Tempered in the confusion and takes the heart at night: crumbs. The hunger | She learns what the binding costs in a fight; the hunger has nothing to eat | Action (map, beat sheet) | The hunger never on the page |
| 3 | **The gate**, therefore: Cobb's Ford is two hours from the contract, so she takes her first day. Rook on the gate won't come down. Maribel comes out of the farmhouse with Marta: she's on her round, with Hob at the horses. Rook climbs down and runs to the lady, with Captain | Maribel sees the soldier; Rook's wound shows | The thread's turn | The sisters' partnership has no start |
| 4 | **Behind the barn.** Maribel looks at the breeches and the sword a long time. "I don't want to know." Then: "Come home at midwinter." Rook comes to Wren last, and tells her the lady cried when she saw Captain. "Are you coming back?" / "Yes." | The sisters become partners; Rook forgives a little | "Come home at midwinter" (ch 28) | Ch 28 has no promise to keep |

**Timeline.** Spring, year 2: day 1 the march north from Tollard (7 days to the hills). Days 8–10: the
quarry. Day 11: Cobb's Ford. **Who knows what:** Maribel has visited monthly since late autumn, sent by
Wren's secret; she knows the child is the soldier's, and now that Wren is the soldier. Hob has always
known. Rook knows "the lady" as a lady.

*(Prose signed off by Bennet 2026-11-18, when he asked for the part script; part 21 script built the same day, 102 panels.)*

### 22. Who's That
High summer, a year from the gate. The tears. Something finally comes out of the applewood: a little
knight, hilt at his lips. She brings it up the lane to Rook, who puts it on the gate bar by the fox and the
hare, and asks "Who's that?" Wren can't answer, and it comes out of her, in front of the one person she can
never explain it to. Rook takes her sleeve and keeps it. No narration points back to "You will." Maribel's
letter that week (M5): Mags still sets out a cup; the debts.

**Draft order:** the letter comes first, so it causes the carving.

| # | Scene | What changes | What it adds | Lost if cut |
|---|---|---|---|---|
| 1 | **Maribel's letter**, the day before the anniversary, in the novices' tent (the hospice is with the army near Millbeck that summer; the prose never says Brindle): Mags still sets out his cup on Dawndays; the billets still unpaid, Father up with the accounts (M5). Wren writes back about the wards | The day can't be ignored | M5 | The carving has no trigger |
| 2 | **The parapet**, therefore: the company is camped at Millbeck, guarding the road. She sits on the bridge parapet all night with the applewood. Gage sits beside her a while and doesn't ask. By first light it's a little knight with his hilt at his lips | The carving comes out of her | The Millbeck parapet thread; Gage waiting | No knight |
| 3 | **The gate.** She brings it up the lane. Rook puts it on the bar by the fox and the hare. "Who's that?" Wren can't answer, and it comes out of her, silently, in front of the one person she can't explain it to. Rook takes her sleeve and keeps it | The tears for Rusk are paid | The arc's quiet peak before Tam | The Rusk thread never closes |
| 4 | **Hild at the stillroom door** *(new, 2026-11-17)*: Wren comes in after dark with her face still swollen. Hild doesn't ask; she straightens Wren's coif, "There'll be another one, child," and puts her down for the night ward. She has decided the squire left her | Hild's lover story hardens (ch 16), and Hild is kind | Hild human before ch 27's cost; the source of "the other one" (ch 24) | Ch 24's line rests on ch 16 alone |

**Timeline.** High summer, year 2. Day 1: the letter in the novices' tent. Night 1: the parapet. Day 2: Cobb's Ford
(an hour and a half from Millbeck); after dark, the hospice and Hild; the letter to Maribel. **Who knows what:** Rook knows nothing of Rusk except the empty stone.

### 23. Tam's Fire
Light before dark (comic rule 7). Tam's warmest chapter: a long night in camp, Tam's songs with the words
wrong (the rhyme with Rusk's singing is never pointed at), the twins' insults, Odo's prayers, Dagny. Tam
teaches Ash to cook something; she already knows it, from him, and has to pretend not to. The rumour from
the east: the drakes are moving together, in hundreds, herded. The soldiers call what's herding them the
Drover.

| # | Scene | What changes | What it adds | Lost if cut |
|---|---|---|---|---|
| 1 | **The river.** She washes downstream at night, alone. Dagny comes down at the wrong moment and sees her rebinding. Dagny turns her back, waits, and goes. Not a word | Dagny knows | The washing cost, on the page | Dagny's line has no cause |
| 2 | **Tam's lesson**, the next day: Tam teaches the lad his hedge stew; she knows it, from him, and has to get it wrong on purpose. His songs, his story of the stew's name | Tam on the page at his warmest | Light before dark | Tam's death lands on a stranger |
| 3 | **Tam's fire**, therefore, that night: the twins' insults, Odo's grace, Tam's song with the words wrong. One of the new men calls across the fire, "Off downstream again, Ash? ... Shy as a nun"; some laugh, a few look (the secret is leaking; added 2026-11-24). Dagny stands up: "Ash is a girl, and if anybody's got something to say about it, they can say it to my axe." Silence. Tam ladles her a second helping. The twins argue who knew first. Gage lights nothing, says nothing. Wren says nothing, and nobody makes her. As the fire dies, Wren: "That wasn't yours to tell." Dagny: "It was going round. Now it's going round my way." Then: "You'll keep the linen on out there" (the vanguard, the herald, the camp followers); she binds for the road, not the company (added 2026-11-23, echoed ch 24, 27, 30) | The company decides it doesn't care | The ritual of the fire, before it breaks | The company's choice |
| 4 | **The rider from the east**, at the end of the same fire: the drakes are moving together, hundreds, herded. The soldiers have a name for it: the Drover | The arc's dragon arrives | The dark after the light | No threat set |

**Timeline.** Late summer, year 2, two weeks after ch 22. Night 1: the river. Day 2: the lesson. Night 2:
the fire and the rider. **Who knows what:** after the fire, the whole company knows Ash is a girl, and Dagny tells her to keep binding for the wider army.
Nobody knows anything else. Gage has known since autumn of year 1.

### 24. The Bride
Halden visits the hospice to see his betrothed. Hild has a day's warning; Wren rides back through the
night with drake blood under her nails and is on the ward in her novice's habit when he walks in. He is
charming, devout for the Sisters, warm to her, and she knows what his dispatch left out at the ford. He
mentions, kindly, that a mercenary company will have the honour of leading the attack on the Drover.
She smiles and thanks him (the third curtsy or whichever form fits, unexplained).
**Draft:** the Sixth (a knight of the King's household), the one she gave him in Solmere (ch 8).

| # | Scene | What changes | What it adds | Lost if cut |
|---|---|---|---|---|
| 1 | **The warning.** A hospice carter brings Hild's token to the camp at dusk: he's coming tomorrow. Wren waits for the second watch to change (a lad leading a horse out is sentry business) and rides what is left of the night, with drake blood under her nails, washes at the Brindle trough, unbinds, and puts on the grey. Sister Agnet sees the linen strips in her bundle and says nothing | The cover tested | Agnet and the linen (outline) | The cover is never under strain |
| 2 | **Halden on the wards.** Charming, devout for the Sisters; he kneels by a dying man. He looks at her properly for the first time, as a man looks at a bride. He mentions, kindly ("the way you tell a glass": vanity, not trust), that the Iron Company will have the honour of leading the attack on the Drover. She smiles and gives him the Sixth | Wren knows the company's fate before Gage does | Halden's charm with the ford behind it | Ch 25's order is a surprise, not a dread |
| 3 | **Hild at the gate**, after: "Your knight's very handsome. I'd not keep the other one waiting long." Wren rides back to the company with what she knows | She chooses not to tell Gage yet | Hild's mistaken logic | The ride back carries the dread |

**Timeline.** Late summer, year 2, a week after ch 23. Night 1: after the second watch changes, the ride (four to five hours, arriving an hour after dawn). Day 2: Halden from
mid-morning to noon. Day 2 evening: back at camp. **Who knows what:** Halden knows his betrothed is a
novice on the wards. Hild thinks there's a lover. Wren knows the company is the forlorn hope; nobody in
the company knows yet.

### 25. The Forlorn Hope
The army closes on the Drover's valley. Halden's plan: the companies go in first to break the herd and
draw the dragon down; his own Radiants follow when it's spent. Gage reads the order and knows what it is,
and takes it anyway: it's the contract. The night before: Ash and Gage, and he waits for her to tell him,
and she doesn't. The company's last whole night (a quiet panel before the hit).

| # | Scene | What changes | What it adds | Lost if cut |
|---|---|---|---|---|
| 1 | **Scarrow.** The army comes over the ridge above the valley: the herd below like cattle in a fold, hundreds, and something lying among them that lifts its head. Its call, felt in the chest (the call that drew the drakes off at the bridge, ch 13) | The dragon seen | The battle map (valley mouth, burned beck, ridge) | The battle has no ground |
| 2 | **The order.** Gage reads it aloud at the wagons: the companies go in first to break the herd and draw the dragon down; the Radiants follow "when it's spent". He knows what it is. "It's the contract." Dagny swears; the twins bet; Tam goes to see about the pot | The company takes the forlorn hope | Gage's code | No choice made |
| 3 | **What she can't do.** Wren weighs it, on the ridge at night, looking down at the dragon: tell Gage (what?), go alone (into hundreds), refuse (desertion, the noose, and the company goes anyway). She chooses the smoke: when the herd breaks, she'll go for the dragon where nobody can see | Her plan | The cost counted, the soldier's way | Ch 26's choice unprepared |
| 4 | **The last fire.** Quieter. Tam's song. Then Ash and Gage on watch: he waits for her to tell him, and she doesn't. His unlit pipe: he'll light it the day he's paid off for good | The last whole night | The quiet panel before the hit | No held breath before ch 26 |
| 5 | **Dawn at the valley mouth** *(moved from ch 26, 2026-11-17)*: the mist; the wedge across the beck; Gage at the corner, Tam behind him with the spare spears and his ladle ("You'll break it"). The Drover calls; the herd stands; the charge felt through the boots; "Spears." **Chapter ends on "Then they came out of it."** | Positions fixed for the beat sheet | The quiet before, and the cliffhanger | The reshuffle can't be followed |

**Timeline.** Autumn, year 2, about three weeks after ch 24. Day 1: the ridge at noon; the order at dusk.
Night 1: the ridge, the fire, the watch. Day 2, dawn: the valley mouth, to the charge.

### 26. The Drover
The battle. The herd breaks on the company; the Drover comes down. The reshuffle: because Gage is alive,
the company stands differently than it would have, and Tam is where Gage would have stood. Tam dies, the
first name on her list she loses because she changed something. Ash, out of sight in the smoke, goes to
Radiant for the first time since the bridge and kills the Drover. A true dragon still nearly kills her. She
takes the heart where nobody can see. Halden's Radiants arrive on a dead dragon, and Halden stands on it.

**Draft, the reshuffle made concrete:** when Ash vanishes into the smoke, Gage leaves the corner of the
line to go after the lad, and Tam steps into the corner. The Drover's tail comes through there. So Tam
dies because Gage is alive *and* because she went; she sees it only afterwards.

| # | Scene | What changes | What it adds | Lost if cut |
|---|---|---|---|---|
| 1 | *(moved to the end of ch 25, 2026-11-17; ch 26 opens on "A grey wall.")* | | | |
| 2 | **The herd**, therefore (comic only: **Sim Duckett** seen in the line to the right of the corner, where the fire comes along it; Bennet, 2026-11-17): the line holds, breaks, holds. The Drover comes down out of its own smoke; fire along the beck; the line burning | The battle turns | Action | — |
| 3 | **The smoke.** Ash goes into it. Gage sees the lad go and leaves the corner to follow; Tam steps up into it | The reshuffle | The cost, set up on the page | Tam's death is random |
| 4 | **Radiant.** Out of sight, she opens the door for the first time since the bridge. The fight: the dragon nearly kills her; the binding won't let her breathe and she cuts it; the killing stroke. The heart, taken where nobody can see | First true dragon | Action peak | — |
| 5 | **The ring.** She comes back out of the smoke. The company isn't standing in a line any more: a ring, some kneeling. **Chapter ends here** (the rest moved to ch 27, 2026-11-17) | Tam's death held over the break | The cliffhanger | — |

**Timeline.** One day, autumn, year 2: the charge to the end of the fighting.

### 27. The Pot and the Ladle
Aftermath (the rule after a major peak). Tam buried; Odo prays over him; his pot and ladle (they go with
the Ninth in arc 3). The list: "Old Tam." The heart: the surge, her tells she can barely hold down, a night
alone by water until they fade (as in ch 5). Halden named the kingdom's champion; the Iron Company's name is
in no dispatch. Gage asks who taught her to fight like that; "A dead man," (revised 2026-11-20: "Somebody I owe"
stays ch 7's), then "You left the line." / "Yes, Captain." / "Don't do it twice." Odo at the stones
decides not to ask. The Crown's quartermaster claims the carcass; nothing for the five dead. M6: grain is dear, and Quill doesn't call her mad. Maribel's letter: Halden has written to Father;
the debts again (M5, sets arc 3).

| # | Scene | What changes | What it adds | Lost if cut |
|---|---|---|---|---|
| 0 | **The corner** *(moved from ch 26, 2026-11-17)*: "The Iron Company was standing in a ring." Tam at the corner, eyes open, ladle in his belt; Dagny: "He took the corner. When you went." Gage doesn't ask. Halden's Radiants ride down; Halden stands on the dragon; the Church man: "The heart's gone to ash... It happens, with the old ones," and Wren: "It doesn't happen" (revised 2026-11-20). Odo closes Tam's eyes; Wren keeps her helm down, not knowing her eyes' colour | Tam dies; Halden takes it | The beat, nearly silent; the arc 9 image laid | The arc's peak |
| 1 | **The water.** That night the heart rises; she gets away to the beck below the valley and sits in it until the tells fade (the ch 5 pool, mirrored) | The heart's surge; she nearly can't hide it | Mirror of ch 5 | Ch 28's volatility has no root |
| 2 | **Gage at first light**, therefore: he finds her coming back up. "Who taught you to fight like that?" / "A dead man." He nods once. "You left the line." / "Yes, Captain." / "Don't do it twice." | He's seen enough; he still doesn't ask, and keeps the rule | Rusk, unnamed; the line-exit rule enforced once | — |
| 3 | **Tam's burying.** Odo prays over him. The pot and the ladle: Gage gives them to Ash, "He said you could cook." The list: Old Tam | The first name she loses by changing something | The pot and ladle (arc 3) | The aftermath chapter |
| 4 | **Brindle**, therefore (she has to be seen): the herald cries Halden the kingdom's champion; the company's name is in no dispatch. Quill's bill for a girth she hasn't bought: grain dear and rising, the farms holding, and he doesn't call her mad (M6). (Maribel's letter moved to ch 28) | Halden named; the stake starts to pay | M5, M6 | Arc 3 unset |
| 5 | **The burns row** *(written 2026-11-17; Bennet, 2026-11-15)*, therefore (she's at the hospice): **Sim Duckett** is the fourth cot, burned at Scarrow. No white: "Mother gave them to the knights." The stillroom: rings in the dust on the bare shelf. Hild: "You said you'd count it, child. You haven't been here to count." Write to the Luminant, and he'll ask for the rolls. Wren sits with Sim through the night; he asks if she's his sister; "Yes." He dies before light, and never knew whose hand it was. **Chapter ends here.** Maribel's letter moves to ch 28 | Hild's bargain costs a man Wren knows; the debt is partly hers, and she can't pay it without losing the cover | Hild's cost; Sim (ch 19, 20) paid | Hild's bargain is free |

**Timeline.** Day 1 night: the water. Day 2 dawn: Gage; noon: the burying. Day 5: Brindle, the herald,
Quill's bill, the burns row; Sim dies before light on day 6. **Who knows what:** Gage has seen a kill nobody
else saw and doesn't ask. Halden's dispatch names only himself. Hild knows Wren can't report her without her
rolls being read; Wren knows it too.

### 28. Leave
Midwinter, year 2, the first time home since she left (Maribel's "Come home at midwinter", ch 21). The
hospice gives its novices leave; Wren comes home in her novice's habit, with the Drover's heart in her. It's the
first big surge since the bridge and she can barely hold it down: she sleeps badly, can't sit in silence,
her hands shake, and when Maribel touches her there's a snap of heat. **The arc's one outburst (Bennet,
2026-11-12: her power's volatility, at home, at Maribel).** Maribel notices, worries, won't let it go; Wren
cuts her down in the captain's voice, cold and exact, words only, and leaves the room. It's the first time
the shard's hunger shows at home: she's afraid of what's in her, and it lands on the one person who never
asks. Her eyes don't flare (that's held for the disowning, arc 3). The repair, that night, in their old
room: Maribel's cold feet on her shins (the arc 1 ritual), Wren's bad apology, Maribel answering back, and
staying. The whole house on the page: Isolde without her mask at the table; Edric with Halden's letters
(the new champion asks after his devout bride) and the accounts (M5); the empty practice yard and the
waster on the rack; Mags. Petch's levy isn't home yet.

| # | Scene | What changes | What it adds | Lost if cut |
|---|---|---|---|---|
| 0 | **The letter** *(moved from ch 27, 2026-11-17)*: a fortnight after Scarrow, Maribel's letter at the hospice: Halden has written to Father; the moneylender; Grandmother's silver; "Come home at midwinter. You said you would." Wren's reply: *I'm coming home.* | The promise is answered | M5; the bridge into leave | Ch 28 opens cold |
| 1 | **Home.** Hob brings her up the drive in her novice's habit through the snow. The house: Isolde at the door without her mask, for a moment; Edric with Halden's letter (the champion asks after his devout bride) and the accounts; Mags with the cup; the empty practice yard and the waster on the rack | She's home, and can't rest in it | The whole house on the page | No home to come back to |
| 2 | **Days of it**, therefore: she can't sleep, can't sit in silence, her hands shake at table; when Maribel touches her wrist there's a snap of heat. Maribel notices, worries, won't let it go | The pressure builds | Showing the burden | The outburst has no build |
| 3 | **The outburst.** In the old nursery, Maribel pushes once more. Wren cuts her down in the captain's voice, cold and exact, words only, and leaves the room. No eyes | The arc's one outburst | The shard's hunger at home | Arc 2's outburst |
| 4 | **The repair**, that night, in their old bed: Maribel's cold feet on her shins, Wren's bad apology, Maribel answering back, and staying | They're closer for it | The arc 1 ritual | — |

**Timeline.** Midwinter, year 2: five days' leave. Day 1: home. Days 2–4: the build. Day 4 evening: the
outburst; night: the repair. Day 5: she goes back. **Who knows what:** Maribel knows Wren is the soldier
(ch 21); still doesn't ask what the soldier does. Isolde and Edric know the hospice.

### 29. The First Breath
Spring, year 3. Rook is six. **She never goes to the stone (Bennet, 2026-11-12).** The Kindling Rite is
where the Church finds pale-eyed children: a dragon-touched child who comes to the stone grades Ninth and
is taken "into the Church's care", which is why the borderfolk hide those babies and villages gave theirs
to Merrow before six (Wren knows it from ch 6, 7 and 10). So Rook stays on the farm: never the chapel, the
market, or anywhere an acolyte might see her; to the lane she's Marta's niece. The morning the village
children go down the lane in their best clothes to the Rite, Rook watches them from the gate and asks why
she can't go. Wren takes her up the hill instead, with no stone and no priest, and teaches her the first
breath of the Ninefold Draw, the real one, not the Church's crippled seven (ch 3). Rook feels her mana move
for the first time, and it's fast, faster than anyone's (the dragon-touched gift; she's Channelled at 6,
`power-and-seal.md`). The ch 3 mirror: the stone couldn't see Wren, and Rook doesn't need it. Walking down,
Rook holds her hand the whole way. *(Revised 2026-11-20, Instinct edition:)* at the gate she doesn't ask
"Are you coming back?", for the first time; Wren understands "what every asking had cost her, by what the
not-asking cost her now", gives her terms ("Twenty days"), and Rook nods, "terms"; her hand on the little
knight's head; "She didn't wave. She held my eyes instead, the whole way down, and that was better." **The cost, laid for arc 3:** a
six-year-old on that farm with no Kindling on any register, after Merrow's fall has cut off the Church's
supply and set it looking.

| # | Scene | What changes | What it adds | Lost if cut |
|---|---|---|---|---|
| 1 | **The day asked for.** In camp, Wren asks Gage for a day in the first week of spring. "Take two." Marta, a month before, at the gate: the curate came round with the register asking after children of six; she told him she had none | The day is planned; the cost (no name on the register) is on the page | Source for why Rook stays home | Why Wren is there that morning |
| 2 | **The lane**, therefore: the village children go down in their best clothes. Rook watches from the gate and asks why she can't go. Wren can't tell her the true reason | Rook's question | The ch 3 Kindling, from the other side | No reason for the hill |
| 3 | **The hill.** No stone, no priest. The first breath of the Ninefold Draw, the real one. Rook's mana moves, fast, faster than anyone's | Rook is Awakened, and more | The arc's tender peak | — |
| 4 | **Walking down, and the gate.** Rook holds her hand the whole way. At the gate she doesn't ask. "Twenty days." / a nod: terms. She holds Wren's eyes the whole way down the lane (revised 2026-11-20) | Rook stops asking: the refrain closes in silence, and its cost is felt | The arc's last line | — |

**Timeline.** Spring, year 3. A month before: Marta and the curate (told to Wren at a visit). Day 1: the
Kindling morning. **Who knows what:** Marta knows why the eyes matter (borderfolk talk). Rook knows only
that she isn't allowed.

## Human factions: proposed additions (Bennet, 2026-11-23; DRAFT, not signed off)

The Compact of great houses and the human side of the war are settled in `world/factions-and-the-war.md`.
Light touch: only chapters 23–29 change, because chapters 15–22 already have part scripts. Each is
one or two lines of prose and a row in the scene list; none adds a chapter.

| Ch | Addition | What it does |
|---|---|---|
| 23 | At Tam's fire, Gage on why the grain is dear: a wagon train in a southern lord's livery refused the army's requisition on the road; "household stores". Ash recognises the very good boots of the ch 18 quartermaster on the wagon master | Names the quartermaster's side (a Tarrow factor) without a lecture |
| 24 | Halden mentions "friends in the south" and that the Marquess of Tarrow's house has been "most generous to the army" | First sight of the Compact; his courtship starts |
| 25 | Gage's order: the companies go in first because "the household companies hold the hill". On the northern shoulder a Tarrow banner watches and does not come down | Why the free companies bleed while lords' men stay out |
| 26 | After the Drover, a Tarrow herald counts the free-company survivors from the ridge and rides off | The Compact measures what is left |
| 27 | M6: Quill's note says who sells at eleven coppers: Tarrow's factor, the same very good boots | The price has a seller |
| 28 | **(written into ch 28 prose, 2026-11-23)** Edric has a Tarrow steward's letter offering to "relieve Ashgrove of the burden" of the King's Road depot and tolls. He refuses and does not tell Wren why | Plants Voss's foreclosure (arc 3): the depot is what they want |

**Ch 29 is unchanged.** Wren's Compact foresight (it formed in year 4 in the old life, two years earlier
here) needs no scene in arc 2; one line of narration in ch 23 or 27 is enough.

## Plants this arc pays, and plants it lays

**Pays:** the Dawn Sisters (ch 8); "Come back." (ch 5, 7, 13), varied to "Come home." (ch 15) and "Come home at midwinter" (ch 21); the hidden clothes and sword (ch 14); "Ash"
(ch 13); Gage waits for you to tell him (ch 13); the lilies (ch 2); "You will." (ch 14, paid ch 22);
the blank applewood (ch 14); the ch 3 list, Old Tam (ch 14); Brenna's sword (ch 3); the ghost of the east
road (ch 12); "Are you coming back?" (ch 12–22, closed by its absence in ch 29); the Kindling stone and the Ninefold Draw (ch 3).

**Lays:** the money plants M1–M7 (arc 3); Hild as a witness (arc 9); `brenna_sword` (the ribbon in arc 3);
Tam's pot and ladle (arc 3, 5); Rook's missing Kindling and Maribel's visits, the threads that lead to the Fenns' door (arc 3); Rook Channelled at 6 (the spear, arc 5); Halden's champion's name (arc 3's jilting);
Petch and the levy; Sister Agnet *(she could return)*; the knight carving on the Fenns' gate bar.

## Questions for Bennet

1. ~~Fourteen chapters?~~ Not fixed; what matters is 85–100 panels a chapter with planned action
   (see "Production"). Scene lists get reworked for length per chapter.
2. ~~Petch's levy~~: he comes home in arc 3 with fewer men (Bennet, 2026-11-12).
3. ~~The outburst~~: at Maribel, at home, from her power's volatility after the Drover's heart: its own
   chapter, 28 Leave (Bennet, 2026-11-12). Maribel learning of the cover at the farm in ch 21 is fine, with no
   anger: the sisters grow closer, partners from here, Wren's weapons on the battlefield and Maribel's in the
   courts.
4. ~~Lowrie's Rake by Voss's mines (M7)~~: kept (Bennet, 2026-11-12).
5. ~~Captain~~: Wren gives it to Rook (ch 19), and Maribel visits Rook over the winter (Bennet,
   2026-11-12). Maribel's visits are one of the threads that lead Wren's enemies to the Fenns' door in arc 3
   (with the missing Kindling), since the Kindling record is gone.
