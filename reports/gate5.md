# Gate 5 report: Azure deployment

Date: 2026-12-25. **Status: closed. The page ran on Azure, was tested, and was deleted the same day.** The numbers are in reports/gate5.json.

This is a research demo and not an operational aviation tool.

## Result
1. The review page ran on Azure with the 100 stored Gate 4 cases. **The detector, the agent and the model calls did not run on Azure.** They ran on Manisha's computer.
2. Manisha signed in and stored 12 decisions. Each one was saved as a file in Blob Storage with the reviewer and the time.
3. **The first launch had a security fault.** The page was online for a short time before Azure turned the sign in on. A test request with an invented name read the queue in that time. No decision had been stored then.
4. The launch now keeps the page offline until the sign in is in place. After the change, 6 of 6 requests with an invented name were refused.
5. The teardown removed everything except the free budget alert. A separate check found 0 resource groups, 0 resources and 0 sign in records.

## Services

| Service | Use |
|---|---|
| Container Apps | Ran the page, and shut it down when nobody used it |
| Container Registry | Held the container image |
| Blob Storage | Held the decisions |
| Entra ID | Allowed one assigned person to sign in, with no client secret |
| Application Insights and Log Analytics | Recorded the route and the result of each request |

The registry, the storage account and Application Insights refused stored keys. The page used a managed identity.

## Live checks

| Check | Result |
|---|---|
| A browser with no sign in | Sent to the Microsoft sign in page |
| Plain HTTP | Redirected to HTTPS |
| A request with an invented name, after the fix | Refused, 6 of 6 |
| Sign in by the assigned person | Worked |
| Saving a decision | 12 stored |
| Requests in Application Insights | Recorded, with no exception |

## Limits
1. No second person tried to sign in. The setting that allows only assigned people was read from Entra ID, but not tested with another account.
2. The new launch order was tested on the existing deployment. It was not tested on an empty subscription.
3. Nobody measured the page under load.
4. Azure had not reported a cost yet, because its cost data arrives late. The estimate before the launch was about 0.17 USD a day.
5. Deleting the hosting environment took about 25 minutes.
6. The request logs, the decisions and the screenshots stay on Manisha's computer, because the decisions hold her email address.

## How to repeat this gate
See infra/README.md. The command "scripts/cloud.sh up" costs money, and "scripts/cloud.sh down" deletes everything except the budget alert.
