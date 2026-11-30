# Evaluate georgian-e5-small on the task with mteb itself (the check before opening the MTEB pull request).
import sys
import mteb
sys.path.insert(0, ".")
from georgian_legal_retrieval import GeorgianLegalRetrieval

model = mteb.get_model("nkatsitadze/georgian-e5-small")
res = mteb.evaluate(model, tasks=[GeorgianLegalRetrieval()], overwrite_strategy="always")
for r in res:
    s = r.scores["test"][0]
    print({k: round(s[k], 4) for k in ("ndcg_at_10", "recall_at_5", "recall_at_20", "mrr_at_10") if k in s})
