# Gate 1 report: detector

Date: 2026-12-24. The numbers come from reports/gate1.json and reports/gate1_frozen.json, except for the error review, which is marked.

This is a research demo and not an operational aviation tool.

## Result
All detectors scored the same 12,217 test approaches from 330 days between October 2003 and September 2004. The test period was scored once.

| Detector | Macro F1 | 95% interval | False alarms per 1,000 | 95% interval |
|---|---|---|---|---|
| Fixed limits | 0.848 | 0.833 to 0.862 | 19.2 | 16.9 to 21.8 |
| Small trees (extra) | 0.886 | 0.873 to 0.898 | 14.9 | 12.8 to 17.0 |
| Logistic regression | 0.926 | 0.914 to 0.937 | 11.1 | 9.1 to 13.2 |
| LightGBM | 0.934 | 0.923 to 0.944 | 9.2 | 7.4 to 11.2 |

1. LightGBM beats fixed limits by 0.086 (95 percent interval 0.073 to 0.101).
2. **LightGBM is not clearly better than logistic regression.** The difference is 0.008 (95 percent interval -0.003 to 0.019), and that range includes zero.
3. LightGBM is the project's detector, because it had the best validation score before the test. Logistic regression is a reasonable simpler choice.

**Limit:** the labels come from NASA, and rules on the same variables probably produced them. These scores show how well a detector recovers NASA's labels. They do not show that it finds unsafe approaches.

## Scores by class

| Detector | Class | Precision | Recall | F1 | 95% interval for F1 |
|---|---|---|---|---|---|
| Fixed limits | Speed high | 0.738 | 0.828 | 0.780 | 0.751 to 0.808 |
| Fixed limits | Path high | 0.665 | 0.603 | 0.633 | 0.582 to 0.679 |
| Fixed limits | Flaps late | 1.000 | 0.994 | 0.997 | 0.991 to 1.000 |
| Small trees (extra) | Speed high | 0.764 | 0.875 | 0.816 | 0.792 to 0.840 |
| Small trees (extra) | Path high | 0.820 | 0.682 | 0.744 | 0.700 to 0.785 |
| Small trees (extra) | Flaps late | 1.000 | 0.994 | 0.997 | 0.991 to 1.000 |
| Logistic regression | Speed high | 0.860 | 0.923 | 0.890 | 0.869 to 0.909 |
| Logistic regression | Path high | 0.810 | 0.891 | 0.848 | 0.813 to 0.881 |
| Logistic regression | Flaps late | 0.994 | 0.955 | 0.974 | 0.957 to 0.990 |
| LightGBM | Speed high | 0.876 | 0.906 | 0.891 | 0.871 to 0.911 |
| LightGBM | Path high | 0.839 | 0.880 | 0.859 | 0.826 to 0.892 |
| LightGBM | Flaps late | 1.000 | 0.989 | 0.994 | 0.985 to 1.000 |

**Flaps late is not an achievement.** One fixed limit on flap position at 800 ft does as well as LightGBM or better, with an F1 of 0.997 against 0.994. Gate 0 showed that a simple rule reproduces this label. The models add value on speed high and path high only.

The fixed limits are: airspeed_at_1000ft >= 136.5, descent_at_600ft >= 180.4 (feet lost in the previous 10 seconds), and flap_position_at_800ft <= 3500 (raw sensor counts). Heights are measured above the altitude at the end of the window.

## What failed
1. **Calibration did not help.** The error on the test period rose from 0.0037 to 0.0060 for LightGBM, and from 0.0030 to 0.0075 for logistic regression. Both stay under one percentage point. The calibrated version is kept, because the rules were fixed before the test.
2. **The first training run used faulty labels.** Every approach by aircraft 657 in 2001 and 2002 is labeled speed high at normal speeds. Those models were discarded before any test scoring. See reports/gate0.md.
3. **The first saved models could not be reloaded outside the training script.** This is fixed.

## Error review of LightGBM
LightGBM got 198 of 12,217 test approaches wrong. This review came after scoring and changed nothing. The figures in points 2 to 4 come from the stored test predictions.

1. It flagged 68 nominal approaches as speed high and 45 as path high. It missed 51 speed high, 30 path high and 2 flaps late approaches.
2. 55 of the 119 mix ups between nominal and speed high lie within 3 knots of the fixed speed limit.
3. 60 errors had a stated probability above 0.9. A high probability is therefore not proof, and the analyst still has to check the evidence.
4. Examples by data_instance number in the NASA metadata file:
   1. 96435 is labeled speed high, but its speed at 1,000 ft was 123 knots, which is near the normal median. LightGBM called it nominal.
   2. 56910 is labeled nominal, but its glide slope deviation at 1,000 ft was 0.28, which is above the best simple path limit of 0.21. LightGBM called it path high.
   3. 98280 is labeled path high, but its glide slope deviation at 1,000 ft was close to zero. LightGBM called it nominal.

Some of these may be label errors in the NASA file. This project has no second source to prove that.

## Limits
1. The same aircraft fly in training and test, so the scores do not cover a new aircraft or aircraft type.
2. Validation rows chose the settings, the calibration and the decision weights. Validation scores in reports/gate1_frozen.json are therefore too high.
3. The features leave out airport, aircraft, date, course and heading.

## Decision for Manisha
Gate 1 meets its pass condition. Before Gate 2, decide the Azure region, the model names and the monthly budget.
