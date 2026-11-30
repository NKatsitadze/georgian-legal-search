# App-path check

Cosine similarity (Python full vs browser lite 8-bit): questions mean 0.9885 (min 0.9826), chunks mean 0.9884 (min 0.9768). Original labels.

| split | setup | nDCG@10 | hit@5 |
|---|---|---|---|
| dev | python (all experiments) | 0.517 | 0.659 |
| dev | python (all experiments) + BM25 | 0.572 | 0.706 |
| dev | browser questions, python chunks | 0.508 | 0.659 |
| dev | browser questions, python chunks + BM25 | 0.586 | 0.706 |
| dev | browser questions, browser chunks | 0.486 | 0.635 |
| dev | browser questions, browser chunks + BM25 | 0.563 | 0.694 |
| dev | browser, chunks stored int8 | 0.490 | 0.624 |
| dev | browser, chunks stored int8 + BM25 | 0.561 | 0.694 |
| dev | browser questions, python chunks stored int8 (the app) | 0.508 | 0.647 |
| dev | browser questions, python chunks stored int8 (the app) + BM25 | 0.582 | 0.718 |
| test | python (all experiments) | 0.456 | 0.588 |
| test | python (all experiments) + BM25 | 0.500 | 0.595 |
| test | browser questions, python chunks | 0.456 | 0.588 |
| test | browser questions, python chunks + BM25 | 0.506 | 0.601 |
| test | browser questions, browser chunks | 0.430 | 0.562 |
| test | browser questions, browser chunks + BM25 | 0.491 | 0.621 |
| test | browser, chunks stored int8 | 0.426 | 0.556 |
| test | browser, chunks stored int8 + BM25 | 0.488 | 0.621 |
| test | browser questions, python chunks stored int8 (the app) | 0.452 | 0.601 |
| test | browser questions, python chunks stored int8 (the app) + BM25 | 0.509 | 0.601 |

## The site end to end (web/search.js + web/data, Transformers.js)

| split | nDCG@10 | hit@5 | recall@20 |
|---|---|---|---|
| dev | 0.558 | 0.694 | 0.798 |
| test | 0.504 | 0.608 | 0.736 |
