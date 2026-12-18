# Model registry

Several models were trained for research. None is approved for paper execution. Retain code, dataset fingerprint, time splits, seed, parameters, calibration, costs, uncertainty, validation results and transition history.

## B1 · research only

scikit-learn 1.10.0, seed 42. Standardized logistic plus ridge, and 24-tree classification and regression forests (depth five, 40 minimum leaf), one worker. Targets are six-hour direction, cumulative return, negative part of return and root sum of squared hourly changes. Purge last six training rows and embargo 24 hours before scoring. Feature importance and ten-bin calibration in local fold reports. Fits take seconds and resume by completed fold, no binary models loaded. No deployment.
B1 equal and adaptive blends rejected alongside both component models. Regime weights use only an earlier chronological calibration slice inside training. Sparse regimes use equal weights. Inverse volatility allocator is a research-only function, no paper integration.

Use registry after ensemble. data/research.sqlite records unique versions, evidence, regime scores, sequential daily shadow results and transitions. All four B1 versions rejected. Research-only replacement requires independent evidence plus 30 consecutive daily shadow scores beating control and cash with improved Brier. Daily 1% loss, seven-day excess loss or calibration deterioration retires a version and restores cash for a failed champion. Fixture tests demonstrate the state machine. No real challenger qualified. No permission to write the independent approval list.
Daily check compares 24 settled logistic squared errors against preceding 72. Increase above 0.12 schedules CPU training after a minimum three days, otherwise every 14 days. A 30-day rolling sample trains both baselines, stores validation scores and safe JSON logistic parameters. In rehearsal days 30–45, both series triggered at day 40. No activation. Overlapping targets and changing regimes complicate alarm interpretation.

The dashboard ranks held-out direction Brier scores separately by study fingerprint, asset and market regime. The table is descriptive. It cannot select a winner, change research status or approve a trade.

## Scheduled forecast evidence

After 30 full live days the daily job saves logistic and ridge weights, scaling parameters and training prevalence as JSON. The observer accepts only a current-day training review and an artifact less than 14 days old, with matching version and digest. Record BTC and ETH forecasts during the first ten minutes of the 00, 08 and 16 UTC hours when data are fresh. Do not reconstruct missed issuance. The six-hour measurement begins at the open of the first full minute after issuance. This shifts the target slightly from the close-to-close training convention. The observer requires all 360 subsequent bars before scoring and retries missing settlements for 30 days.

Brier errors use the training prevalence as a control. Also record absolute errors of the estimated return, negative part of return and root sum of squared hourly changes. Binary entropy describes decisiveness, without measuring calibration or model uncertainty. These estimates are research observations of asset changes. They have no deployment rights, simulated fills or implied portfolio returns. No real forward scores yet.

E1 used training-only standardized logistic and ridge fits on six and fifteen features, 32 extra trees per target and an equal blend. Six fold checkpoints preserve evidence, without serialized estimator binaries. Zero challengers passed. Results are isolated from the deployment registry.

F1 used the matched E1 full logistic reference. No feature variant improved mean Brier or passed multiple-testing correction. The additional indicators are offline diagnostics only.

G1 compares fixed forecasts with a rolling residual radius and a delayed online logit intercept. No challenger qualified. Keep both mechanisms out of prospective predictions and paper decisions.

I1 measures three fixed CPU candidates. Small eight-unit GRU and LSTM models use backpropagation through eight hourly frames with train-only transforms. Histogram boosting uses scikit-learn. All rejected. No model serialization from untrusted sources. No change to live inputs.

L1 records logistic, training prevalence and online conditional probability together. Legacy settlements without availability timestamps cannot inform the conditional update. Rankings and drift alerts remain outside the champion registry. No authority over training cooldown or executable risk limits.

T2 and T3 are recorded in the hypothesis catalog, with no eligible new registry entry. Replication failed the joint probability, risk, participation, cost and corrected evidence requirements. The approved reserve remains cash.

## Daily evidence continuity

Daily shadow records use consecutive UTC day numbers. The offline scheduled task checks them only on a recent complete exchange-aligned close. A newly registered candidate may skip the partial registration day and has one full day after the first full day to settle its first observation. After that, a latest day before today minus two, or a day that has not closed, retires that version. For an active research champion, that same transaction restores cash. The registry retains the reason. A halted or paused queue does not update this state. Recheck freshness on resumption.

V can reach registry review only after every block, provenance check and independent calculation has completed. No V1 design passed, so no V model can qualify in this family. The synthetic 30-day promotion and rollback tests provide engineering evidence only. No daily scores may be manufactured to populate an absent strategy. Only separate reviewed paper policy code could change trading eligibility.

## Prospective evidence recovery

The forecast index in reports/monitor tracks the latest 90 eight-hour slots separately from the forecast files. It records which observations were published. It cannot recreate forecasts for missed periods. An interrupted index update can reconcile an already published, individually verified file. A missing indexed file, orphan settlement or changed digest stops monitoring for investigation. Restore the original evidence. Do not delete the index or regenerate historical predictions. An archive from an older version without an index requires explicit review. Earlier files remain on disk when slots leave the rolling comparison. Checksums detect inconsistency within this account and are not an external trust anchor.

On a refit, the dashboard can show a three-label comparison against the previous version and prevalence. A review flag leaves all models in the research cohort, keeps the training schedule intact and confers no permission to trade.
