"""Gate 5 tests. They run on this computer and call no Azure service. The cases are the stored Gate 4 cases."""
import json
import threading
import urllib.error
import urllib.request
from types import SimpleNamespace

import pytest

from approach_review import cloud, desk, evidence

pytest.importorskip("azure.storage.blob")
from azure.core.exceptions import ResourceExistsError

pytestmark = pytest.mark.skipif(not (evidence.NORMAL.exists() and evidence.ASRS.exists() and desk.STORE.exists()),
                                reason="NASA files or stored cases are not prepared")
HOST, NAME = "page.example", "X-MS-CLIENT-PRINCIPAL-NAME"


class Container:
    """Stands in for the Blob Storage client and keeps its rule that a blob is not replaced."""

    def __init__(self):
        self.blobs = {}

    def upload_blob(self, name, data, overwrite):
        if name in self.blobs and not overwrite:
            raise ResourceExistsError("exists")
        self.blobs[name] = data

    def list_blobs(self, name_starts_with):
        return [SimpleNamespace(name=n) for n in self.blobs if n.startswith(name_starts_with)]

    def download_blob(self, name):
        return SimpleNamespace(readall=lambda: self.blobs[name])


@pytest.fixture(scope="module")
def folder(tmp_path_factory):
    path = tmp_path_factory.mktemp("cloud")
    cloud.bundle(desk.Store(), path)
    return path


@pytest.fixture
def reviews(folder, monkeypatch):
    monkeypatch.setattr(evidence, "sources", evidence.sources)
    monkeypatch.setattr(evidence, "ASRS", evidence.ASRS)
    yield cloud.load(folder)
    evidence.reports.cache_clear()


def first(reviews):
    return next(r["approach_id"] for r in reviews if "draft" in r)


def approve(store, approach_id, **change):
    return store.decide(**{"approach_id": approach_id, "decision": "approve", "reviewer": "Test Reviewer", **change})


def test_t501_bundle_shows_the_same_pages_as_this_computer(folder, monkeypatch):
    local = desk.Store()
    want = {q["approach_id"]: desk.page_case(local, q["approach_id"]) for q in local.queue()}
    monkeypatch.setattr(evidence, "sources", evidence.sources)
    monkeypatch.setattr(evidence, "ASRS", evidence.ASRS)
    store = cloud.CloudStore(cloud.load(folder), Container())
    skip = {"to_grade", "decision"}
    for i, page in want.items():
        got = desk.page_case(store, i)
        assert {k: v for k, v in got.items() if k not in skip} == {k: v for k, v in page.items() if k not in skip}
    evidence.reports.cache_clear()
    assert len(want) == 100


def test_t501_bundle_holds_no_nasa_label_and_no_grade(folder):
    text = (folder / "cases.json").read_text() + (folder / "places.csv").read_text()
    assert not {'"label"', '"nasa_label"', '"ai_grade"', '"grades"'} & set(text.replace(":", " ").replace(",", " ").split())


def test_fr_07_cloud_decision_survives_a_restart(reviews):
    container, i = Container(), first(reviews)
    assert approve(cloud.CloudStore(reviews, container), i)["saved"]
    again = cloud.CloudStore(reviews, container).decision(i)
    assert again["reviewer"] == "Test Reviewer" and again["original"] == again["final"] and again["time"]


def test_ac_02_cloud_decision_cannot_be_replaced_by_a_second_copy_of_the_page(reviews):
    container, i = Container(), first(reviews)
    one, two = cloud.CloudStore(reviews, container), cloud.CloudStore(reviews, container)
    approve(one, i)
    with pytest.raises(ValueError, match="already"):
        approve(two, i, decision="reject", reason="Late")
    assert json.loads(container.blobs[f"decisions/{i}.json"])["decision"] == "approve"
    assert two.decision(i) is None


def test_fr_07_cloud_checks_an_edited_number(reviews):
    i, store = first(reviews), cloud.CloudStore(reviews, Container())
    texts = [c["text"] for c in store.case(i)[0]["draft"]["claims"]]
    texts[0] += " It reached 999 knots."
    assert not approve(store, i, decision="edit", texts=texts, reason="Test")["saved"]


@pytest.fixture
def site(reviews):
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import SimpleSpanProcessor
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
    spans, provider = InMemorySpanExporter(), TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(spans))
    store = cloud.CloudStore(reviews, Container())
    server = desk.serve(store, 0, public=HOST, watch=cloud.watcher(provider.get_tracer("test")))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield SimpleNamespace(url=f"http://127.0.0.1:{server.server_address[1]}", store=store, spans=spans, id=first(reviews))
    server.shutdown()


def call(site, path, body=None, **headers):
    data = None if body is None else json.dumps(body).encode()
    headers = {"Host": HOST, NAME: "analyst@page.example"} | headers
    if data:
        headers["Content-Type"] = "application/json"
    try:
        with urllib.request.urlopen(urllib.request.Request(site.url + path, data, headers)) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


@pytest.mark.parametrize("path", ["/", "/api/me", "/api/queue", "/api/case/1"])
def test_t502_nothing_is_shown_without_sign_in(site, path):
    assert call(site, path, **{NAME: ""})[0] == 401


def test_t502_reviewer_is_the_signed_in_person_and_not_a_typed_name(site):
    status, _ = call(site, "/api/decide", {"approach_id": site.id, "decision": "approve", "reviewer": "Someone Else"},
                     Origin=f"https://{HOST}")
    assert status == 200 and site.store.decision(site.id)["reviewer"] == "analyst@page.example"


def test_t502_another_website_cannot_save(site):
    assert call(site, "/api/decide", {"approach_id": site.id, "decision": "approve"}, Origin="https://evil.example")[0] == 403
    assert site.store.decision(site.id) is None


def test_t502_telemetry_holds_the_route_and_no_personal_data(site):
    call(site, f"/api/case/{site.id}")
    call(site, "/analyst@page.example")
    import time
    time.sleep(0.2)
    spans = site.spans.get_finished_spans()
    assert [s.name for s in spans] == ["GET /api/case/{id}", "GET other"]
    assert [s.attributes["http.response.status_code"] for s in spans] == [200, 404]
    assert "analyst" not in "".join(s.to_json() for s in spans)
