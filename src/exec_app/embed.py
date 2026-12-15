"""Power BI Embedded, "app owns data": a service principal gets an embed token for one report, with an effective identity
so the Market managers RLS applies to the signed-in user. Needs PBI_TENANT_ID, PBI_CLIENT_ID, PBI_CLIENT_SECRET,
PBI_WORKSPACE_ID, PBI_REPORT_ID (the user's Fabric capacity and Entra app); absent -> embedding is off."""

import os
from dataclasses import dataclass

import httpx

API = "https://api.powerbi.com/v1.0/myorg"
SCOPE = ["https://analysis.windows.net/powerbi/api/.default"]


@dataclass
class EmbedConfig:
    tenant: str
    client_id: str
    secret: str
    workspace: str
    report: str

    @classmethod
    def from_env(cls) -> "EmbedConfig | None":
        keys = ["PBI_TENANT_ID", "PBI_CLIENT_ID", "PBI_CLIENT_SECRET", "PBI_WORKSPACE_ID", "PBI_REPORT_ID"]
        vals = [os.environ.get(k) for k in keys]
        return cls(*vals) if all(vals) else None


def aad_token(cfg: EmbedConfig, msal_app=None) -> str:
    import msal

    app = msal_app or msal.ConfidentialClientApplication(cfg.client_id, authority=f"https://login.microsoftonline.com/{cfg.tenant}",
                                                         client_credential=cfg.secret)
    r = app.acquire_token_for_client(scopes=SCOPE)
    if "access_token" not in r:
        raise RuntimeError(f"Entra ID token failed: {r.get('error')}: {r.get('error_description')}")
    return r["access_token"]


def embed_info(cfg: EmbedConfig, upn: str, markets: list[str] | None, http: httpx.Client, token: str) -> dict:
    h = {"Authorization": f"Bearer {token}"}
    report = http.get(f"{API}/groups/{cfg.workspace}/reports/{cfg.report}", headers=h)
    report.raise_for_status()
    rep = report.json()
    identity = {"username": upn, "roles": ["Executives"] if markets is None else ["Market managers"], "datasets": [rep["datasetId"]]}
    body = {"datasets": [{"id": rep["datasetId"]}], "reports": [{"id": cfg.report}], "identities": [identity], "lifetimeInMinutes": 60}
    t = http.post(f"{API}/GenerateToken", headers=h, json=body)
    t.raise_for_status()
    return {"reportId": cfg.report, "embedUrl": rep["embedUrl"], "token": t.json()["token"], "expiration": t.json()["expiration"],
            "roles": identity["roles"]}
