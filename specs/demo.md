# Public demo: Approach Review Analyst

## What the visitor does
A review queue with six synthetic approaches. The visitor opens one, sees each sensor trace against its normal band, reads the draft with clickable citations, and approves or rejects it. One case shows the number checker blocking a wrong claim, and one shows a refusal.

## Data
Synthetic sensor traces written for the demo. They contain no NASA data. Manisha approved this on 2026-12-24. The demo uses synthetic traces because NASA lists no license for the real data.

## Rules
1. The app is static and built with React and Vite. It makes no network call after load.
2. A visible line says that this is a demo with synthetic sensor traces and that they are not real flights.
3. The first screen shows a working case, not a landing page.
4. The app works at 360 pixels wide.

## Deploy
1. Run "npm run build" in demo and test the result.
2. Run "npx vercel login" and sign in to Manisha's Vercel account.
3. Run "npx vercel --cwd demo" for a preview.
4. After GO, run "npx vercel --cwd demo --prod".
