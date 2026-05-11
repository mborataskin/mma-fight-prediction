# MMA Fight Result Prediction

An end-to-end machine learning portfolio project that predicts UFC fight outcomes from historical fighter performance data. The project covers web scraping, data cleaning, matchup-level feature engineering, chronological model validation, model evaluation, and a Tableau dashboard for exploring predictions.

## Project Snapshot

| Area | Summary |
|---|---|
| Goal | Predict whether Fighter A or Fighter B wins a UFC fight |
| Data Source | UFCStats data collected with a Selenium scraper |
| Modeling Dataset | 1,935 fights and 486 columns |
| Model Features | 476 numeric features |
| Model | XGBoost classifier |
| Validation Method | Chronological train/test split |
| Test Period | 2023-01-14 to 2026-04-04 |
| Test Accuracy | 72.49% |
| ROC-AUC | 0.7843 |
| High-Confidence Accuracy | 91.30% on 92 fights |

## Business Question

Can historical fighter performance data be used to predict future MMA fight outcomes with useful accuracy?

This project treats fight prediction as a supervised classification problem. The model uses past fighter records, striking metrics, grappling metrics, physical attributes, recent momentum, and matchup differences to estimate each fighter's win probability.

## Data Pipeline

The project starts with scraped UFCStats data and transforms it into a model-ready matchup dataset.

1. Scrape fighter and fight-level statistics from UFCStats.
2. Store raw fighter-fight rows.
3. Clean dates, fighter attributes, fight results, weight classes, and missing values.
4. Convert fighter-level rows into one row per fight matchup.
5. Engineer career, recent-form, matchup, and differential features.
6. Train and evaluate an XGBoost model using chronological validation.
7. Export CSV and PNG outputs for Tableau and portfolio reporting.

### Raw Scraped Data

The raw dataset contains one row per fighter per fight, including fighter information, opponent information, fight result, method, striking, takedowns, submissions, reversals, and control time.

Raw data collection summary:

- 137 individual UFCStats fighter pages scraped
- 2,023 unique fights collected
- 982 fighter profiles represented
- 4,046 fighter-fight rows and 31 columns in the raw dataset

The full raw workbook is kept private. The screenshots below show the raw data structure without requiring the full Excel file to be shared.

Public scraper overview:

```text
01_source_pipeline/01_scraper/selenium_scraper/scraper_workflow.py
```

![Raw scraped UFCStats data preview 1](04_assets/readme/raw_data_image_01.png)

![Raw scraped UFCStats data preview 2](04_assets/readme/raw_data_image_02.png)

### Model-Ready Dataset

The final modeling dataset uses one row per fight matchup. Each row contains Fighter A features, Fighter B features, and matchup difference features.

After cleaning and feature engineering, the final modeling dataset contained **1,935 fights** with a balanced target: **50% Fighter A wins** and **50% Fighter B wins**. This balance makes the classification problem fairer because the model cannot benefit from a side-selection bias.

The dataset has **486 total columns**, with **476 numeric features** used by the model after identifiers, dates, names, and the target column are removed. All fighter-stat features are built from information available **before the specific fight**, so each row represents what the model could have known at prediction time.

The full model-ready CSV is kept private. The screenshots below show the modeling dataset structure while protecting the full engineered feature table.

Public feature-engineering walkthrough:

```text
01_source_pipeline/03_df_setup/feature_engineering_walkthrough.ipynb
```

![Model-ready matchup dataset preview 1](04_assets/readme/model_ready_dataset_01.png)

![Model-ready matchup dataset preview 2](04_assets/readme/model_ready_dataset_02.png)

![Model-ready matchup dataset preview 3](04_assets/readme/model_ready_dataset_03.png)

## Feature Engineering

The modeling dataset includes features across several fight-performance categories:

| Feature Group | Examples |
|---|---|
| Record / Outcome | win rate, total wins, finish rate, method-specific win/loss rates |
| Total Striking | total strikes landed/attempted, total striking accuracy, total striking defense, total striking pace |
| Significant Striking | significant strikes landed/attempted, significant striking accuracy, defense, absorbed volume |
| Takedowns | takedowns landed/attempted, takedown accuracy, takedown defense, takedown pressure |
| Submissions | submission attempts, submission success, submission vulnerability, submission threat |
| Control / Position | control time, control absorbed, positional dominance |
| Power / Durability | knockdowns, knockdowns absorbed, power-vs-chin indicators |
| Experience / Time | past fights, career duration, average fight duration |
| Momentum | recent form and momentum index |
| Physical | age, height, reach differences |
| Fight Context | weight class, title fight flag, scheduled rounds |

The main strength of the project is the model-ready dataset design: raw fight records were converted into structured matchup rows, then expanded with carefully chosen features that reflect how MMA matchups are usually evaluated, such as record quality, striking, grappling, control, finishing ability, durability, momentum, and physical context.

## Modeling Approach

The target variable is `A_won`, where:

- `1` means Fighter A won.
- `0` means Fighter B won.

The final model uses an XGBoost classifier trained on older fights and tested on future fights. This chronological split is more realistic than a random split because it simulates how the model would perform when predicting upcoming events.

Public modeling results walkthrough:

```text
02_modelling/notebooks/model_results_walkthrough.ipynb
```

| Period | Date Range | Fights |
|---|---:|---:|
| Training | 2001-05-04 to 2022-12-17 | 1,546 |
| Test | 2023-01-14 to 2026-04-04 | 389 |

## Model Performance

