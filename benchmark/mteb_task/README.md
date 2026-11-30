# Submitting the benchmark to MTEB

The task definition is `georgian_legal_retrieval.py`, pinned to the published dataset
[nkatsitadze/georgian-legal-retrieval](https://huggingface.co/datasets/nkatsitadze/georgian-legal-retrieval)
at revision `702cd8557d5c128ed12c03a270ea4a0180c2529e`. `run_check.py` evaluates georgian-e5-small with mteb
itself (checked with mteb 2.27.27 on 2026-11-30: test nDCG@10 **0.4547**, recall@20 0.683, MRR@10 0.4507).

If the dataset is re-uploaded, update the `revision` in the task file to the new commit before submitting
(`HfApi().dataset_info("nkatsitadze/georgian-legal-retrieval").sha`).

## Steps (from your GitHub account)

1. Fork https://github.com/embeddings-benchmark/mteb and clone your fork.
2. Read its `CONTRIBUTING.md` / "Adding a dataset" guide: it may have changed since this was written. The rest of
   these steps follow the layout of mteb 2.27.
3. Copy `georgian_legal_retrieval.py` to `mteb/tasks/retrieval/kat/` and add this line to
   `mteb/tasks/retrieval/kat/__init__.py` (next to `GeorgianFAQRetrieval`):
   `from .georgian_legal_retrieval import GeorgianLegalRetrieval`
   (also add the class name to `__all__` there if the file has one).
4. Install the repo (`pip install -e ".[dev]"` or `make install`) and run its tests, at least the task metadata
   tests (`pytest tests/ -k "metadata or GeorgianLegal"`), and `make lint` if it exists.
5. Run the model check from the guide (they usually ask for results of 1–2 small models; georgian-e5-small and
   intfloat/multilingual-e5-small are good choices). Paste the scores in the pull request.
6. Open the pull request: "Add GeorgianLegalRetrieval (Georgian legal question → article retrieval)". Say that the
   questions were LLM-drafted and every one human-reviewed, that 43 labels came from pooling with human
   confirmation, and that the law texts are official documents (not copyrighted) with matsne.gov.ge as the source.
