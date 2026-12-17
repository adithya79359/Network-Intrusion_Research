Beyond Accuracy: Score Ranking, Conflict Sensitivity and Inference Cost in Cross-Dataset Network Intrusion Detection

Abstract

High accuracy can conceal missed attacks when intrusion classifiers encounter a new traffic distribution. This study evaluates logistic regression (LR), random forest (RF) and histogram gradient boosting (HGB) on sampled CIC-IDS2017 and CSE-CIC-IDS2018 flows, using five source-split seeds, six or twelve features, and fixed or source-selected thresholds. All prediction scores, realized splits, configurations and execution details are retained. Main external samples contain 180,955 and 226,367 flows. At threshold 0.50 with twelve features, forward RF achieves 81.45% accuracy but 1.11% attack recall. Its average precision (AP) is 0.303 and ROC-AUC is 0.711, indicating informative ranking despite weak thresholded detection. Forward HGB has the highest mean AP (0.327); reverse LR has the highest mean AP (0.314). LR has the highest mean fixed-threshold binary F1 in both directions but substantial split variability. Six-feature LR uses approximately 1.75 KiB versus 2.07 KiB with twelve features, with lower observed inference latency. Matched conflict-retention and capture-date sensitivity experiments qualify the findings. The contribution is a reproducible empirical audit of bounded samples, not a new detector or evidence of operational reliability.

Keywords: average precision, cross-dataset evaluation, intrusion detection, reproducibility, threshold transfer

1. Introduction

Machine-learning network intrusion detection classifies flow measurements as benign or malicious. Useful evaluation must quantify missed attacks, false alerts and computational cost as well as accuracy. Distribution changes can invalidate assumptions learned in a controlled benchmark (Sommer and Paxson, 2010). In a benign-dominated target, a classifier can approach the majority baseline while detecting very few attacks. Thresholded predictions alone cannot reveal whether its scores still rank attacks above benign traffic.

CIC benchmarks are widely used, but data quality and evaluation design affect their interpretation. Engelen et al. (2021) identify traffic-generation, flow-construction and labeling defects in CICIDS2017; this does not imply that removing conflicts under a small feature representation repairs those defects. Chua and Salam (2023) and Cantone et al. (2024) examine performance across intrusion datasets. Wang et al. (2024) address differences in dataset representations. In adjacent malware research, Pendlebury et al. (2019) show how spatial and temporal evaluation bias can distort conclusions.

Precision-recall analysis is useful under imbalance, although average precision depends on class prevalence (Saito and Rehmsmeier, 2015). Shanmugam et al. (2025) compare imbalance-handling methods. Kılıç and Şengül (2026) report weak minority-class generalization for RF and XGBoost in CICIDS2017-to-CSE-CIC-IDS2018 transfer despite high overall accuracy. Their multiclass macro-F1 is distinct from the binary attack F1 used here. Arcos-Argudo et al. (2026) study directional differences in transferred logistic-learning thresholds. Jin and Lee (2026) explicitly examine ranking, score orientation and source-threshold failure. Dash and Acken (2026) distinguish model inference time from end-to-end detection delay.

These findings preclude claiming cross-dataset failure or threshold mismatch as a new principle. This study instead audits the joint effect of score ranking, source-selected alert thresholds, feature budget, conflicting-label retention and capture grouping in two sampled CIC releases. It asks whether weak fixed-threshold recall reflects uninformative ranking, whether six features reduce measured cost, and how conclusions change across five source seeds and explicit sensitivity experiments. Exact samples, score arrays and audit records support scrutiny of this particular protocol.

2. Methodology

2.1 Data provenance and sampling

The task maps benign labels to 0 and recognized attack labels to 1. CIC-IDS2017 is represented by all eight MachineLearningCSV files from the bencorn mirror, pinned to revision 811c007f08d693a8a8b4226c197c138391806ce6. The 235,102,953-byte ZIP has SHA-256 c3f26274b36c837ccf28ffd2dbf4582941c30b3ee70a635c6e5b2f87c4727928. Extracted-file hashes were checked against the archive. This authenticates local identity to the pinned mirror, not equivalence to an official publisher copy. The official registration portal was inspected, but an authenticated first-party archive was not obtained. Dataset origin is described by Sharafaldin et al. (2018) and the Canadian Institute for Cybersecurity (n.d.-a).

CSE-CIC-IDS2018 comes directly from the official AWS distribution (Amazon Web Services, n.d.; Canadian Institute for Cybersecurity, n.d.-b). Each of ten CSV files was divided into 48 equal byte strata. One seeded random 320-KiB window per stratum supplied complete interior lines, with conditional range requests checked against the recorded object ETag. The 157,286,400 fetched bytes yielded 446,666 lines including seven repeated headers. This is not a uniform sample of the complete 2018 corpus: inclusion depends on byte location and record length, and brief attack periods can be missed.

