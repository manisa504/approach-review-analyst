# Gate 7 report: story page

Date: 2026-12-25. **Status: built and tested on the computer. Not published.** T704 and the pass condition need a push to GitHub, and that needs Manisha's approval.

This is a research demo and not an operational aviation tool.

## Result
1. site/index.html tells the project story in the order of specs/showcase.md. It opens with the analyst's problem and then gives the main result with its limit.
2. tests/test_gate7.py compares the main results on the page with the Gate 1, Gate 3 and Gate 4 JSON files.
3. In Chrome the page had no sideways scrolling at 1200 and 360 pixels, in light and dark mode. All images loaded.
4. The delivery diagram said that GitHub publishes the demo to Vercel. That was wrong, because the demo was deployed from the computer. The diagram is corrected.
5. A search of the Git history found no email address of a person, no key and no raw data file.

## What is missing
1. The video is not on the page. Gate 8 makes it.
2. The repository exists on GitHub and is private, so its link does not work for visitors yet. The first publishing run failed, because GitHub Pages is not turned on.
3. The pass condition is open: the public address must work in a private window.
4. The text in the diagrams is small on a phone. Each diagram opens at full size when it is selected.
