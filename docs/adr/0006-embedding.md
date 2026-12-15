# 6. Power BI Embedded "app owns data" with the user's identity

Date: 2026-12-15. Status: accepted.

## Decision
- The web app (FastAPI + Tabler) gets an embed token from the Power BI REST API with a service principal, passing
  the signed-in user as the effective identity and the role (Executives or Market managers). Users need no Power BI licence.
- Sign-in through Entra ID in front of the app (Easy Auth header); a demo identity picker only with DEMO_MODE=1.
- Without Fabric configuration the app still shows KPIs from the Lakehouse with the same RLS.

## Consequences
- Embedding needs an F-SKU capacity (from F2 at list price ~$262/month; F64 for viewers without licences at scale).