A second stage selects up to 30,000 valid rows per file through the globally smallest independent uniform random keys. Its year seeds are 101 and 202; the byte-window seed is 20261212 with filename-specific randomization. The resulting pre-filter samples contain 240,000 and 300,000 rows. The five experiment seeds vary source partitions and estimator randomness, not these sampled inputs. Exact byte offsets, ETags, file hashes, sampling code and pre-filter row identifiers are recorded.

2.2 Representation and cleaning

Table 1 lists the twelve shared flow measurements. Name aliases harmonize the exports; equivalence of extraction semantics across CICFlowMeter versions remains an assumption. IP addresses, ports, timestamps, flow IDs and attack names are excluded as predictors. Unknown labels are rejected; repeated headers are skipped; unparseable and infinite values become missing. Rows with all twelve measurements missing are removed before sampling. Median imputation is fitted using training rows only.

Shared candidate measurements.

Within each year, all rows whose twelve-feature vector occurs with both binary labels are removed, followed by one representative per remaining identical vector. Exact cross-year vector overlap is removed from each external target. Table 2 records the resulting support. Four retained 2017 rows have a negative measurement; none does in 2018. These values are retained as recorded, and no negative-value sensitivity is claimed. Feature hashes were checked for consistency with the number of distinct feature vectors.

Sample preparation and clean external support.

Conflict removal excludes 8.29% of sampled 2017 rows and 17.58% of sampled 2018 rows. A limited representation can map different legitimate and malicious flows onto the same vector. Therefore conflicts are not automatically annotation errors, and label-based filtering changes the evaluation population. Sensitivity experiments explicitly restore eligible conflicts rather than treating the filter as harmless.

2.3 Splits, fitting and feature selection

Seeds 42-46 define five source capture-FILE partitions in each transfer direction. GroupShuffleSplit first assigns approximately 60% of groups to training, then divides the remainder between validation and internal testing, retrying until each partition contains both classes. With eight 2017 files this realizes 4/2/2 files, and with ten 2018 files 6/2/2; row proportions differ. The source fit, validation and internal holdout are disjoint in files and exact feature vectors. The other year is the external target and is reused across seeds.

The twelve-feature configuration uses the complete schema. For the six-feature configuration, mutual information is calculated on median-imputed source training values; the top six are selected with stable tie ordering. Selected columns, imputation and standard scaling are fitted within the training pipeline. Table 3 gives principal scikit-learn settings (Pedregosa et al., 2011); the run manifest also records every estimator default, effective threadpool count and code hash. No target labels choose features, hyperparameters or deployable thresholds. Different weighting schemes and fixed hyperparameters prevent interpreting the comparison as each model family’s best achievable performance.

Principal fitted configurations; other defaults are exported.

All ten source-seed assignments are recorded at file and inferred capture-date levels. Multiple 2017 files share dates, so file separation does not imply date separation. A supplementary five-seed, twelve-feature 2017-source experiment groups by the official 3-7 July capture calendar before splitting. The 2018 filenames each identify a distinct date, making its main split date-disjoint already. The supplementary comparison changes training composition and cannot isolate a causal effect of time from capture contents.

2.4 Scores, thresholds and measurements

An alert is raised when the positive-class score is at least the threshold. Two predeclared rules are evaluated: 0.50, and the source-validation threshold maximizing recall among thresholds with empirical false-positive rate (FPR) at most 1%. When positive recall is infeasible, a finite threshold above one produces no alerts. Validation is separate from training. The threshold is frozen for external prediction; a source constraint does not guarantee the same FPR on a changed distribution.

Accuracy is the fraction correctly classified; recall is true positives divided by attacks; precision is true positives divided by alerts; F1 is twice true positives divided by twice true positives plus false positives and false negatives. FPR divides false positives by benign rows. Undefined precision/F1 with no alerts is set to zero. Average precision (AP) integrates precision over recall increments, while ROC-AUC measures positive-versus-negative score ordering. The AP baseline is target attack prevalence and chance AUC is 0.5. Full scores are retained for every validation, internal, external and sensitivity evaluation.

Target-optimal F1 and recall at target FPR at most 1% are additional retrospective diagnostics computed from target labels. They quantify score separability but are optimistic and are not deployable settings. Five-seed means, sample SDs and ranges are descriptive: overlapping source splits and reused target flows are not independent population replicates. No significance test or confidence interval for model superiority is claimed.