| Metric | Result |
|---|---:|
| Train Accuracy | 79.75% |
| Test Accuracy | 72.49% |
| Generalization Gap | 7.26 percentage points |
| ROC-AUC | 0.7843 |
| Precision Macro | 72.49% |
| Recall Macro | 72.47% |
| F1 Macro | 72.48% |

The model correctly predicted 282 of 389 chronological test fights. Prediction confidence was also meaningful: when the model's predicted winner probability was above 80%, it reached 91.30% accuracy.

![ROC Curve](04_assets/readme/roc_curve.png)

![Confusion Matrix](04_assets/readme/confusion_matrix_heatmap.png)

![Confidence Accuracy by Bin](04_assets/readme/confidence_accuracy_by_bin.png)

## Feature Importance

The most important feature groups were record/outcome metrics, total striking, significant striking, and takedown-related features.

![Feature Group Importance](04_assets/readme/feature_group_importance.png)

![Top 25 Feature Importance](04_assets/readme/feature_importance_top25.png)

Top individual features included:

- `B_career_win_rate`
- `career_win_rate_diff`
- `A_career_win_rate`
- `A_opp_total_str_att_career_sum`
- `B_sub_vuln_last_3`
- `B_momentum_index`
- `total_wins_diff`

## Tableau Dashboard

The Tableau dashboard was built from exported model outputs and is designed for non-technical exploration of the model results.

Dashboard views include:

- Model KPI cards
- Accuracy by confidence bin
- Prediction explorer by fight, date, correctness, and confidence
- Top 25 feature importance
- Feature group importance

Essential public CSV outputs:

```text
02_modelling/outputs/csv/model_summary.csv
02_modelling/outputs/csv/confidence_report.csv
02_modelling/outputs/csv/confusion_matrix.csv
02_modelling/outputs/csv/feature_group_summary.csv
02_modelling/outputs/csv/timeline_summary.csv
02_modelling/outputs/csv/data_dictionary.csv
```

## Dashboard Preview

The final Tableau dashboard summarizes model performance, prediction confidence, individual fight predictions, and feature importance.

![MMA Fight Prediction Model Dashboard](04_assets/readme/mma_model_overview.png)

Dashboard image:

```text
03_tableau/MMA Model Overview.png
```

The packaged Tableau workbook is kept private; the public portfolio version shares the dashboard image.

Interactive Tableau Public dashboard:

[MMA Fight Prediction Dashboard](https://public.tableau.com/views/MMA_Fight_Prediction_Dashboard/ModelOverview?:language=en-US&:sid=&:redirect=auth&:display_count=n&:origin=viz_share_link)

## Repository Structure

```text
mma-fight-prediction/
├── README.md
├── 01_source_pipeline/
│   ├── 01_scraper/
│   │   └── selenium_scraper/
│   │       └── scraper_workflow.py
│   └── 03_df_setup/
│       └── feature_engineering_walkthrough.ipynb
├── 02_modelling/
│   ├── notebooks/
│   │   └── model_results_walkthrough.ipynb
│   └── outputs/
│       ├── csv/
│       └── png/
├── 03_tableau/
│   └── MMA Model Overview.png
└── 04_assets/
    └── readme/
```

## Key Takeaways

- Raw fighter-fight records were transformed into a balanced one-row-per-matchup dataset, giving the model a fair A-vs-B prediction structure.
- The model uses both individual fighter histories and differential/matchup features, allowing it to compare fighters directly instead of evaluating each fighter in isolation.
- All fighter-performance features were built from information available before each fight, reducing data leakage risk.
- Chronological validation gives a more realistic view of future fight prediction performance than random train/test splitting.
- The model achieved 72.49% accuracy on fights from 2023 through 2026.
- High-confidence predictions were much more reliable, reaching 91.30% accuracy.
- Record/outcome history, striking performance, and grappling features were the strongest model drivers.
- The Tableau dashboard translates model outputs into an interactive format for reviewing confidence, prediction results, and feature drivers.


## Limitations

MMA is a high-variance sport by nature. Fight outcomes can change because of injuries, late replacements, judging variance, weight cuts, stylistic game plans, short-notice preparation, and single-moment events such as knockdowns or submissions.

The dataset is based on UFCStats, so it mainly reflects UFC and UFC-related fight records. Fighters may have important experience in other MMA organizations that is not fully captured, which can make newer UFC fighters harder to evaluate.

UFCStats reports fight-level totals, while MMA is scored round by round. Because of this, two fighters can have similar total fight statistics while the round-by-round scoring story is different. This limits how precisely the model can represent judging dynamics.

The model uses historical performance data, so fighters with limited recorded history are naturally harder to predict. The model is strongest when both fighters have enough recorded fight history. Newer UFC fighters or fighters with limited UFCStats data are harder to evaluate because their style and tendencies are less represented in the dataset.


## Future Work

- Add fighter Elo ratings to measure overall fighter quality and strength of schedule.

- Add round-by-round stats to better reflect how MMA fights are judged.

- Test feature reduction methods to reduce noise and keep only the most useful signals.

- Build an interactive app for predicting upcoming fights.

- Add prediction explanations to show which features pushed the model toward each fighter.

## Code Availability

This repository is a public portfolio version of the project. It includes cleaned workflow walkthroughs, model evaluation outputs, and dashboard assets.

The full raw data, production scraper, detailed feature formulas, and experimental notebooks are kept private to keep the repository focused and protect the original feature-engineering work.

## Tech Stack

- **Languages & Notebooks:** Python, Jupyter Notebook
- **Data Processing:** pandas, NumPy, OpenPyXL
- **Machine Learning:** scikit-learn, XGBoost
- **Web Scraping:** Selenium
- **Visualization:** Matplotlib, Seaborn, Tableau
