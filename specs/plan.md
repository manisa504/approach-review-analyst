# Technical plan: Approach Review Analyst on Azure

## Services
Container Apps, Azure OpenAI, AI Search, Azure Machine Learning, Blob Storage, Cosmos DB, Entra ID, Key Vault, Application Insights, Bicep.

## Code layout
1. src/approach_review holds the Python package.
2. infra holds the Bicep code.
3. tests holds unit, contract and evaluation tests.
4. demo holds the public Vercel sandbox.
5. site holds the GitHub Pages story.
6. video holds the brief, script and narration code.

## Decisions to confirm at the start of Gate 2
1. Record the cloud region and the model names that the account can use. Check them in the account, because names change.
2. Record a monthly budget limit chosen by Manisha.
3. Record the smallest service tier that passes the live checks.
4. Record why the chosen region was selected.

## Security
1. Services use managed identities or roles, not stored keys.
2. Each service has only the permissions that it needs.
3. Logs hold no secrets and no personal data.

## Teardown
One command removes every paid resource. Run it after the evidence and screenshots are saved, then check that nothing is left running.
