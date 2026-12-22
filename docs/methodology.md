# Evaluation methodology

The corpus has 30 authored fixtures and generated English-language speech. Captions represent the source speech and designed non-speech cues; translated outputs represent Hindi, Spanish, French, German and Arabic text. No actual model generated these fixtures; intentionally varied candidates allow deterministic regression checks.

## Text metrics
Unicode NFC normalization after case folding. Retain Unicode letter, combining-mark and number categories; other characters become word boundaries. WER applies Levenshtein distance to whitespace-delimited words. CER applies it to Unicode code points after spaces are removed. This is not grapheme-aware segmentation, and is best suited to languages with whitespace word boundaries. Both denominators are reference length, and rates can exceed 1. Empty or punctuation-only references are rejected. Stable tie order: match, substitution, deletion, insertion. Token F1 uses multiset overlap.

## Gates
Evaluate literal normalized whole phrases required by the reference and forbidden by the case. Absence of any required phrase or presence of forbidden phrase triggers FAIL. Score = 100 × (0.45 × max(0, 1−WER) + 0.25 × max(0, 1−CER) + 0.30 × phrase coverage). Case verdict FAIL if gate triggers or either error rate exceeds 0.25; PASS if normalized exact match without gate; REVIEW otherwise. Exact phrase matches do not prove semantic meaning; variants may be valid.

## Audio
Original synthetic English speech is rendered with FFmpeg/flite at 16 kHz mono. Some fixtures use deterministic quiet gain, clipping, seeded noise, a buzz, or one/two tones. PCM measurements prior to MP3 encoding: maximum absolute sample / full scale (peak); root mean square / full scale (RMS); fraction of samples at absolute full scale; fraction of nonoverlapping 20-ms frames with RMS <0.01; amplitude maxima of 88 equal time bins. Silence/clipping are descriptive, not listening-quality scores or model accuracy.

Local user-file inspection decodes supported files in browser via Web Audio. The first channel is measured after decoding, with limits of 20 MB and ten minutes. The file is not transmitted or persisted. Submitted candidate/reference text is processed in memory and not intentionally stored.

## Benchmark
Micro-average rates sum errors and reference lengths across cases. Mean score is an unweighted case mean. 30/30 expected fixture verdict matches attest only to agreement with the co-designed labels, not independent validation or model performance. End users should review real recordings and alternative valid translations manually.
