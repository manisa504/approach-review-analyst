# Gate 7 report: story page

Date: 2026-12-25. **Status: closed.** The page is online at https://manisa504.github.io/approach-review-analyst/, and the repository is public. Manisha made the repository public and approved the publication.

This is a research demo and not an operational aviation tool.

## Result
1. site/index.html tells the project story in the order of specs/showcase.md. It opens with the analyst's problem and then gives the main result with its limit.
2. tests/test_gate7.py compares the main results on the page with the Gate 1, Gate 3 and Gate 4 JSON files.
3. In Chrome the page had no sideways scrolling at 1200 and 360 pixels, in light and dark mode. All images loaded.
4. The first demo deployment came from the computer. Vercel was later connected to the GitHub repository, as the delivery diagram shows, and it builds the demo folder on each push to main.
5. A search of the Git history found no email address of a person, no key and no raw data file.

## Live checks
The checks used a browser with no login.

| Check | Result |
|---|---|
| The page opens | Yes |
| Images load, at 1200 and 360 pixels | Yes |
| Sideways scrolling | None |
| Links to the demo, the repository, the diagrams and ASRS | All answered |
| Link to NASA's data page | No answer from this computer |

## What failed or is missing
1. NASA's server did not answer. It has not answered from this computer since Gate 0. The page now also links to a copy in the Internet Archive.
2. The first publishing run failed, because GitHub Pages was not turned on yet. The second run worked.
3. The video is not on the page. Gate 8 makes it.
4. GitHub skips most tests, because it does not have the NASA data. A green test run there covers only a small part of the project.
5. The text in the diagrams is small on a phone. Each diagram opens at full size when it is selected.
