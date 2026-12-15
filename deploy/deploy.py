"""Publish the Fabric items in fabric/ to a workspace with fabric-cicd (run by .github/workflows/deploy.yml).

Needs: an Entra ID app (service principal) with Contributor on the workspace, and Fabric tenant setting
"Service principals can use Fabric APIs". The Environment wheel is built first so notebooks can import contoso_lake.
"""

import argparse
import os
import pathlib
import shutil
import subprocess  # noqa: S404 - building our own wheel
import sys

from azure.identity import ClientSecretCredential
from fabric_cicd import FabricWorkspace, publish_all_items, unpublish_all_orphan_items

ROOT = pathlib.Path(__file__).resolve().parent.parent
ITEMS = ["Lakehouse", "Environment", "Notebook", "DataPipeline", "SemanticModel", "Report"]


def build_wheel() -> pathlib.Path:
    out = ROOT / "fabric/env_contoso.Environment/Libraries/CustomLibraries"
    for old in out.glob("*.whl"):
        old.unlink()
    subprocess.run([sys.executable, "-m", "pip", "wheel", "--no-deps", "-w", str(out), str(ROOT)], check=True)  # noqa: S603
    return next(out.glob("*.whl"))


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--environment", choices=["DEV", "PROD"], required=True)
    p.add_argument("--workspace-id", default=os.environ.get("FABRIC_WORKSPACE_ID"))
    a = p.parse_args()
    wheel = build_wheel()
    cred = ClientSecretCredential(os.environ["AZURE_TENANT_ID"], os.environ["AZURE_CLIENT_ID"], os.environ["AZURE_CLIENT_SECRET"])
    ws = FabricWorkspace(workspace_id=a.workspace_id, environment=a.environment, repository_directory=str(ROOT / "fabric"),
                         item_type_in_scope=ITEMS, token_credential=cred)
    publish_all_items(ws)
    unpublish_all_orphan_items(ws)
    print(f"published {', '.join(ITEMS)} to {a.environment} with {wheel.name}")
    shutil.rmtree(ROOT / "build", ignore_errors=True)


if __name__ == "__main__":
    main()
