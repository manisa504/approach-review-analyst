# Gate 6 report: public demo

Date: 2026-12-25. **Status: closed. The demo is online at https://approach-review-analyst.vercel.app.**

This is a research demo and not an operational aviation tool.

## Result
1. The demo shows a review queue with six synthetic approaches. They are not real flights and hold no NASA data.
2. Each number in a draft is a button. It shows the reading behind the number and marks it on the chart.
3. In DEMO 4, the number checker blocks a draft with a wrong number and then passes the second attempt. In DEMO 5, the system refuses because a sensor is frozen.
4. The number checker runs in the browser. The drafts were written by a script for the demo, and no AI model runs on the page. The page says so.

## Checks in Chrome
The checks ran on this computer first and then on the live address, in a new browser with no login. Both gave the same result.

| Check | 1200 px, light | 360 px, light | 1200 px, dark |
|---|---|---|---|
| Content wider than the screen | None | None | None |
| Console messages | 0 | 0 | 0 |
| Requests to another site | 0 | 0 | 0 |
| Approve a draft with the keyboard only | Works | Works | Works |
| Read the chart with the arrow keys | Works | Works | Works |

The security policy in demo/vercel.json also blocks network calls from the page after it loads.

## Deploy
Manisha approved a preview first and then the public address. Vercel makes the first deployment of a new project public at once, so there was no preview. The live checks ran straight after it, and they passed.

## Limits
1. The normal bands are invented for the demo. They are not the bands from the NASA data.
2. The demo has no crew reports. The project itself uses them.
3. It was tested in Chrome only, and not with a screen reader.
