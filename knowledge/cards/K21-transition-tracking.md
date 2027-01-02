# K21 — Follow the same mark through a chart transition

**Knowledge type:** Empirical research
**Source IDs:** N45
**Verification level:** Selected primary text, experiment 1 and Figure 6
**Verified claim IDs:** VC19

## When to retrieve
Readers lose a highlighted point or series during zooming, filtering or a change of axes. “차트가 바뀔 때 보던 점을 놓쳐요.”

## Findings and study scope
[Heer and Robertson, §5.1.1 and Figure 6](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/InfoVis2007-DynaVis.pdf#page=6) compared transitions in a desktop experiment with 24 participants tracking two marked elements. Compared with direct animation, staged movement reduced tracking error for Zoom & Filter and increased it for Timestep Scatter Plot (VC19). A preference for a transition and the ability to track an item are different outcomes.

## Derived design advice
Keep the data, target IDs, start and end states and total time constant. Compare moving everything together with separating an axis change from a data change. Mark where two paths cross or a label disappears. If the task is estimating a numeric change, expose the old and new values directly and test that judgment separately.

## Countercases
A brief decorative interaction has no chart target to follow. These results do not prescribe a spring, a transition duration or a sequence for every chart.

## Verification in a live design
First verify that the same ID maps to the correct final mark and that reduced motion retains the selection. For a participant check, ask readers to locate the original item after each transition. Record incorrect or unknown choices separately from their stated preferences.

## Provenance
N45, IEEE TVCG (2007), [DOI](https://doi.org/10.1109/TVCG.2007.70539). VC19 covers tracking in the named conditions only.
