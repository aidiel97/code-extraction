# Code Feature Extraction
Extract statement level features from vulnerable and fixed source code (Go, Python, JavaScript, TypeScript, and PHP).
Each code is split into statements, labeled by comparing the vulnerable code with its fix, and saved as one row of 50 features for each statement.

# Requirements
- Python 3.11 or newer ([download](https://www.python.org/downloads/))
- Internet connection for the first run

All required libraries are listed in `setup/requirements.txt` and will be installed automatically.

# How to run?
Choose the one that matches your operating system. The same command is used for the first run and the next runs.

### Windows
Double click `start.bat`

### Linux
Open a terminal in this folder, then run:
```bash
bash start.sh
```
On Debian/Ubuntu, if the installation asks for `python3-venv`, run `sudo apt install python3-venv` first.

### macOS
Open Terminal in this folder, then run:
```bash
bash start.command
```
To start it with a double click, run `chmod +x start.command` once.

# What happens on the first run?
1. A virtual environment is created in the `.venv` folder, and all libraries are installed there
2. The `.env` file is created, it already contains six public datasets
3. The application menu is opened

The next runs directly open the menu. The application always runs inside `.venv`, so you do not need to activate it.

# Dataset
Write the datasets in `DATASET_SOURCES` in the `.env` file, one for each line:

```
DATASET_SOURCES="
https://huggingface.co/datasets/hitoshura25/cvefixes
https://www.kaggle.com/datasets/hasaber8/cve-fix-pairs
D:/datasets/my_dataset
"
```

- **Online**: the link of a public dataset in Hugging Face or Kaggle. It is downloaded to the `datasets` folder at the first extraction, the next extraction uses the downloaded files.
- **Offline**: the location of a folder. All `.csv` and `.parquet` files in this folder, including its subfolders, are read as one dataset.

These formats are supported:

| Dataset | Columns |
|---|---|
| Vulnerable and fixed code | `vulnerable_code` and `fixed_code`, or `func_before` and `func_after` |
| Commit diff | `diff_with_context` together with `vulnerable_code` and `fixed_code`, each changed file becomes one pair |
| Single code with a label | `code` or `code_snippet`, optional `safety` |
| Advisory | `link` to a GitHub commit or advisory, the code is taken from GitHub |

Other columns such as `cve_id`, `language`, `file`, `method`, `repo`, and `commit_hash` are optional. Similar column names are also recognized, see `helpers/common/columns.py`.

The default datasets need about 1.7 GB for the download. Check the license of each dataset before you publish the result.

# Menu
1. Extract features from one dataset
2. Extract features from all datasets

# Result
Each dataset produces one file in each folder below, with the name of the dataset. A new extraction replaces the last result of the same dataset.

| Location | Content |
|---|---|
| `collections/extraction/` | **The main result**: features and label of each statement, the input of a model |
| `collections/info/` | Text, line numbers, and the reason of the label. Do not use it as the input of a model, some columns reveal the label |
| `collections/codes/` | The complete codes with their CVE, commit, and repository |
| `collections/extraction_summary.csv` | Total of statements, labels, and skipped data of each run |

Before training:
- Remove rows with `has_fix` = `False`, because their label is only an estimation
- Consider removing rows with `parse_status` = `failed`, their code is incomplete or not valid
- The datasets overlap. When you combine them, remove the duplicates (see `cve_id`, `commit_hash`, and `code` in the `codes` folder)
- Split the data by `pair_id`, so a code and its fix are not in both training and test data
- Remove `statement_id`, `pair_id`, `has_fix`, and `parse_status`

# Label
| Dataset | Label 1 (vulnerable) |
|---|---|
| Vulnerable and fixed code | Statements of the vulnerable code that are changed or deleted by the fix, and statements that use a variable of the code inserted by the fix |
| Only vulnerable code | Statements with a dangerous call, or all statements when there is none |
| Only fixed code, or no change | None |

The column `label_source` explains why a statement has label 1: `changed`, `dependent`, `nearest`, `sink`, or `unpaired`.

# Configuration
These settings can be changed in the `.env` file:

| Setting | Description |
|---|---|
| `DATASET_SOURCES` | Link or folder of each dataset, one for each line |
| `DOWNLOAD_DIR` | Location of the downloaded datasets |
| `OUT_DIR` | Result directory |
| `MAX_ROWS` | Maximum rows read from each dataset, `0` to read all rows |
| `TOTAL_PROCESS` | Total of processes that run at the same time, `0` to use half of the processors |
| `MIN_VULNERABILITY_SCORE` | Skip rows with a lower `vulnerability_score` (only CleanVul has this column) |
| `CLEAN_DATASETS` | Names of the datasets without test files and repeated codes in the result, separated by a comma |
| `FETCH_GITHUB` | `true` to get the commit diff from GitHub for advisories |
| `GITHUB_TOKEN` | Optional, gives a higher GitHub request limit |

# Project structure
```
start.bat, start.sh, start.command   launcher for Windows, Linux, and macOS
main.py                              list of application menus
setup/                               installation scripts and required libraries
interfaces/                          command line menu
pkg/                                 main features
  source/                            download or find the files of each dataset
  preProcessing/                     convert every dataset to the same columns, filter the code
  language/                          statement types and dangerous calls of each language
  statement/                         statement tree and label
  feature/                           feature extraction and result file, starts from domain.py
helpers/                             configuration and utilities
```
