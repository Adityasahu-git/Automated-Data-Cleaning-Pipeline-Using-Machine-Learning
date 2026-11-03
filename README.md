# Automated Data Cleaning Pipeline Using Machine Learning

## Project Title
Automated Data Cleaning Pipeline Using Machine Learning

## Project Description
Automated Data Cleaning Pipeline Using Machine Learning is a web-based application that identifies and repairs common data quality issues such as missing values, duplicate rows, inconsistent text formats, and outlier anomalies. The project combines data profiling, validation, and preprocessing steps into a single automated workflow that improves the reliability of raw datasets before they are used in analytics or machine learning systems.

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
- Pandas
- NumPy
- scikit-learn

## Project Structure
```text
ai_project/
├── app.py
├── requirements.txt
├── sample_data.csv
├── README.md
├── .gitignore
├── static/
│   └── css/
│       └── style.css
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

## How the Pipeline Works
1. Upload a CSV file or use the built-in demo dataset.
2. The application profiles the raw dataset.
3. Duplicate rows are removed.
4. Missing values are repaired using statistical imputation.
5. Unrealistic numeric outliers are filtered.
6. Text and category values are normalized.
7. The cleaned dataset is shown with summary metrics and a preview table.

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

## Local Deployment
This project is configured as a Flask web application, so it can be deployed locally using the built-in development server or hosted on a platform such as Render, Railway, or PythonAnywhere.

## Notes
- This project uses a front-end dashboard built with HTML and CSS.
- The Python backend handles data processing and cleaning logic.
- The app is designed to be easy to extend with additional ML-based cleaning modules, anomaly detection models, and reporting features.

## Summary
This project demonstrates a practical automated data cleaning workflow for modern data science and AI applications. It reduces the time spent on manual data cleanup while improving the reliability of the input data used for reporting, analytics, and machine learning tasks.
