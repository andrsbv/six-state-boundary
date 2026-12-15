# Reading the optical bench

[Open the bench](https://andrsbv.github.io/six-state-boundary/) or [start at the crossing](https://andrsbv.github.io/six-state-boundary/?avg=28&shift=edge).

Imagine a lab reporting only the average error. Would that average determine the sign of the six-state margin? The bench isolates one way the answer can change. The fixed-mean experiment moves error from X to Z. The inverse experiment holds their difference fixed while the average changes.

The bench is a mathematical view of the [same criterion and assumptions as the atlas](geometry.md). The optical dial is a control for a probability model. Its markings do not represent optical angles. No hardware calibration, observed counts or finite-key security claims enter the calculation.

## Two controls and their units

Write $m$ for the mean as a probability and $d$ for the shift as a probability. The controls display $100m$ in percent and $100d$ in percentage points (pp). They set

$$q=(m-d, m, m+d),\qquad 0.26\le m\le 0.31,\quad 0\le d\le 0.05.$$

These bounds keep $q_i$ between 0 and 0.5 and $m+d\le 3m/2$. The corresponding Bell weights are nonnegative. Along a sweep their reference weight stays at $1-3m/2$. The largest error is $t=m+d$, with a three-way tie at A. Substitution in the atlas equation gives

$$D(m,d)=(1-2m+d)^2-(m+d)(1-m-d)=1-5m+5m^2+(1-2m)d+2d^2.$$

Two strict inequalities hold on this rectangle. The derivative with respect to $d$ is $1-2m+4d\ge 0.38$. The derivative with respect to $m$ is $10m-5-2d\le-1.9$. These give a unique crossing along either control whenever the endpoint values straddle zero.

## The inverse experiment

At fixed $d$, solving for the mean gives

$$m_*(d)=\frac{5+2d-\sqrt{5-36d^2}}{10}.$$

The other root lies outside the allowed range. Below this mean the margin is positive. Equality is excluded from the positive side. This is a direct consequence of the model, with no statistical confidence attached.

| Mean error | What the dial can show |
| --- | --- |
| Below $100m_*(0)\approx27.63932$% | Every point from A through B is positive. |
| Exactly $100m_*(0)$% | A lies on the boundary. |
| Between the endpoint means | A is negative. B is positive. One crossing lies between them. |
| Exactly $100m_*(0.05)\approx28.84148$% | B lies on the boundary. |
| Above $100m_*(0.05)$% up to 31% | The entire displayed path is negative. Other channels on the same slice can still be positive. |

At 31%, the fixed-mean root on the extended line is about 11.42248 pp from A. It is beyond B. At 26%, even the minimum margin on the full slice is positive. The interface distinguishes these cases and offers to adjust the mean while holding the dial fixed.

## How to reproduce a reading

1. Open [28% at the boundary](https://andrsbv.github.io/six-state-boundary/?avg=28&shift=edge). The shift is approximately 1.68858 pp. Use the left and right arrows from the root to inspect 1.68 and 1.69 pp.
2. Choose **Compare in atlas**. The atlas receives the full-precision point and pins A for comparison. When the dial is at A it pins B instead.
3. Use **View math** and **Download sweep CSV**. The file lists all 501 hundredth-pp ticks, plus the computed root when between ticks. The columns `qx`, `qy` and `qz` are probabilities. The sign uses the atlas tolerance $10^{-12}$. The calculation precedes rounding.
4. Choose [31% at 2 pp](https://andrsbv.github.io/six-state-boundary/?avg=31&shift=2), then **Set critical mean**. The shift stays at 2 pp. Compare the mean with the inverse formula.

The lens shows the slice in coordinates $x=K(q_Z-q_X)/2$ and $y=\sqrt{3}K(q_Y-m)/2$ with downward-positive $y$. A constant maximum error $m+u$ traces an equilateral triangle with top vertex $(0,-\sqrt{3}Ku)$ and lower vertices $(\pm 3Ku/2,\sqrt{3}Ku/2)$. The shaded interior represents negative margins. Area has no probability interpretation.

## Checks

Run `node tests/bench.cjs` and `python scripts/browser.py` from the project root. The grid test evaluates 501 mean settings and 501 shifts at each mean. It compares the expanded polynomial with the atlas, reconstructs physical channels, and exercises the inverse at each shift. The browser test covers both languages, keyboard steps, CSV positions, legacy URLs and round trips to the atlas. These are implementation checks. They do not independently establish the underlying security criterion.

## When the displayed precision matters

[Open the rounding example](https://andrsbv.github.io/six-state-boundary/?avg=28&shift=1.69&tol=0.005#precision).
A mean of 28.00% and a shift of 1.69 pp give $D=0.00000722$. If these are rounded inputs, a small positive value alone can be misleading. Allow each control to vary independently by 0.005 pp, including both endpoints. The lower and upper margins become $-0.0001298275$ and $+0.0001443125$. Both signs occur.

In the units of the controls let $m_-$ and $m_+$ be the mean minus and plus the chosen radius, clipped to [26, 31]. Define $d_-$ and $d_+$ analogously on [0, 5]. From the derivative signs above, the attainable range is

$$[D(m_+/100,d_-/100),\ D(m_-/100,d_+/100)].$$

Both endpoints are attained at allowed settings. Continuity gives every value between them. The screen includes zero for scale and marks the nominal reading with a dot. Tolerance applies to **mean and shift**, so it differs from perturbing each basis rate separately in the [atlas calibration analysis](sensitivity.md). These are deterministic limits conditional on the chosen input ranges. No sampling distribution or coverage probability is implied.

Open **Can rounding change the sign?** and choose 0.005, 0.05 or 0.5 pp. The controls remain centered on the current reading even when it has more digits. The interval link restores the precise center and the selected tolerance. With this panel open, **Download sweep CSV** adds `tolerance_pp`, `min_D`, `max_D` and `range_status`. The last can be `positive`, `negative`, `both` (strictly spans zero) or `touch` (includes zero at an endpoint), using the same numerical zero tolerance as the dial. Closing the panel restores the original seven columns.
