# Data dictionary: `data/extracted/`

All four files are UTF-8 CSV with one header row. They are **secondary data**: every value was read from a published source, never generated. Missing values are empty cells.

Shared columns:

| Column | Meaning |
|---|---|
| `bib_key` | Key of the source in `paper/refs.bib` (and `docs/Zhansaya_Zhanerke.bib`) |
| `rq` | `RQ1` paid work, `RQ2` human-made asset sales, `RQ3` control/autonomy proxies, `CONTEXT` not used for an RQ |
| `location_in_source` | Table, figure, section or page where the value appears |
| `verification_status` | `fulltext_cross_checked` (read from the full text and confirmed a second way: a second read, a percentage printed in the paper's text, or an independent report) · `fulltext_single_read` (one extraction pass) · `abstract_or_secondary` (abstract, author summary or press report only) · `not_retrieved` |
| `caveat` | Free-text warning: internal inconsistencies, comparability limits, what to re-check |

## `library.csv`: the 14 sources (paper Table I)

| Column | Meaning |
|---|---|
| `short_name` | Name used in tables and figures |
| `review_status` | Peer-reviewed journal/proceedings, extended abstract, working paper or professional-body survey |
| `design`, `data_or_population`, `period`, `outcomes` | Short description of each study; `n/r` = not reported in the material read |
| `tier` | **A** comparison-group design on image-related work, sales or artist occupations · **B** primary survey/interview data from artists or creative workers · **C** comparison-group design on an adjacent outcome or population · **D** no empirical data on labor outcomes |
| `access` | What was read: full text, abstract/excerpts, author summaries, press reports |
| `origin` | `initial library` (11 records assembled in the earlier course stage) or `gap search` (3 records added by targeted web search) |

## `effect_estimates.csv`: 51 reported estimates (Table III, Fig. 1, Table V)

| Column | Meaning |
|---|---|
| `effect_id` | Unique ID, prefix = source (`HUI`, `DEM`, `GL`, `ZL`, `MAK`, `TEU`) |
| `source_version` | Which version of the paper was read |
| `outcome_domain` | `paid_work`, `paid_work_demand`, `paid_work_occupational`, `asset_sales`, `asset_supply`, `asset_quality`, `productivity`, `artwork_value`, `concentration`, `novelty` |
| `outcome`, `population_or_market`, `data_source`, `design`, `exposure_event`, `comparison_group`, `window` | The evidence unit of Eq. (1) in the paper |
| `estimate` | Coefficient or figure as printed |
| `estimate_unit` | `log points`, `IHS coefficient`, `percent (...)`, `level change ...`, `direction only`, etc. Only `log points` and `IHS` rows are re-expressed by Eq. (2) |
| `se` | Standard error as printed (empty if not reported) |
| `direction` | `negative`, `positive`, `no_clear_effect`, `null_or_positive`, `mixed` |
| `significance_reported` | Significance level as stated by the authors |
| `reported_pct` | The percentage the authors themselves print, if any ("Printed" column of Table III) |
| `pre_mean`, `pre_mean_note` | Baseline mean where reported, with what it actually is |
| `n_observations` | Sample size as printed |

## `survey_items.csv`: 76 survey rows (Fig. 2)

| Column | Meaning |
|---|---|
| `item_id` | Item ID; a Likert item has several rows (one per response category) |
| `construct` | e.g. `lost_work_prevalence`, `income`, `income_opportunities`, `job_security`, `disruption`, `bargaining_power` |
| `item_paraphrase` | Short paraphrase of the question |
| `population`, `n_total` | Who was surveyed and how many responded in total |
| `n_item`, `value_count` | Item-level denominator and count, almost always not reported |
| `response_category`, `value_pct`, `scale` | The response and its share in percent |

Fig. 2 uses every RQ1 item with construct in {`lost_work_prevalence`, `income`, `income_change`, `income_opportunities`, `job_security`, `disruption`} except subgroup splits (`AOI-08/09`), the prior-year edition (`AOI-02`) and the conditional loss-size item (`AOI-04`), plus the RQ3 proxies `JIA-15`, `JIA-16`, `AOI-06`, `LOV-Q1` (agree + strongly agree). `SOA-01` has no interval because the illustrator denominator is unknown.

## `qualitative_themes.csv`: 20 themes (Table IV)

| Column | Meaning |
|---|---|
| `theme_id`, `theme`, `description` | Theme as named and described by the authors |
| `support` | The authors' own wording on how many participants (e.g. "all 20", "most (no count)") |
| `method`, `sample` | How the theme was derived and from whom |

## Derived outputs (`reports/paper/`, written by `src/paper_results.py`)

| File | Paper element |
|---|---|
| `table2_verification.csv` | Table II (rows by verification status) |
| `table1_library.csv` | Table I (library with row counts) |
| `table3_effects.csv` | Table III (Δ by Eq. 2, CI by Eq. 3, authors' printed value) |
| `pooling_rows.csv` | The exact k = 5 rows and fixed-effect weights used in Table V |
| `table5_pooling.csv` | Table V |
| `study_directions.csv` | Study-level effect directions (Sec. III-C) |
| `survey_items_wilson.csv` | Fig. 2 values with Wilson intervals (Eq. 4) |
| `paper_numbers.json` | Every other number quoted in the text |
