# Azure deployment

This is a research demo and not an operational aviation tool. Azure hosts the review page with the 100 stored Gate 4 cases. The detector and the agent do not run there.

1. budget.bicep creates the budget alert. Run it before anything else.
2. main.bicep creates the rest. It uses base.bicep for the registry, storage, logs and identity, and page.bicep for the page and its sign in.
3. "scripts/cloud.sh preview" lists the resources and creates nothing. It cannot show the four sign in records in Entra ID.
4. "scripts/cloud.sh up" builds the image on this computer, sends it to the registry and starts the page. It costs money. Docker must be running.
5. "scripts/cloud.sh down" deletes everything except the budget alert, which is free. It then prints what is left.

To update the Python packages, edit requirements.in and run: uv pip compile infra/requirements.in --python-version 3.12 --python-platform x86_64-manylinux_2_28 --generate-hashes -o infra/requirements.txt

## Security
1. The registry, the storage account and Application Insights refuse stored keys. The page uses a managed identity with one role on each.
2. The sign in uses an ID token and stores no client secret. Only one assigned person can sign in.
3. The reviewer's name comes from the sign in and not from the page. The storage account holds that name with each decision.
4. The telemetry that the page writes holds the route and the result of a request, and no name or text.
5. On the first launch, on 2026-12-25, the page was online for a short time before Azure turned the sign in on. A test request with an invented name read the queue in that time. No decision was stored. The script now keeps the page off the internet until the sign in is in place, then tests it with an invented name and takes it offline if that request gets in.
