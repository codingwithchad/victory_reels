# Architecture Decision: Where Rep Counting Happens

_2026-07-02. Context for "why on-device?" conversations. Related code:
`app/lib/services/exercise_tracker.dart` (shipped) and
`video-processor/pushup_counter/PoseModule.py` (original server prototype, kept)._

## The decision (short version)

**We count reps on the phone, in real time, using ML Kit pose detection — and we
treat the number as an *assisted count*, not a verdict.** The original plan was
server-side counting in the video processing service (MediaPipe/OpenCV,
`PoseModule.py`).

**On-device pros:** live count on screen while you rep — that's the fun, and it's
instant feedback if framing is wrong; zero server cost per video (pose estimation
would be our most expensive server workload by far); works on bad gym wifi;
camera frames never leave the phone.

**On-device cons:** low-end phones drop frames and undercount; accuracy varies by
device; live models run lighter than batch models.

**Server-side pros:** identical accuracy for every user regardless of phone; can
process every frame with a heavier model; can re-verify suspicious scores; can
re-run improved models on old videos.

**Server-side cons:** the count arrives *after* upload — the moment of delight
becomes a grading delay; compute cost scales with every video; users on slow
connections wait longest.

**Verdict:** on-device now; `PoseModule.py` stays as the seed of a future hybrid —
server re-counting for spot-verification and as a fallback path for weak phones.

## Accuracy: real-time vs processed video

On a mid-range or better phone with one well-framed person, live counting catches
the mid-90s% of clean pushup/squat reps. Batch processing wins when the phone is
slow (no dropped frames), lighting is poor, or we want a heavier model — call it
a few percent better, at real dollar cost. **Neither approach fixes the hard
cases**: a cat walking through frame, a second person, partial reps, weird camera
angles. Pose models lock onto the most prominent body and get confused by
occlusion — moving counting to the server does not solve the cat problem, it just
makes the wrong number arrive later.

## What will users actually feel?

- **Live counting is the product.** Watching the number tick up mid-set feels like
  a game. Waiting for a server verdict after upload feels like homework being graded.
- **Yes, people will melt down when it says 8 and they did 10.** Mitigation: the
  algorithm never has the final word. The count is labeled "Auto count", the user
  confirms or corrects it on the trim screen before submitting, and both numbers
  travel with the reel. Never silently overwrite the athlete's claim.
- **Human verification is the real anti-cheat**, not the model: the video *is* the
  proof. Coaches/judges review reels at 1x; peers in the challenge can call out
  garbage reps. The auto count just makes honest logging effortless and flags big
  discrepancies (claimed 30, detected 12) for a human look.

## Parked ideas (not solving today)

- **Pre-upload user input + verification chain** — user enters/confirms count →
  auto count as sanity check → coach verifies → peers can downvote. Fits the
  existing "judges have final say" model; mostly UI work.
- **Difficulty tiers** (L1 wall / L2 knees / L3 toes / L4 feet-elevated pushups):
  make the tier *challenge metadata the creator picks*, keep the same joint-angle
  counting, let humans judge form. Auto-*classifying* the variant is unreliable —
  don't promise it.
- **Front/side/back angles:** side view is by far the most reliable for
  elbow/knee angles; a framing guide overlay ("film from the side, whole body in
  frame") is cheaper and more effective than making the model omniscient.
- **Two people on screen:** out of scope. One athlete per reel is a product rule,
  not a model limitation to engineer around.

## Buy vs Build: commercial motion SDKs (evaluated 2026-07-02)

We looked at Sency (SMKit), Kemtai, QuickPose, and Asensei.

**What they sell:** production-grade movement analysis — smoothed rep counting,
real-time form feedback/scoring, large exercise libraries (Kemtai claims 2000+
exercises, 111 tracking points), rehab-grade range-of-motion data. Sency and
Asensei are enterprise/"book a demo" partnership models (customers like USA
Weightlifting, Tonal). Kemtai is healthcare/physio B2B. QuickPose is the
developer-friendly one — built on MediaPipe, on-device, iOS/Android/React
Native, startup-tier pricing.

**Why we're building, not buying (for now):**
1. **Counting is a feature; the product is the social loop** — challenges,
   group reels feed, human judging. None of these vendors sell that. Our moat
   is unaffected by whose pose model counts the reps.
2. **No first-class Flutter support anywhere.** We'd write platform-channel
   bridges for two native SDKs — comparable effort to tuning our own counters.
3. **Same foundation anyway.** QuickPose wraps MediaPipe; our ML Kit trackers
   sit on the same family of pose models. What vendors add — temporal
   smoothing, debouncing, per-exercise tuning — is incremental engineering we
   can do ourselves for 3 exercises, not research.
4. **Human verification is our accuracy backstop** (claimed vs auto count,
   coach override). Vendor-grade accuracy only becomes necessary when counting
   must be trusted *without* humans.
5. **Cost/lock-in before revenue:** per-app/per-MAU fees are a tax on every
   user of a free social app; enterprise licenses assume funded buyers.

**Triggers to re-evaluate (in order of likelihood):**
- Cohort feedback shows miscounting is an actual churn/frustration driver we
  can't tune away.
- Exercise library needs to grow fast (10+ movement types).
- Form feedback/scoring becomes a paid gym-owner feature worth licensing.
- Large/public challenges need trustworthy automated judging (human grading
  doesn't scale past small groups).

First call in that case: QuickPose (startup pricing, on-device, closest fit),
then Sency. Kemtai and Asensei are the wrong shape (physio B2B / enterprise
hardware partnerships).
