import importlib

import pytest
import respx
from fastapi.testclient import TestClient

from exec_app import ask, embed


@pytest.fixture()
def client(gold, monkeypatch):
    monkeypatch.setenv("GOLD_PARQUET", str(gold))
    monkeypatch.setenv("DEMO_MODE", "1")
    import exec_app.main as m

    importlib.reload(m)
    return TestClient(m.app), m


def test_identity_required_and_unknown_user_forbidden(client):
    c, _ = client
    assert c.get("/api/me").status_code == 401
    assert c.get("/api/me", headers={"X-Demo-User": "stranger@contoso.example"}).status_code == 403


def test_kpis_follow_rls(client):
    c, _ = client
    ceo = c.get("/api/kpis", headers={"X-Demo-User": "ceo@contoso.example"}).json()
    de = c.get("/api/kpis", headers={"X-Demo-User": "manager.de@contoso.example"}).json()
    assert [y["sales"] for y in ceo["years"]] == [500.0, 2300.0]
    assert [y["sales"] for y in de["years"]] == [500.0]
    assert all(m["market"] == "Germany" for m in de["by_market"])          # never another market
    assert [m["market"] for m in ceo["by_market"]] == ["United States"]      # last full year (2023) in the fixture


class StubWriter:
    def __init__(self, sql, explanation="stub"):
        self.sql, self.explanation = sql, explanation

    def write(self, question):
        return ask.Answer(sql=self.sql, explanation=self.explanation)


def test_ask_runs_guarded_sql_with_the_users_rls(client):
    c, m = client
    m._writer = StubWriter("select sum(SalesAmount) as sales from fact_sales")
    r = c.post("/api/ask", json={"question": "total sales?"}, headers={"X-Demo-User": "manager.us@contoso.example"}).json()
    assert r["rows"] == [[2300.0]] and "CountryCode IN ('US')" in r["sql"]


def test_ask_rejects_malicious_sql_from_the_model(client):
    c, m = client
    m._writer = StubWriter("select * from read_csv('/etc/passwd')")
    r = c.post("/api/ask", json={"question": "anything"}, headers={"X-Demo-User": "ceo@contoso.example"})
    assert r.status_code == 422 and "read_csv" in r.json()["detail"]


def test_ask_without_a_key_says_so(client, monkeypatch):
    c, m = client
    m._writer = None
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    r = c.post("/api/ask", json={"question": "total sales?"}, headers={"X-Demo-User": "ceo@contoso.example"})
    assert r.status_code == 503


@respx.mock
def test_embed_token_carries_the_rls_identity():
    cfg = embed.EmbedConfig("t", "c", "s", "ws1", "rep1")
    respx.get("https://api.powerbi.com/v1.0/myorg/groups/ws1/reports/rep1").respond(json={"datasetId": "ds1", "embedUrl": "https://app.powerbi.com/x"})
    gen = respx.post("https://api.powerbi.com/v1.0/myorg/GenerateToken").respond(json={"token": "H4sI...", "expiration": "2026-12-15T10:00:00Z"})
    import httpx

    with httpx.Client() as http:
        out = embed.embed_info(cfg, "manager.de@contoso.example", ["DE"], http, token="aad")
    body = __import__("json").loads(gen.calls[0].request.content)
    assert body["identities"] == [{"username": "manager.de@contoso.example", "roles": ["Market managers"], "datasets": ["ds1"]}]
    assert out["roles"] == ["Market managers"] and out["embedUrl"].startswith("https://app.powerbi.com")


def test_embed_off_without_config(client, monkeypatch):
    c, _ = client
    for k in ["PBI_TENANT_ID", "PBI_CLIENT_ID", "PBI_CLIENT_SECRET", "PBI_WORKSPACE_ID", "PBI_REPORT_ID"]:
        monkeypatch.delenv(k, raising=False)
    assert c.get("/api/embed", headers={"X-Demo-User": "ceo@contoso.example"}).status_code == 404


class FakeMsal:
    def __init__(self, result):
        self.result = result

    def acquire_token_for_client(self, scopes):
        assert scopes == ["https://analysis.windows.net/powerbi/api/.default"]
        return self.result


def test_aad_token_errors_are_explicit():
    cfg = embed.EmbedConfig("t", "c", "s", "w", "r")
    assert embed.aad_token(cfg, FakeMsal({"access_token": "x"})) == "x"
    with pytest.raises(RuntimeError, match="invalid_client"):
        embed.aad_token(cfg, FakeMsal({"error": "invalid_client", "error_description": "bad secret"}))
