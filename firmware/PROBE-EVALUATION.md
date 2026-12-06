# Probe check bench evidence

Enter each part's independently metered value in Probe check before measuring. To check repeatability, reclip the same part and keep its reference value fixed across attempts. Save the readings and run the local scorer with Node.js.

```sh
node tools/evaluate-probe.mjs benchsort-probe-readings.json > probe-report.json
```

The scorer reads the saved JSON array and replays labelled raw `measurement` frames through `routeMeasurement` with the station's default layout. It uses `reference.type` and `reference.value` in ohms or farads as ground truth. The cached `identified` and `errorPercent` fields play no part in scoring.

The JSON report groups attempts by exact reference type and value.

- `review` counts routes to bin 0, including resolved values outside the layout. `unresolved` counts readings with no identification, including saved failed contacts. `wrongFamily` counts resolved readings of the other component family.
- `values` summarizes resolved readings of the reference family, including those routed to review or to a different bin. Min, max, and spread are in base units. Spread is max minus min and requires at least two readings. The report gives mean signed, mean absolute, and maximum absolute percent errors relative to the reference. Unavailable statistics are `null`.
- `routingAgreement` compares replayed bin IDs with `expectedBinId`, derived by checking the reference type and value against the default bin tolerances. A reference with no unique matching bin expects bin 0. A review-to-review match counts as bin agreement even if the replay is unresolved.

Rows with a valid raw frame and a missing or null reference count only as `unlabelledAttempts`. `invalidRows` lists one-based positions for malformed rows, such as a missing raw measurement, an unsupported quality tag, or an invalid reference. Both are excluded from the per-reference counts. Invalid JSON, unreadable files, and non-array exports produce an error and a nonzero exit status.

The report covers saved electrical readings and software routing decisions. Use the physical station for hardware gate checks.
