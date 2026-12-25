# Technical plan: Approach Review Analyst on Azure

## Services
Changed on 2026-12-24. Manisha asked to use Azure only where it is needed, to keep the cost low, and to do the current work on her computer.

1. Gate 2 uses no cloud service. The MCP server, the sensor data and the detector run on this computer.
2. Azure AI Search is removed. The 3,940 ASRS reports fit in memory, and a BM25 word search in Python covers them.
3. The original list also named Container Apps, Azure OpenAI, Azure Machine Learning, Blob Storage, Cosmos DB, Entra ID, Key Vault and Application Insights. None of them is approved. Each one needs a written reason and Manisha's agreement before Gate 5.
4. Any Azure resource is written in Bicep, and the budget alert comes first.
5. architecture/approach.drawio still shows the original services. It will be updated when the list is settled.

## Code layout
1. src/approach_review holds the Python package.
2. infra holds the Bicep code.
3. tests holds unit, contract and evaluation tests.
4. demo holds the public Vercel sandbox.
5. site holds the GitHub Pages story.
6. video holds the brief, script and narration code.

## Decisions to confirm before the first Azure resource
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