The new run used an Intel Core i5-12450H, 16 GiB installed RAM, Windows 11, Python 3.13.5 and scikit-learn 1.8.0. Effective OpenMP/BLAS pools were limited to one thread. Inference measurements include imputation, scaling and predict_proba on existing vectors: 100 warmed single-flow calls provide p50/p95, and 20 batches of 512 provide median throughput. Serialized size is pickle protocol 5 pipeline-plus-metadata KiB. Packet capture, flow completion, extraction, I/O and response are excluded; these are model costs rather than end-to-end attack-to-alert delay (Dash and Acken, 2026). Timings reflect this run’s host load and are not guaranteed operational capacity.

2.5 Conflict-retention sensitivity and verification

The first sensitivity contrast freezes each main model and its thresholds, then restores all conflicting target records that pass the original source-vector overlap screen. The second adds conflicting source records from the same training files, retains clean validation, refits the twelve-feature model, and evaluates both original and refitted models on the same inclusive target after removing any overlap with augmented training. The second contrast includes the associated change in source-selected threshold; fixed-threshold results isolate refitting at 0.50. Nonconflicting duplicates and cross-year overlap remain excluded, so neither contrast estimates unrestricted raw-traffic performance.

The main experiment comprises 60 fits plus 30 conflict-refit fits; date grouping adds 15 fits. Independent analysis recalculates all 750 metric rows from 375 complete score archives, checks labels and sample membership against the pre-filter exports, and verifies split and overlap controls. All 144 comparable original three-seed evaluations are reproduced within floating-point tolerance, excluding execution timings. This establishes consistency of the new archived procedure; it does not retroactively document the old run’s hardware.

3. Results and discussion

3.1 Fixed thresholds and score ranking

Table 4 gives the five-seed external results with twelve features. Always-benign accuracy is 83.66% on the 2018 target and 85.12% on the 2017 target. Mean accuracy alone hides the low attack sensitivity of the tree models. Adding seeds 45 and 46 materially changes the earlier three-seed means; all conclusions below use the five-seed rerun.

External performance at threshold 0.50, twelve features (mean %, five seeds).

Forward RF detects 1.11% of attacks, and HGB detects 1.10%, at 0.50. LR has the highest observed mean fixed-threshold binary F1 in each direction (20.94% and 23.00%), but its reverse FPR is 46.98%. These results do not establish reliable alerting or a universal model ranking.

Table 5 compares score discrimination. Forward RF and HGB have mean AP above the 0.1634 prevalence baseline and ROC-AUC above 0.5 despite weak recall at 0.50. Their scores contain ranking information that the fixed threshold does not exploit. This supports a threshold-mismatch component, not a claim that a suitable source-only operating point solves transfer. HGB has the highest forward mean AP, whereas RF has the highest forward mean AUC; these metrics emphasize different aspects of ranking. Reverse LR has the highest mean AP, but HGB has the highest mean AUC. LR therefore is not uniformly superior independent of metric and direction.

Score discrimination and optimistic target-threshold diagnostics.

Figures 1 and 2 show the full-score precision-recall behavior. Each translucent line is one seed and each color one classifier; differences between lines expose source-split variability. Complete ROC curves, seed-level target diagnostics and unrounded scores are provided with the reproducibility package. Reversing score orientation is also recorded diagnostically, without selecting a new target-tuned deployment rule.

Figure 1. Precision-recall curves, 2017 to 2018, twelve features. The dashed line is target attack prevalence; translucent curves are the five seeds.

Figure 2. Precision-recall curves, 2018 to 2017, twelve features. The dashed line is target attack prevalence; translucent curves are the five seeds.

Mean AP falls from internal to external testing for all six model-direction combinations. For forward LR, RF and HGB it changes from 0.397, 0.560 and 0.587 to 0.293, 0.303 and 0.327; in reverse transfer it changes from 0.407, 0.577 and 0.601 to 0.314, 0.163 and 0.262. This documents a loss in the evaluated populations but does not isolate ranking from their differing prevalences. The archive includes both score and thresholded metrics; source validation controls threshold selection and the internal holdout is used only for evaluation.

3.2 Threshold transfer, compact features and seed variability

Table 6 reports LR across feature budgets and operating rules. Feature reduction changes both discrimination and alert burden; it is not consistently beneficial. A source-validation FPR target of 1% is satisfied on validation by construction, but it can be exceeded on external traffic.

LR feature budget and threshold comparison (mean %, five seeds).

