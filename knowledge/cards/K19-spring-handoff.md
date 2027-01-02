# K19 — Carry gesture velocity into a spring return

**Knowledge type:** Platform mechanics and practitioner interpretation
**Source IDs:** N42, N43
**Verification level:** Selected WWDC23 transcript and Flutter constructor implementation
**Verified claim IDs:** none (implementation guidance)

## When to retrieve
A swipe pauses before settling, a draggable logo snaps back, or an interrupted return jumps. “무중력처럼” can mean low drag resistance, continued motion after release, or a slow return. Establish which phase matters.

## Platform behavior
- [N42 · Apple, Why springs](https://developer.apple.com/videos/play/wwdc2023/10158/) demonstrates starting a spring with velocity inherited from a gesture. A spring can also return without visible bounce.
- [N43 · Flutter, SpringDescription](https://api.flutter.dev/flutter/physics/SpringDescription/SpringDescription.withDampingRatio.html) uses damping coefficient c = 2ζ√(mk) for mass m, stiffness k and damping ratio ζ. Ratios between zero and one give underdamping, one critical damping, and above one overdamping.

## Derived design advice
1. At release, use the displayed position and signed velocity of the **subject**. If an edge resisted the drag, the finger may be moving faster than the subject. Compare a quick release with a pause before release.
2. For a linear spring, acceleration is (k × (target − position) − c × velocity) / m. Hold m and k fixed while comparing damping. For example, the [study](../../assets/templates/motion.example.html) uses m = 1 and k = 68. The critical coefficient is about 16.49. Glide (9) and Damped (18) fall on opposite sides. These are example values.
3. To change the time scale separately, vary k at fixed m and recompute c for the same ζ. On re-grab, cancel the old motion and anchor the new drag to the displayed point. Avoid replaying stale velocity on the next release.

## Countercases
A tap has no drag velocity to inherit. Treat any push as an explicit design choice. Critical damping alone cannot rule out crossing a target with high initial velocity. For reduced motion, preserve the outcome and remove decorative travel.

## Verification in a live design
Compare release position, additional travel, peak time and the first held frame on re-grab. Inspect both sides of release with several timestamped positions. A zero re-grab step alone cannot establish continuous velocity. Check keyboard operation and actual touch separately.

## Provenance
N42 and N43 describe two frameworks. The example, tuning sequence and transfer to browser gestures are engineering hypotheses.

## 검색어
- 드래그를 끝내는 순간 움직임이 갑자기 끊겨요
- 손가락을 놓은 뒤에도 관성으로 조금 움직이다 원래 위치로 돌아오게
- 도중에 다시 잡아도 부드럽게 이어지는 동작
