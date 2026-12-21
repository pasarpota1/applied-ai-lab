# Contract field extraction

Convert two fictional, labeled contract summaries into JSON. The goal is to show which values a reviewer can trace to a source line and which need attention. Run from this folder with Python 3.10+.

    python extract.py clean
    python extract.py conflict
    python -m unittest discover

The [clean example](clean.txt) produces supplier, customer, effective date, renewal date and payment days. Payment terms on line 6 become the integer 30.

The [conflict example](conflict.txt) omits the customer, places renewal before the effective date and specifies two different payment periods. The output flags each issue, sets the three affected values to `null` and retains both line numbers for the payment terms.

This is a deterministic parser for the two supplied text fixtures. It accepts ISO calendar dates and Net N payment terms. Unknown lines trigger review. It does not use OCR, an LLM or a cloud service. Use synthetic examples only. The marker at the start is a format check and cannot establish that a document is safe to share.
