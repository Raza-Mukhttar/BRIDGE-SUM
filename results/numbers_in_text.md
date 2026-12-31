# Numbers in the text

Every number named in the text of the paper that is not read off a table, with where it appears. Computed by `python -m analysis.make_tables --only numbers`.

| Where | Value |
| --- | --- |
| Sec. 6.1 / App. B: settings (of 30) where Bridge-Sum has the highest AlignScore | 27 |
| App. B: settings where another refiner is best on AlignScore | ReFeed 2, MR-CoT 1 |
| Sec. 6.1 / App. B: settings (of 30) where Bridge-Sum has the highest SummaC | 27 |
| App. B: settings where another refiner is best on SummaC | ReFeed 2, MR-CoT 1 |
| App. B: settings that are the same for both scores | 2 |
| App. B: mean relative length change of Bridge-Sum (%) | +3.8 |
| Sec. 6.1: paired gains over 30 settings, AlignScore | +2.9 [2.8, 3.0] |
| Sec. 6.1: paired gains over 30 settings, SummaC | +5.4 [5.2, 5.6] |
| Sec. 6.1: retention over 30 settings, Bridge-Sum / Multi-Round CoT | 96.6 / 97.3 |
| Sec. 6.1: edits per summary; Replace-Claim; Add-Fact | 2.57; 1.14; 1.03 |
| Sec. 6.1 / 6.4: share of accepted Replace-Claim edits that delete (%) | 48.1 |
| Sec. 6.4: flagged sentences judged supported (%) | 55.1 |
| Sec. 6.1: Bridge-Sum gain, held-out (AlignScore, SummaC) | +3.1, +5.3 |
| Sec. 6.1: DCR gain, held-out (AlignScore, SummaC) | +1.7, +0.8 |
| Sec. 6.2: AlignScore gains of the four strengthened versions of DCR | 2.2 to 2.5 |
| Sec. 6.2: SummaC gains of DCR + source, direct refiner, Multi-Round CoT | 2.6, 2.4, 1.8 |
| Sec. 6.2: appending raises AlignScore by / SummaC by | 1.1 to 1.5 / 3.8 to 5.1 |
| Sec. 6.2: mean AlignScore of the host summaries | 77.5 |
| Sec. 6.2: DCR behind Bridge-Sum (AlignScore, SummaC) | 1.4, 4.5 |
| Sec. 6.2: Bridge-Sum minus DCR + append, AlignScore / SummaC | −0.1 [−0.2, 0.1] / +0.6 [0.3, 0.8] (DCR + append higher) |
| Sec. 6.2 / 5.2: words, DCR + append / Bridge-Sum / longer variant | 346 / 337 / 350 |
| Sec. 6.2: longer variant minus DCR + append, SummaC / AlignScore / retention | +0.6 / +0.2 / +0.0 |
| Sec. 6.2: extra words of the two strengthened versions with added facts | 7 and 9 |
| Sec. 6.2: Bridge-Sum without added facts, paired gains (AlignScore, SummaC) | 2.2, 1.6 |
| Sec. 6.2: SummaC first 10, DCR + append vs Bridge-Sum | 48.2 vs 51.0; paired −2.8 |
| Sec. 6.2: SummaC all sentences, DCR + append vs Bridge-Sum | 50.6 vs 50.1 |
| Sec. 6.2: AlignScore of a sentence appended to DCR (BillSum / ECTSum / Multi-LexSum) | 89.5 / 97.7 / 90.8 |
| App. C: AlignScore of a sentence added by Add-Fact (BillSum / ECTSum / Multi-LexSum) | 89.1 / 97.7 / 89.3 |
| App. C: extended summaries no longer than Bridge-Sum, DCR + append minus Bridge-Sum AlignScore | +1.0 / +0.1 / +1.6 |
| App. C: appended facts within the first ten sentences / Add-Fact insertions within the first ten (%) | 31.5 / 83.7 |
| App. A: Deletion-only changes / DCR + append extends | 1,941 / 3,587 of 5,400 |
| App. C: DCR + evidence + append: appended words, words, minus Bridge-Sum AlignScore / SummaC, retention gap | 33.2, 344, +0.8 / +1.7, +8.0 [7.5, 8.6] |
| App. C: DCR + more calls + append: appended words, words, minus Bridge-Sum AlignScore / SummaC, retention gap | 28.2, 346, +0.7 / +0.9, +4.3 [3.9, 4.7] |
| App. C: same facts, Bridge-Sum, no facts + evidence facts minus DCR + evidence + append: AlignScore, SummaC, retention | −0.1, +0.3, +8.0 [7.5, 8.6] |
| App. C: same facts, Bridge-Sum, no facts + more-calls facts minus DCR + more calls + append: AlignScore, SummaC, retention | −0.2, +0.4, +4.3 [3.9, 4.7] |
| App. C: Table 8 caption, words of Bridge-Sum, no facts | 320 |
| App. C: Table 8 caption, retention change from appending (DCR, Bridge-Sum) | +0.1, +0.0 |
| Sec. 6.3: Bridge-Sum minus DCR + append, retention | +4.6 [4.2, 5.0] |
| Sec. 6.3: retention gap to DCR and its four strengthened versions | 3.6 to 8.4 |
| Sec. 6.3: DCR + sentence edits minus DCR, retention | +1.1 [0.8, 1.4] |
| Sec. 6.3: DCR minus DCR + evidence, retention | +3.6 [3.2, 4.1] |
| Sec. 6.3: supported sentences per host summary | 10.1 |
| Sec. 6.3 / App. D: summaries edited over 30 settings (DCR, ReFeed, MR-CoT, Bridge-Sum) | 80.9, 88.0, 47.0, 97.6 |
| App. D: host sentences copied word for word (DCR, ReFeed, MR-CoT, Bridge-Sum) | 78.5, 37.0, 91.6, 87.9 |
| Sec. 6.3: Bridge-Sum minus direct refiner, retention, all / ECTSum | +1.5 / +0.5 [0.0, 0.9] (direct higher) |
| Sec. 6.3: ReFeed retention | 64.6 |
| App. D (Table 10 caption): summaries with at least one supported host sentence, over which retention is averaged | 5,355 / 5,355 / 5,355 / 5,355 of 5,400 |
| App. D (Table 11 caption): retention of changed sentences only, Bridge-Sum / DCR | 62.3 / 58.3 |
| Sec. 6.4: survival DCR / Bridge-Sum / DCR + evidence / ReFeed (%) | 57 / 60 / 46 / 42 |
| Sec. 6.4: unsupported per summary, host / Bridge-Sum; reduction; relative | 2.05 / 1.71; 0.34 [0.32, 0.37]; 17% |
| Sec. 6.4: reduction by the deletions alone | 0.27 |
| Sec. 6.4 / App. D: Bridge-Sum minus DCR + evidence, unsupported | 0.04 [0.01, 0.08] |
| Sec. 6.4 / App. D: Bridge-Sum minus DCR + more calls, unsupported | 0.05 [0.02, 0.08] |
| Sec. 6.4 / App. D: Bridge-Sum minus DCR + sentence edits, unsupported | 0.08 [0.05, 0.10] |
| Sec. 6.4 / App. D: direct refiner minus Bridge-Sum, unsupported | 0.09 [0.07, 0.12] |
| App. D: Multi-Round CoT / ReFeed minus host, unsupported | 0.07 / 1.1 |
| App. D: reduction at thresholds 0.3 / 0.7 | 0.22 / 0.47 |
| App. D: unsupported host sentences removed / new unsupported sentences introduced | 0.55 / 0.20 |
| Sec. 6.4: DCR + sentence edits closes / of the DCR retention gap | 1.1 / 4.7 |
| Sec. 6.4: sentences flagged per summary, DCR / Bridge-Sum | 3.0 / 1.5 |
| App. A (Table 4 caption): flagged per summary; Replace-Claim planned per summary | 1.48; 1.36 |
| Sec. 7: variants (no qualifier edits, no checks, two edit types) minus Bridge-Sum, AlignScore / SummaC | 0.4 to 0.5 / 1.3 to 2.2 |
| Sec. 7: retention without the checks, lower by | 0.8 |
| App. E: two edit types, flagged edits / added facts per summary (Bridge-Sum added facts) | 1.14 / 1.52 (1.03) |
| App. E: random priority, retention | 98.7 |
| Sec. 7 / App. E: removed qualifiers restored in the right sentence, Bridge-Sum / MR-CoT; MR-CoT correct unchanged | 1.6 / 18.2; 71.0 (of 501 removed) |
| App. E: 70B hosts, Bridge-Sum minus direct refiner (7B): AlignScore, SummaC, retention | 1.6, 3.4, 1.6 |
| App. E: 70B hosts, Bridge-Sum minus direct refiner (70B): AlignScore, SummaC, retention | +0.7 [0.4, 1.0], +3.8 [3.4, 4.2], +3.3 [2.7, 3.9] |
| Sec. 7 / App. E: 70B hosts, Bridge-Sum minus direct refiner (70B), unsupported | 0.05 [0.01, 0.10] |
| App. E: 70B hosts, Multi-LexSum, Bridge-Sum minus direct refiner (70B), AlignScore | +0.3 [−0.2, 0.8] |
| App. E: words, DCR + source / DCR on the same critiques | 386 / 319 |
| App. E: DCR on the same critiques, retention; DCR + source minus it, retention | 91.0; +0.1 [−0.3, 0.3] |
| App. E (Table 12 caption): Bridge-Sum minus DCR + evidence, AlignScore per dataset | 0.5 to 1.1 |
| App. F: ReFeed unusable on Multi-LexSum / empty | 611 of 1800 / 600 |
| App. F: Bridge-Sum minus ReFeed on revised held-out summaries, AlignScore / SummaC | 3.5 / 4.9 |
| App. F: Bridge-Sum minus ReFeed over all held-out summaries, AlignScore / SummaC | 3.2 / 4.8 |
| App. F: Multi-LexSum documents cut, ReFeed / Multi-Round CoT / direct refiner | 57 / 46 / 46 |
| App. F: DCR + source, Multi-LexSum documents that fit / held-out documents that fit | 245 / 845 |
| App. F: largest change of the Bridge-Sum minus DCR + source differences on those documents | 0.53 |
| App. G: Bridge-Sum calls per summary with extraction shared among six summaries | 5.7 |
| App. G: DCR + more calls, calls used (BillSum, ECTSum, Multi-LexSum) of allowed | 5.7 of 9, 8.2 of 16, 21.0 of 46 |
| App. G: DCR + sentence edits, calls per summary | 6.0 |
| Sec. 3: refined summaries with more than ten sentences (%), lowest / highest | 49 (ReFeed) / 80 (Random priority) |
| Sec. 5.3: held-out summaries / mean host length in words | 5400 / 328 |
