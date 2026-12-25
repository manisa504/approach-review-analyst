"""Run the review page on Azure with the stored Gate 4 cases. No detector, agent or model call runs there.

"python -m approach_review.cloud bundle" copies only what the page needs to data/cloud. The container runs this file without
an argument. Grading stays on Manisha's computer, so the cloud copy asks for a decision only.
"""
import json
import os
import shutil
import sys
from contextlib import contextmanager

import numpy as np
import pandas as pd

from approach_review import audit, desk, evidence

BUNDLE = audit.ROOT / "data" / "cloud"


def bundle(store, folder=BUNDLE):
    """Copy the queue, its 100 windows, the normal ranges and the crew reports that the drafts may cite."""
    folder.mkdir(parents=True, exist_ok=True)
    reviews = [store.case(q["approach_id"])[0] for q in store.queue()]
    ids = [r["approach_id"] for r in reviews]
    found = {c.removeprefix("asrs:") for r in reviews for a in r.get("attempts", []) for c in a["found"]}
    (folder / "cases.json").write_text(json.dumps(reviews))
    np.savez_compressed(folder / "windows.npz", ids=ids, x=np.stack([evidence.window(i) for i in ids]))
    evidence.sources()[1].loc[ids, ["arrival_airport", "arrival_runway"]].to_csv(folder / "places.csv", index_label="approach_id")
    shutil.copy(evidence.NORMAL, folder / "normal.npz")
    d = pd.read_csv(evidence.ASRS, header=[0, 1], dtype=str)
    d[d.iloc[:, 0].isin(found)].to_csv(folder / "reports.csv", index=False)


class Windows(dict):
    def __len__(self):
        return max(self) + 1


def load(folder=BUNDLE):
    """Point the evidence code at the bundle and return the stored reviews."""
    w = np.load(folder / "windows.npz")
    normal = np.load(folder / "normal.npz")
    places = pd.read_csv(folder / "places.csv", index_col=0, dtype={"arrival_runway": str})
    held = Windows(zip(w["ids"].tolist(), w["x"])), places, {k: normal[k] for k in normal.files}, None
    evidence.sources = lambda: held
    evidence.ASRS = folder / "reports.csv"
    evidence.reports.cache_clear()
    return json.loads((folder / "cases.json").read_text())


class CloudStore(desk.Store):
    """Each decision is one blob. The page also holds a copy in memory, which it reads again at every start."""

    def __init__(self, reviews, container):
        super().__init__(":memory:")
        self.container = container
        for review in reviews:
            self.add(review)
        for blob in container.list_blobs(name_starts_with="decisions/"):
            super().write(json.loads(container.download_blob(blob.name).readall()))

    def write(self, record):
        from azure.core.exceptions import ResourceExistsError
        try:
            self.container.upload_blob(f"decisions/{record['approach_id']}.json", json.dumps(record), overwrite=False)
        except ResourceExistsError:
            raise ValueError("This approach already has a stored decision.") from None
        super().write(record)


def watcher(tracer):
    """Record the method, the route and the result of each request. Leave out names, addresses and text."""
    from opentelemetry.trace import SpanKind, StatusCode

    @contextmanager
    def watch(method, route):
        with tracer.start_as_current_span(f"{method} {route}", kind=SpanKind.SERVER) as span:
            seen = {"code": 500}
            try:
                yield seen
            finally:
                for k, v in {"http.request.method": method, "http.route": route, "url.path": route, "url.scheme": "https",
                             "http.response.status_code": seen["code"]}.items():
                    span.set_attribute(k, v)
                if seen["code"] >= 500:
                    span.set_status(StatusCode.ERROR)
    return watch


def main():
    from azure.identity import ManagedIdentityCredential
    from azure.monitor.opentelemetry import configure_azure_monitor
    from azure.storage.blob import ContainerClient
    from opentelemetry import trace
    credential = ManagedIdentityCredential(client_id=os.environ["AZURE_CLIENT_ID"])
    configure_azure_monitor(connection_string=os.environ["APPLICATIONINSIGHTS_CONNECTION_STRING"], credential=credential)
    container = ContainerClient(os.environ["STORAGE_URL"], "reviews", credential=credential)
    desk.serve(CloudStore(load(), container), 8080, public=os.environ["PUBLIC_HOST"],
               watch=watcher(trace.get_tracer("approach_review"))).serve_forever()


if __name__ == "__main__":
    if sys.argv[1:] == ["bundle"]:
        bundle(desk.Store())
    else:
        main()
