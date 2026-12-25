# GitHub Pages story: Approach Review Analyst

1. Open with the flight safety analyst's problem in plain words.
2. Show the main measured result and its limit together.
3. Embed the two minute film with captions. It joins the Blender explainer and the one minute project video.
4. Link to the Vercel demo.
5. Show the nine diagrams from architecture/approach.drawio: decisions, system, Azure resources, information flow, data lifecycle, identity and access, one review in sequence, launch and teardown, and delivery. architecture/diagrams.py writes the file and exports the pictures.
6. List each requirement, how it was built and what happened.
7. Show the comparison with the baselines, including any that won.
8. Explain three design decisions and what each one cost.
9. List what did not work.
10. Credit every data source. Do not imply endorsement by any agency or employer.

Label every AI generated picture on the page. The README tells the same story in the same order, with pictures from the page.

Set Settings, Pages, Source to GitHub Actions once. The workflow then publishes the site folder on each push to main.
