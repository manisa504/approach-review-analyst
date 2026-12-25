# Technical plan: Approach Review Analyst on Azure

## Services
Changed on 2026-12-24. Manisha asked to use Azure only where it is needed, to keep the cost low, and to do the current work on her computer.

1. Gate 2 uses no cloud service. The MCP server, the sensor data and the detector run on this computer.
2. Azure AI Search is removed. The 3,940 ASRS reports fit in memory, and a BM25 word search in Python covers them.
3. The original list also named Container Apps, Azure OpenAI, Azure Machine Learning, Blob Storage, Cosmos DB, Entra ID, Key Vault and Application Insights. None of them is approved. Each one needs a written reason and Manisha's agreement before Gate 5.
4. Any Azure resource is written in Bicep, and the budget alert comes first.
5. architecture/approach.drawio still shows the original services. It will be updated when the list is settled.

## Azure services for Gate 5
Status: Manisha approved these five services, the region and the budget alert on 2026-12-25. No resource exists yet. She will be asked again before any paid resource is created.

The cloud part hosts the review page with the 100 stored Gate 4 cases. The detector, the agent and the model calls stay on Manisha's computer, so the deployment does not show the agent running on Azure.

| Service | Why it is needed | List price in East US 2 |
|---|---|---|
| Container Apps | Runs the review page and scales to zero when nobody uses it | 0 USD inside the monthly free grant of 180,000 vCPU seconds, 360,000 GiB seconds and 2 million requests |
| Container Registry, Basic | Holds the private container image | 0.1666 USD a day |
| Blob Storage | Keeps each analyst decision, because container storage is lost on restart | 0.0184 USD for each GB a month and 0.05 USD for each 10,000 writes. The records are under 1 MB. |
| Entra ID | Lets only chosen people sign in | Not checked yet |
| Log Analytics with Application Insights | Records requests and errors for the live checks | The first 5 GB a month are free, then 2.76 USD for each GB. Confirm that this covers Application Insights. |

Left out: Azure OpenAI, Azure Machine Learning, AI Search, Cosmos DB and Key Vault. The review page calls no model, and a few small records do not need a database.

1. Region: East US 2. Check in the account that every service is available there.
2. Budget: 10 USD a month, with email alerts. An Azure budget only sends alerts. It does not stop spending, and cost data can arrive 8 to 24 hours late. The teardown command is what ends the cost.
3. Account check on 2026-12-25: the subscription is an Azure free trial with its spending limit turned on. It holds no resources. East US 2 offers all five services. The code for the budget alert is infra/budget.bicep, and a preview of it passed.
4. Sign in: the code uses Microsoft's documented setup with no client secret, which returns only an ID token. On 2026-12-25 the deployed page sent a browser to the Microsoft sign in and refused a request with an invented name. A full sign in by Manisha is still to be tested.
5. Free trial accounts cannot use the registry's own build service at the moment, so the image is built on Manisha's computer.
6. The cloud copy asks for a decision but not for grades. The 50 hand grades stay on Manisha's computer.

Sources, read on 2026-12-25: the Azure retail prices API (prices.azure.com), and Microsoft's pages on Container Apps pricing, authentication and storage mounts, Azure Monitor pricing, and budgets.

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
