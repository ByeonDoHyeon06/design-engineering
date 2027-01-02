# K20 — Separate drag resistance at a boundary from release motion

**Knowledge type:** Platform mechanics and practitioner interpretation
**Source IDs:** N44
**Verification level:** Flutter API description and method implementation
**Verified claim IDs:** none (implementation guidance)

## When to retrieve
“스와이프 끝에서 고무줄처럼 버텨야 해요.” Additional movement feels too easy or too hard once content reaches a limit.

## Platform behavior
[N44 · Flutter, BouncingScrollPhysics.frictionFactor](https://api.flutter.dev/flutter/widgets/BouncingScrollPhysics/frictionFactor.html) scales the factor by (1 − f)², where f is the overscroll fraction. At f = 0.5 the factor is one quarter of its value at f = 0 for the same deceleration setting. This describes a multiplier within a particular implementation. Total content displacement depends on how it is applied.

## Derived design advice
1. Identify the boundary and separate motion within bounds, outward drag past the boundary, reversal and release.
2. While held, compare equal additional pointer distances near and far from the edge. Calculate signed Δcontent / Δpointer on intervals with nonzero input. Record the direction and whether the component moves with or against the pointer.
3. Try reducing the gain as excess distance grows. On reversal check for a dead zone. On release inspect the return separately with [K19](K19-spring-handoff.md). The example uses a bounded tanh curve as a different implementation.

## Countercases
A hard limit can be appropriate for a precise slider. Avoid communicating that extra data exists beyond a hard end. Native scrolling may already apply resistance. Verify platform behavior before adding another gesture handler.

## Verification in a live design
Try both edges and reversal, slow drag, quick flick, cancellation and reduced motion. Check scroll chaining and accidental activation on hardware. The horizontal mouse trace captures only one scripted drag and optional re-grab.

## Provenance
N44 documents Flutter. It supplies no native iOS constants, preference result or universal resistance curve.
