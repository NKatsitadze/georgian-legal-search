# MTEB task definition for the Georgian legal retrieval benchmark, for a pull request to
# github.com/embeddings-benchmark/mteb (mteb/tasks/retrieval/kat/). Checked with mteb 2.27.27 (run_check.py).
from mteb.abstasks.retrieval import AbsTaskRetrieval
from mteb.abstasks.task_metadata import TaskMetadata


class GeorgianLegalRetrieval(AbsTaskRetrieval):
    metadata = TaskMetadata(
        name="GeorgianLegalRetrieval",
        description=(
            "Everyday questions in Georgian, as ordinary people ask them, paired with the articles of Georgian law "
            "that answer them. The corpus holds every article of 7 laws (Labor Code, Tax Code, Civil Code, Code of "
            "Administrative Offences, Consumer Rights, Personal Data Protection, Entrepreneurs) from their official "
            "consolidated texts on matsne.gov.ge. Questions were drafted by an LLM from real-life situations and each "
            "one was reviewed by a person; extra correct articles were added by pooling and human confirmation."
        ),
        reference="https://huggingface.co/datasets/nkatsitadze/georgian-legal-retrieval",
        dataset={
            "path": "nkatsitadze/georgian-legal-retrieval",
            "revision": "702cd8557d5c128ed12c03a270ea4a0180c2529e",
        },
        type="Retrieval",
        category="t2t",
        modalities=["text"],
        eval_splits=["test"],
        eval_langs=["kat-Geor"],
        main_score="ndcg_at_10",
        date=("2023-12-15", "2026-11-29"),
        domains=["Legal", "Written"],
        task_subtypes=["Article retrieval", "Question answering"],
        license="cc-by-4.0",
        annotations_creators="LM-generated and reviewed",
        dialect=[],
        sample_creation="LM-generated and verified",
        bibtex_citation=None,
    )
