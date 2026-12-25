# Gate 6 report: public demo

Date: 2026-12-25. **Status: built and tested on this computer. It is not online yet, because Manisha has to approve the deploy.**

This is a research demo and not an operational aviation tool.

## Result
1. The demo shows a review queue with six synthetic approaches. They are not real flights and hold no NASA data.
2. Each number in a draft is a button. It shows the reading behind the number and marks it on the chart.
3. In DEMO 4, the number checker blocks a draft with a wrong number and then passes the second attempt. In DEMO 5, the system refuses because a sensor is frozen.
4. The number checker runs in the browser. The drafts were written by a script for the demo, and no AI model runs on the page. The page says so.

## Checks in Chrome
The production files were served on this computer with the headers from demo/vercel.json.

| Check | 1200 px, light | 360 px, light | 1200 px, dark |
|---|---|---|---|
| Content wider than the screen | None | None | None |
| Console messages | 0 | 0 | 0 |
| Requests to another site | 0 | 0 | 0 |
| Approve a draft with the keyboard only | Works | Works | Works |
| Read the chart with the arrow keys | Works | Works | Works |

The security policy in demo/vercel.json also blocks network calls from the page after it loads.

## Limits
1. The normal bands are invented for the demo. They are not the bands from the NASA data.
2. The demo has no crew reports. The project itself uses them.
3. It was tested in Chrome only, and not with a screen reader.

## What is still open
1. T604: Manisha approves the deploy.
2. T605: the live address goes into README.md.
