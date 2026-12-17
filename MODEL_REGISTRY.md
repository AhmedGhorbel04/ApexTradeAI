# Model registry

No trained, deployed or approved model. Future entries need code, dataset fingerprint, time splits, seed, parameters, calibration, costs, uncertainty, validation results, approval and rollback history.

## B1 · research only

scikit-learn 1.10.0, seed 42. Standardized logistic plus ridge, and 24-tree classification and regression forests (depth five, 40 minimum leaf), one worker. Targets are six-hour direction, cumulative return, negative part of return and root sum of squared hourly changes. Purge last six training rows and embargo 24 hours before scoring. Feature importance and ten-bin calibration in local fold reports. Fits take seconds and resume by completed fold, no binary models loaded. No deployment.
B1 equal and adaptive blends rejected alongside both component models. Regime weights use only an earlier chronological calibration slice inside training. Sparse regimes use equal weights. Inverse volatility allocator is a research-only function, no paper integration.

Use registry after ensemble. data/research.sqlite records unique versions, evidence, regime scores, sequential daily shadow results and transitions. All four B1 versions rejected. Research-only replacement requires independent evidence plus 30 consecutive daily shadow scores beating control and cash with improved Brier. Daily 1% loss, seven-day excess loss or calibration deterioration retires a version and restores cash for a failed champion. Fixture tests demonstrate the state machine. No real challenger qualified. No permission to write the independent approval list.
