"""scrape → dedupe → classify → store. Owner: Person A (Fares).

TODO (A): call each scraper in src/scraping/, dedupe, then for each offer:
    domain, conf = predict(offer["title"], offer["description"])
and upsert into data/jobs.db (see docs/DATA_CONTRACT.md).
"""
from src.ml.predict import predict  # noqa: F401  (B's interface)


def main() -> None:
    raise NotImplementedError("Person A: implement the pipeline")


if __name__ == "__main__":
    main()