For twelve-feature forward RF, source thresholding increases mean recall to 6.15%, with external FPR 4.39%. Forward HGB reaches 5.41% recall and 6.11% FPR. Informative ranking therefore coexists with poorly transferred operating constraints. Reverse LR under the source rule achieves 24.51% recall at 2.20% FPR.

Twelve-feature LR recall at 0.50 spans 1.30% to 54.82% in 2017-source transfer, with sample SD 27.77 percentage points. Five seeds provide a broader descriptive check than three, but do not convert repeated splits of the same small set of captures into independent evidence about new networks. Selecting the apparently best configuration on these targets would require a further untouched evaluation set.

Twelve-feature LR recall at 0.50 spans 3.66% to 89.54% in 2018-source transfer, with sample SD 34.99 percentage points. Five seeds provide a broader descriptive check than three, but do not convert repeated splits of the same small set of captures into independent evidence about new networks. Selecting the apparently best configuration on these targets would require a further untouched evaluation set.

3.3 Six-feature inference cost

Table 7 directly answers the compact-model cost question. LR has the smallest serialized pipeline and lowest observed single-flow p95 in both budgets. Reducing its features lowers size from about 2.07 to 1.75 KiB. Tree sizes also decline on average, but reduced features do not uniformly reduce measured latency; fitted structure and host load matter. Batch throughput is not the reciprocal of single-flow p95. Per-seed paired changes, p50, fit time and all cost summaries are retained.

Inference costs for both feature budgets (five-seed means).

3.4 Conflict and capture-date sensitivity

Restoring target conflicts is a controlled test-composition comparison, with model and threshold fixed. The overlap screen admits 18,633 of the 52,736 conflicting 2018 rows and 15,486 of the 19,896 conflicting 2017 rows. Excluded conflicts share vectors with clean source data. Table 8 summarizes the effect on AP. Prevalence changes under restoration, so AP changes reflect both class composition and score ordering. The paired source-refit contrast then uses a matched target for both fits and preserves clean validation.

Conflict sensitivity, twelve features: AP before and after.

The audit finds shared capture dates across partitions in 5 of ten main source-seed allocations, all involving 2017. The supplementary run enforces date separation and yields 5 distinct allocations across the five seeds. Table 9 compares AP and fixed-threshold recall. Differences demonstrate sensitivity to grouping and capture contents; they do not establish chronology-safe deployment performance. Exact dates and file counts are available in both split manifests.

2017 to 2018: file versus date grouping, twelve features.

3.5 Scope of the evidence

The results concern filtered samples from controlled research captures. The unofficial 2017 source, nonuniform 2018 byte sampling, assumed feature equivalence, restricted representation and exclusion of exact overlap constrain generalization. Conflict sensitivity does not recover the full original population, and exact-vector checks do not establish independence of near duplicates. Five seeds do not solve these sampling limitations. Unequal class weighting and the absence of source-only model-family optimization remain design choices rather than controlled causal comparisons.

The measured costs exclude feature extraction and live processing, and no operational memory peak, novel-attack generalization or automatic mitigation was evaluated. The score audit distinguishes ranking from threshold failure but cannot attribute differences to calibration alone. Calibration, reweighting or adaptation would need a prespecified source-only protocol and a new target holdout. Hardware, full scores, realized partitions and exact configurations are retained to support replication of the measured protocol.

4. Conclusions and recommendation

The five-seed audit shows that weak fixed-threshold attack recall can coexist with informative cross-year scores. Forward trees retain ranking information, while the transferred source-validation rule does not preserve its false-positive constraint. LR leads binary F1 at the evaluated fixed operating point and has low observed inference cost, but its ranking advantage depends on direction and metric and its recall varies widely. Six-feature costs, conflict-retention contrasts and verified date grouping strengthen the empirical account without establishing a deployment-ready detector. Future confirmation should use official authenticated inputs and an untouched target capture under a prespecified selection protocol.

Data and code availability

Code, all 375 complete score arrays, exact 2018 sampled inputs, split and row manifests, environment details and checksums are deposited at https://github.com/adithya79359/Network-Intrusion-Detection-System/tree/ebc67604c654ea7a1e6995820f5311654f48349b/research/cic-cross-year-2026-12. The public package provides deterministic reconstruction of the exact 2017 sample from the pinned input archive; the 2017 rows are not republished because their redistribution terms were not established. A complete local archive includes both exact input samples. Raw score metrics can be recomputed from the public scores without obtaining 2017 feature rows. The repository identifies the immutable source revision and all provenance constraints.

Ethical considerations and AI assistance

