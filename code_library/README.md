# Code library

[Main notebook](../capstone_white_paper.ipynb)

| Notebook | Purpose | Existing implementation |
| --- | --- | --- |
| [Data preparation](data_preparation.ipynb) | Source, quality audit, feature preparation | [`prepare_data.py`](prepare_data.py) |
| [Data exploration](data_exploration.ipynb) | EDA tables and figures | [`prepare_data.py`](prepare_data.py) |
| [Modeling](modeling.ipynb) | Validation, results, peak risk and supplemental audit | [`train_models.py`](train_models.py), [`audit_models.py`](audit_models.py) |

`notebook_utils.py` is a reusable Python module for shared notebook logic. The existing `code_library/` folder remains the canonical implementation so deployment and existing reproducibility instructions are not broken. The notebooks read existing results by default, with explicit optional execution commands.
