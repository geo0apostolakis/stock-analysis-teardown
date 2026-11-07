# Rating rules (rated runs only)

Read this only when `RUN_DIR/run.json` has `"rating": true` (the `stock-teardown-rating` skill). A plain run never carries a rating or a price target.

The rating is set by rules from Part 5's numbers, not by feel. The editor applies them, writes the result into `meta.rating`, and explains it on the conclusion slide (7.1). If the rules and the editor's judgment disagree, the rules win and the conclusion says why the editor would lean the other way.

## 1. The 12-month price target

```
target = probability-weighted DCF value per share (dcf_weighted_per_share)
```

For a company with a SOTP (driver model), use the average of the probability-weighted DCF and the SOTP value (`sotp_per_share`) when they are within 25% of each other. If they are further apart, use the DCF and say why the SOTP differs.

Do not add a "time value" roll-forward or a multiple re-rating on top. The target is today's estimate of intrinsic value, held for twelve months.

## 2. The call

Let `upside = target / price - 1` and `bear = dcf_bear_per_share / price - 1`.

| Call | Rule |
|---|---|
| **Buy** | upside of at least +15%, and the bear case no worse than -25% (`bear >= -0.25`) |
| **Sell** | upside of -10% or worse, or the bear case below -40% with upside under +5% |
| **Hold** | everything else |

Then one override, in either direction by one step at most (Buy to Hold, Hold to Sell, Sell to Hold, Hold to Buy), only for a reason the numbers cannot see and that you can cite: a pending deal, a guidance change after the as-of date's last filing, a governance problem. Write the override and its source in `meta.rating.override`.

## 3. Record it

```json
"rating": {
  "call": "Hold",
  "target": 162.0,
  "currency_symbol": "$",
  "upside": -0.088,
  "horizon": "12 months",
  "basis": "probability-weighted DCF and SOTP average",
  "rule": "Hold: upside -8.8% is between -10% and +15%",
  "override": null
}
```

The renderer prints the call and target on the cover and the executive summary. The conclusion slide (7.1) adds two KPIs for the rating and the target (the merge script puts them there), with a bullet that states the rule that produced the call.

## 4. Words

- The verdict (`meta.verdict`) may now use the call ("Hold at a full price"), but it still says why in words.
- Every page that shows the rating also carries "Research rating, not investment advice" (the renderer adds it to the cover and the source pages).
- Never call the rating a recommendation to the reader. It is the teardown's view under stated rules.
