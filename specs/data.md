# Data: Approach Review Analyst

## NASA DASHlink four class approach data
Source: https://c3.ndc.nasa.gov/dashlink/resources/1018/

About 99,000 real regional jet approaches. Each is a 160 second window of 20 recorded variables, labeled normal, speed high, path high, or flaps late. The main file is 1.6 GB.

Terms and limits: The page lists the license as N/A. Link to it and do not republish it.

SHA 256 of the downloaded file: to be recorded at Gate 0.

## NASA ASRS incident reports
Source: https://asrs.arc.nasa.gov/search/database.html

Voluntary reports from pilots, controllers and mechanics, exported as CSV from a search. Export approach and landing reports.

Terms and limits: NASA does not verify the reports. Label them as unverified everywhere.

SHA 256 of the downloaded file: to be recorded at Gate 0.

## Main limit
The labels may come from fixed limits on the same variables. If the audit shows that, a high model score only means the model relearned those limits. The story should then lead with trustworthy explanations.

Put downloads in data/raw. Git ignores that folder.
