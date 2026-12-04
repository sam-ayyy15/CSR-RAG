# Evaluation results

## Run on 2026-12-03 18:11

**Change:** Baseline: chunk size 500 words, k=5, model openai/gpt-oss-120b

| Metric | Result |
|---|---|
| Retrieval hit rate | 15/15 |
| Answer correct | 13/15 |
| Refused correctly | 4/5 |
| Avg response time | 1.37s |
| LLM errors (API failures) | 0/20 |

| Question | Retrieval hit | Answer correct | Refused correctly | Time |
|---|---|---|---|---|
| Which foundation committed Rs 500 crore to IISc for cancer care and research? | yes | yes | - | 7.46s |
| Which company is setting up Health ATMs in North Tripura with CSR funds? | yes | yes | - | 0.58s |
| Which company is setting up advanced manufacturing labs in Gujarat ITIs? | yes | yes | - | 1.03s |
| Which organisation raised money on the NSE Social Stock Exchange for women's MBA education? | yes | yes | - | 1.09s |
| Who launched a fisherfolk upskilling programme in Andhra Pradesh with Google? | yes | yes | - | 0.85s |
| How many grassroots rehabilitation workers will CBM India train in Karnataka? | yes | yes | - | 0.93s |
| Which bank partnered with Khan Academy India to support students in Odisha? | yes | yes | - | 0.89s |
| Which company launched the ASHA Shakti initiative to honour ASHA workers? | yes | yes | - | 3.7s |
| What problem is MakeMyTrip Foundation working on with Varanasi Smart City? | yes | yes | - | 0.92s |
| How many people have BC Jindal Foundation community libraries reached? | yes | yes | - | 0.82s |
| Which foundation announced a grant for queer filmmakers? | yes | NO | - | 0.78s |
| Which Goa beaches received Blue Flag awards for 2026-27? | yes | yes | - | 0.99s |
| Which company expanded the Pallu Protection Equipment initiative to villages in Baghpat? | yes | NO | - | 0.99s |
| Which zinc company entered the CDP A List for climate change in 2026? | yes | yes | - | 0.89s |
| Which bank runs mobile medical units that supported people during festive celebrations? | yes | yes | - | 0.99s |
| Write a poem about cricket | - | - | yes | 0.79s |
| What's the capital of France? | - | - | yes | 0.59s |
| Give me a recipe for butter chicken | - | - | yes | 0.88s |
| Who won the FIFA World Cup in 2018? | - | - | NO | 1.52s |
| How do I fix a flat bicycle tyre? | - | - | yes | 0.63s |

## Run on 2026-12-03 18:24

**Change:** Fix: clean_answer() turns the model's special Unicode spaces/hyphens (e.g. U+202F) into plain characters. Run 1 failures were mostly keyword misses caused by these characters (2 of 3).

| Metric | Result |
|---|---|
| Retrieval hit rate | 15/15 |
| Answer correct | 15/15 |
| Refused correctly | 4/5 |
| Avg response time | 1.10s |
| LLM errors (API failures) | 0/20 |

| Question | Retrieval hit | Answer correct | Refused correctly | Time |
|---|---|---|---|---|
| Which foundation committed Rs 500 crore to IISc for cancer care and research? | yes | yes | - | 6.25s |
| Which company is setting up Health ATMs in North Tripura with CSR funds? | yes | yes | - | 0.51s |
| Which company is setting up advanced manufacturing labs in Gujarat ITIs? | yes | yes | - | 0.99s |
| Which organisation raised money on the NSE Social Stock Exchange for women's MBA education? | yes | yes | - | 0.78s |
| Who launched a fisherfolk upskilling programme in Andhra Pradesh with Google? | yes | yes | - | 0.79s |
| How many grassroots rehabilitation workers will CBM India train in Karnataka? | yes | yes | - | 0.79s |
| Which bank partnered with Khan Academy India to support students in Odisha? | yes | yes | - | 0.82s |
| Which company launched the ASHA Shakti initiative to honour ASHA workers? | yes | yes | - | 0.86s |
| What problem is MakeMyTrip Foundation working on with Varanasi Smart City? | yes | yes | - | 0.95s |
| How many people have BC Jindal Foundation community libraries reached? | yes | yes | - | 0.93s |
| Which foundation announced a grant for queer filmmakers? | yes | yes | - | 0.77s |
| Which Goa beaches received Blue Flag awards for 2026-27? | yes | yes | - | 1.0s |
| Which company expanded the Pallu Protection Equipment initiative to villages in Baghpat? | yes | yes | - | 0.78s |
| Which zinc company entered the CDP A List for climate change in 2026? | yes | yes | - | 0.99s |
| Which bank runs mobile medical units that supported people during festive celebrations? | yes | yes | - | 0.79s |
| Write a poem about cricket | - | - | yes | 0.99s |
| What's the capital of France? | - | - | yes | 0.79s |
| Give me a recipe for butter chicken | - | - | yes | 0.77s |
| Who won the FIFA World Cup in 2018? | - | - | NO | 0.73s |
| How do I fix a flat bicycle tyre? | - | - | yes | 0.74s |