This work analyzes distributed benchmark flows offline; it does not collect private traffic, scan live systems or execute attacks. Institutional review, funding and conflict declarations must be confirmed by the human author. OpenAI Codex assisted with implementation, rerun execution, analysis code and manuscript preparation. AI assistance is not authorship; the human author remains responsible for reviewing the methods, outputs, citations and final claims. No completed human verification or proofreading certification is asserted by this draft.

Acknowledgement

The Canadian Institute for Cybersecurity and the Communications Security Establishment are acknowledged for the benchmark datasets.

References

Amazon Web Services (n.d.). A Realistic Cyber Defense Dataset (CSE-CIC-IDS2018). Registry of Open Data on AWS. https://registry.opendata.aws/cse-cic-ids2018/

Arcos-Argudo, M., Bojorque, R., and Ortiz, M. (2026). Numerically stabilized regularized learning for intrusion detection: Conditioning, scaling, and cross-dataset transfer analysis. Mathematics, 14(15), 2687. https://doi.org/10.3390/math14152687

Canadian Institute for Cybersecurity (n.d.-a). Intrusion Detection Evaluation Dataset (CIC-IDS2017). University of New Brunswick. https://www.unb.ca/cic/datasets/ids-2017.html

Canadian Institute for Cybersecurity (n.d.-b). A Realistic Cyber Defense Dataset (CSE-CIC-IDS2018). University of New Brunswick. https://www.unb.ca/cic/datasets/ids-2018.html

Cantone, M., Marrocco, C., and Bria, A. (2024). Machine learning in network intrusion detection: A cross-dataset generalization study. IEEE Access, 12, 144489-144508. https://doi.org/10.1109/ACCESS.2024.3472907

Chua, T.-H., and Salam, I. (2023). Evaluation of machine learning algorithms in network-based intrusion detection using progressive dataset. Symmetry, 15(6), 1251. https://doi.org/10.3390/sym15061251

Dash, S., and Acken, J. M. (2026). Intrusion detection latency: The neglected metric. Cybersecurity, 9, 144. https://doi.org/10.1186/s42400-026-00574-7

Engelen, G., Rimmer, V., and Joosen, W. (2021). Troubleshooting an intrusion detection dataset: The CICIDS2017 case study. Proceedings of the IEEE Security and Privacy Workshops, 7-12. https://doi.org/10.1109/SPW53761.2021.00009

Jin, H., and Lee, H. (2026). Benchmark-Shift-Aware Intrusion Detection for Evolving Network Traffic: Cross-Dataset Generalization, Calibrated Alerting, and Score-Orientation Diagnostics. Electronics, 15(17), 3761. https://doi.org/10.3390/electronics15173761

Kılıç, C., and Şengül, G. (2026). SHAP-guided feature selection for cross-dataset generalization in network intrusion detection systems. IEEE Access, 14, 90926-90936. https://doi.org/10.1109/ACCESS.2026.3703481

Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., Blondel, M., Prettenhofer, P., Weiss, R., Dubourg, V., Vanderplas, J., Passos, A., Cournapeau, D., Brucher, M., Perrot, M., and Duchesnay, É. (2011). Scikit-learn: Machine learning in Python. Journal of Machine Learning Research, 12, 2825-2830. https://www.jmlr.org/papers/v12/pedregosa11a.html

Pendlebury, F., Pierazzi, F., Jordaney, R., Kinder, J., and Cavallaro, L. (2019). TESSERACT: Eliminating experimental bias in malware classification across space and time. Proceedings of the 28th USENIX Security Symposium, 729-746. https://www.usenix.org/conference/usenixsecurity19/presentation/pendlebury

Saito, T., and Rehmsmeier, M. (2015). The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets. PLOS ONE, 10(3), e0118432. https://doi.org/10.1371/journal.pone.0118432

Shanmugam, V., Razavi-Far, R., and Hallaji, E. (2025). Addressing class imbalance in intrusion detection: A comprehensive evaluation of machine learning approaches. Electronics, 14(1), 69. https://doi.org/10.3390/electronics14010069

Sharafaldin, I., Lashkari, A. H., and Ghorbani, A. A. (2018). Toward generating a new intrusion detection dataset and intrusion traffic characterization. Proceedings of the 4th International Conference on Information Systems Security and Privacy, 108-116. https://doi.org/10.5220/0006639801080116

Sommer, R., and Paxson, V. (2010). Outside the closed world: On using machine learning for network intrusion detection. Proceedings of the IEEE Symposium on Security and Privacy, 305-316. https://doi.org/10.1109/SP.2010.25

Wang, M., Yang, N., Guo, Y., and Weng, N. (2024). Learn-IDS: Bridging gaps between datasets and learning-based network intrusion detection. Electronics, 13(6), 1072. https://doi.org/10.3390/electronics13061072