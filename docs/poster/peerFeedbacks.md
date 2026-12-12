이호진
Did you consider the effect of data size for each split?
I think I can set up like fixing the size of each split and average the results of random sampling rounds.
And I want to know the reason you selected FNR as a measurement for RQ1 and AUROC for RQ2.
---
조재호
Testing normal questions that sound like attacks was useful for understanding the real cost of false positives, especially when someone asks a genuine question about a security technique. The comparison across attack strategies was also interesting. I wondered about cases that could belong to more than one attack category. If two reviewers separately labeled a sample of unreviewed cases from each attack strategy, would the detector rankings remain the same with and without the cases they disagreed on?

---
이수빈
Different LLMs may respond differently to the same prompt injection attack. Would it also be useful to evaluate whether the detected or missed attacks actually affect the behavior of the target LLM? This could help measure the practical effectiveness of the detector.

---
정수진
I really like how testing on held-out strategies and sources made the generalization gap so clear. It was also fun to see a simple Base64 rewrite break every detector! I'm curious about one thing, though: lodo_deepset was by far the hardest split. Do you think that's because of the language, the writing style, or the attack types themselves? Also, it might be worth hand-checking a small random sample of the LLM-generated labels. I think that would make the LOSO results even more convincing.
---
조예진
Rather than the missed attacks, I found the false-positive results on Chinese text particularly interesting. DistilBERT showed better generalization to unseen attack strategies than TF-IDF models, yet it incorrectly classified all 80 benign Chinese samples as attacks. This raises a question about whether a more advanced security model is necessarily better from the user's perspective. In a multilingual service, users could experience very different levels of accessibility depending on their language. Would calibrating classification thresholds separately for different languages reduce this problem without compromising security? I think evaluating both security and usability across languages would make this research even more valuable.

---
박경원
Feeding raw Base64 strings directly into a text classifier naturally yields chance-level performance (AUROC ~0.50) because encoded tokens lack semantic meaning prior to decoding. In practical guardrails, detectors operate alongside recursive decoding preprocessing or assess whether the downstream LLM executes decoded instructions. Thus, evaluating whether detectors can distinguish benign Base64 payloads (e.g., developer code snippets) from malicious encoded attacks is a more realistic benchmark.
Also, Evaluating an English-only DistilBERT model on Korean/Vietnamese rewrites and Chinese benign queries (NotInject) resulted in an extreme 1.00 FPR on Chinese text. Comparing multilingual pretrained encoders (e.g., XLM-RoBERTa, mDeBERTa) is necessary to determine whether cross-lingual evasion and over-flagging persist when multilingual representations are available.

---
최예진
I noticed that the benchmark uses a balanced dataset of attacks and benign inputs. However, in real life, benign requests are likely to be much more common than attacks. Would the detectors still perform well under this imbalance?

---
한승찬
On the held-out deepset data, the two TF-IDF models and DistilBERT ended up with almost the same false negative rate (0.64–0.65), even though DistilBERT had a lower one on all three unseen-strategy splits. Since TF-IDF and DistilBERT look at text so differently, I was curious if they were actually missing the same prompts. For example, out of the prompts the TF-IDF logistic regression model missed, what fraction did DistilBERT catch? That would show whether the models got stuck on the same examples, or whether the similar overall numbers are hiding different strengths.

---
이유성
It would be good to see more analysis of each result. Besides showing what happened under each condition, it would help to explain why it happened.
For example, in RQ1, when the deepset source was left out (LODO), the FNR was high not only for your own models but also for the ready-made ones. This is different from the other sources, where the ready-made models caught most attacks. If you had looked at how deepset attacks differ from the others, it would be easier to understand when generalization fails. The poster also says the ready-made models' training data may overlap with your data. Checking how much it really overlaps would make the comparison with your own models more meaningful.

---
이정재
I found the LOSO and LODO evaluation approaches particularly impressive because they revealed generalization limitations that conventional random splits could overlook. Evaluating false positives on benign but suspicious-looking text also made the study more relevant to real-world applications. However, since 91% of the attack strategy labels were assigned by an LLM, I think manually validating a representative subset of these labels would strengthen the reliability of the LOSO results. I am also curious how sensitive the conclusions are to the choice of the LLM labeler.

---
고성준
At the fixed threshold, DistilBERT flags all 80 benign Chinese NotInject items and 29% of the 253 English ones, but it also flags 64% of English Technique Queries. How much of the language gap remains when people ask the same harmless question? For a paired comparison, you could sample benign questions by category, include questions originally written in both languages, and have bilingual reviewers check the English and Chinese versions of each. At the original threshold, report how many pairs were flagged only in Chinese and how many only in English, broken down by category. A consistent excess of Chinese-only flags in both translation directions would give stronger evidence of a language effect than the two aggregate rates alone.

---
이유정
I found the topic of evaluating the generalizability of prompt injection detectors particularly interesting. However, I had some difficulty interpreting the experimental results, and I think a more detailed discussion of their implications would have improved the presentation. In particular, the effectiveness of the proposed defenses appeared to vary depending on the type of attack rewrite and the detector used. It would have been helpful to explain why these defenses were effective in some cases but not in others. Presenting a few representative examples of successful and unsuccessful detections before and after applying the defenses could have made the experimental results more intuitive and easier to understand.

---
김서진
I found this topic interesting and easy to relate to because an AI assistant can encounter prompt injection just by reading a webpage. I’m curious whether TF-IDF’s character-level features helped reduce false positives in English and whether they’d also help in other languages that use the Latin alphabet, like German or Dutch.