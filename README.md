# Automated Data Cleaning Pipeline Using Machine Learning

## Project Title
Automated Data Cleaning Pipeline Using Machine Learning

## Project Description
Automated Data Cleaning Pipeline Using Machine Learning is a web application that applies statistical preprocessing to missing values, exact duplicates, selected text fields, and numeric outliers. Despite the project title, the current repository does not train or infer with a machine-learning model.

This project includes:
- automatic detection of missing values
- duplicate record removal
- outlier filtering using statistical rules
- normalization of text and categorical values
- quality scoring and data preview reporting
- a simple user interface for uploading CSV files

The main goal is to reduce manual effort, improve dataset quality, and create cleaner input for downstream analysis and model training.

## Tech Stack
- Python
- Flask
- HTML5
- CSS3
- JavaScript / Plotly.js
- Pandas
- NumPy

## Project Structure
```text
ai_project/
├── app.py
├── requirements.txt
├── sample_data.csv
├── README.md
├── .gitignore
├── static/
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── dashboard.js
├── visualization.py
├── test_visualization.py
└── templates/
    └── index.html
```

## Features Implemented
- CSV upload interface
- data profiling summary
- duplicate row removal
- missing value imputation
- outlier filtering
- text and category cleanup
- cleaned dataset preview
- quality score reporting
- responsive HTML/CSS dashboard design
- request-scoped original-versus-cleaned analytics dashboard
- interactive Plotly comparisons for missing values, duplicates, numerical distributions, box plots, correlations, scatter plots, categories, and dataset structure

## How the Pipeline Works
1. Upload a CSV file or use the built-in demo dataset.
2. The application keeps an independent copy of the uploaded dataset and profiles the raw data.
3. Duplicate rows are removed.
4. Numeric missing values are filled with the column median; text/category values use the mode. Entirely empty columns are retained.
5. Rows outside the numeric IQR bounds are filtered as potential outliers; the statistical rule does not establish that a value is erroneous.
6. Text and category values are normalized.
7. The cleaned dataset and charts are generated from that upload only. A scatter plot is sampled at up to 2,000 rows; full-data statistics remain unsampled.

The quality score is the average of cell completeness and non-duplicate row rate (an empty result scores 0). It is a transparent data-quality heuristic, not model accuracy. The cleaner uses statistical rules; it does not train or infer with a machine-learning model.

Charts are rendered with Plotly.js from a CDN, so the browser needs internet access to load the chart library. No additional Python chart dependency is required.

## Setup Instructions
### 1. Create the Python environment
```bash
python -m venv .venv
```

### 2. Activate the environment
#### Windows PowerShell
```powershell
.\.venv\Scripts\Activate.ps1
```

#### Windows Command Prompt
```cmd
.venv\Scripts\activate.bat
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the project
```bash
python app.py
```

The app will start locally at:
```text
http://127.0.0.1:5000
```

Run the focused backend and upload tests with:
```bash
python -m unittest
```

## Local Deployment
This project is configured as a Flask web application, so it can be deployed locally using the built-in development server or hosted on a platform such as Render, Railway, or PythonAnywhere.

## Notes
- The frontend uses HTML, CSS, JavaScript, and Plotly.js; Python/Pandas handle data processing and chart statistics.
- Original and cleaned DataFrames are kept in request memory, not stored in cookie sessions or persisted between uploads.
- The quality score is a heuristic based on completeness and duplicate rows; it is not an ML metric.

## Summary
This project demonstrates a practical automated data cleaning workflow for modern data science and AI applications. It reduces the time spent on manual data cleanup while improving the reliability of the input data used for reporting, analytics, and machine learning tasks.
