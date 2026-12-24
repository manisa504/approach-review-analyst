# Data: Approach Review Analyst

## NASA DASHlink four class approach data
Source: https://c3.ndc.nasa.gov/dashlink/resources/1018/

About 99,000 real regional jet approaches. Each is a 160 second window of 20 recorded variables, labeled normal, speed high, path high, or flaps late. The main file is 1.6 GB.

Terms and limits: The page lists the license as N/A. Link to it and do not republish it. The Apache License 2.0 of this repository covers the project code and not this data.

### Download steps
1. Try the NASA page above first. On 2026-12-24 the NASA server did not answer from this computer.
2. If it does not answer, use the Internet Archive copies below. They are captures of the same NASA addresses.
3. Save the files in data/raw with their original names, then compare the checksums.

| File | Internet Archive capture |
|---|---|
| DASHlink_full_fourclass_raw_comp.npz | https://web.archive.org/web/20260426172441id_/https://c3.ndc.nasa.gov/dashlink/static/media/dataset/DASHlink_full_fourclass_raw_comp.npz |
| DASHlink_full_fourclass_raw_meta.csv | https://web.archive.org/web/20250602160955id_/https://c3.ndc.nasa.gov/dashlink/static/media/dataset/DASHlink_full_fourclass_raw_meta.csv |
| DASHlink_full_data_documentation.pdf | https://web.archive.org/web/20260427195548id_/https://c3.ndc.nasa.gov/dashlink/static/media/dataset/DASHlink_full_data_documentation.pdf |

| File | Bytes | SHA 256 |
|---|---|---|
| DASHlink_full_fourclass_raw_comp.npz | 1,759,319,547 | c5807fe88e34b838e669d385e50e967c14032c0843c8b3cf915642480393d6a2 |
| DASHlink_full_fourclass_raw_meta.csv | 4,101,030 | aa464d2badc19553cea0cda419cb2c31277f9520728ace13a6278714b37bdc2e |
| DASHlink_full_data_documentation.pdf | 435,573 | b4d607b71c0333f23b0f17fb17ba331c773601ec1e1b6218994dbfad2b5890fa |

NASA does not publish checksums. These values prove that a later download is the same file that this audit used. They do not prove that NASA made it.

### Variables
Names and units are copied from the NASA documentation PDF. Each window has 160 steps of one second.

| Index | Name | Unit in the PDF |
|---|---|---|
| 0 | AILERON POSITION LH | Degree |
| 1 | AILERON POSITION RH | Degree |
| 2 | CORRECTED ANGLE OF ATTACK | Degree |
| 3 | BARO CORRECT ALTITUDE LSP | Feet |
| 4 | COMPUTED AIRSPEED LSP | Knots |
| 5 | SELECTED COURSE | Degree |
| 6 | DRIFT ANGLE | Degree |
| 7 | ELEVATOR POSITION LEFT | Degree |
| 8 | T.E. FLAP POSITION | Discrete |
| 9 | GLIDESLOPE DEVIATION | Percentage |
| 10 | SELECTED HEADING | Degree |
| 11 | LOCALIZER DEVIATION | Percentage |
| 12 | CORE SPEED AVG | Percentage |
| 13 | TOTAL PRESSURE LSP | Millibar |
| 14 | PITCH ANGLE LSP | Degree |
| 15 | ROLL ANGLE LSP | Degree |
| 16 | RUDDER POSITION | Degree |
| 17 | TRUE HEADING LSP | Degree |
| 18 | VERTICAL ACCELERATION | G |
| 19 | WIND SPEED | Knots |

The recorded values do not always match these units. Flap position holds raw counts up to 3,766, and aileron position is not centered on zero. See reports/gate0.md.

The PDF describes core speed as the "low-pressure compressor component of the four engines". This project quotes that wording and has not confirmed it.

### Label definitions
The PDF gives only class numbers: 0 nominal, 1 speed high, 2 path high, 3 flaps late setting. It does not say how a label was assigned.

The dataset's authors describe the method in a paper on a smaller set from the same source, with the same four classes (Memarzadeh, Matthews and Templin, https://ntrs.nasa.gov/citations/20205009941). They write that the series "are analyzed by domain experts, which derive threshold-based rules post-flight to flag known events and create labels".

1. Speed high: "computed airspeed being above a threshold during approach".
2. Path high: "the glide slope and path of descent for landing is flagged as being high".
3. Flaps late: "the flaps are deployed late during approach to landing".

The paper does not publish the threshold values. This project assumes that the 99,837 row file used the same method, because the class names and source match. NASA does not state that directly.

### Metadata
The CSV has data_instance, flight_record, departure_airport, departure_runway, arrival_airport, arrival_runway and label. The flight record looks like a 3 digit aircraft number and a date and time. NASA does not document that format, so this project calls it an assumption.

## NASA ASRS incident reports
Source: https://asrs.arc.nasa.gov/search/database.html

Voluntary reports from pilots, controllers and mechanics, exported as CSV from a search.

Export to use: every report with the anomaly "Unstabilized Approach", which the ASRS coding form lists under "Inflight Event/Encounter" (https://asrs.arc.nasa.gov/docs/dbol/ASRS_CodingTaxonomy.pdf). Set no other filter. If the search returns more than 10,000 reports, split it by date. Save the files as data/raw/asrs_unstabilized_approach_1.csv, then _2.csv and so on.

Terms and limits: NASA does not verify the reports. Label them as unverified everywhere.

Export limit: 10,000 reports per download, as the ASRS page states. The export is manual.

Manisha exported data/raw/asrs_unstabilized_approach_1.csv on 2026-12-24.

| Measure | Value |
|---|---|
| Reports | 3,940, all with the anomaly "Unstabilized Approach" |
| Repeated report numbers | 0 |
| Reports with no narrative | 0 |
| Report dates | 1998-11 to 2026-09 |
| Bytes | 12,672,919 |
| SHA 256 | 8e7f79d70a504980a7c12176a209d612c95d2f393921acc82fc9a3bfe3d4734f |

The file has two header rows.

## Main limit
The labels may come from fixed limits on the same variables. If the audit shows that, a high model score only means the model relearned those limits. The story should then lead with trustworthy explanations.

Put downloads in data/raw. Git ignores that folder.
