# Insurance Claim Completeness Checker (AI-52)

## 1. Project Overview

The **Insurance Claim Completeness Checker** is an AI-powered web application developed using Python and Streamlit to automate the verification of insurance claim documents.

The application checks whether submitted documents satisfy the mandatory requirements for Motor, Health, and Home insurance policies. It uses Python-based rule verification to identify missing documents and integrates Groq Generative AI to generate incident summaries, professional document request messages, and possible inconsistency observations.

The system provides an interactive dashboard, claim analytics, CSV uploads, and downloadable verification reports.

**Important:** This application only checks document completeness and highlights possible inconsistencies. It does not approve or reject insurance claims. All final decisions must be made by a human reviewer.

## 2. Problem Statement

Insurance companies receive numerous claims with different supporting documents. Manually checking every document against policy requirements is time-consuming and can lead to errors.

This project addresses the problem by providing an automated document verification system that identifies missing documents, highlights potential inconsistencies, and helps reviewers communicate with claimants efficiently.

## 3. Objectives

- Automate insurance document completeness verification.
- Support Motor, Health, and Home insurance policies.
- Identify missing mandatory documents using Python rules.
- Generate concise incident summaries using Generative AI.
- Create professional missing-document request messages.
- Identify possible date and description inconsistencies.
- Provide claim analytics and visual dashboards.
- Export verification results and reports as CSV files.
- Maintain human oversight in all insurance claim decisions.

## 4. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend development |
| Streamlit | Web application interface |
| Pandas | Dataset processing and analytics |
| Groq API | Generative AI integration |
| Python-dotenv | Secure API configuration |
| CSV | Dataset storage and processing |

## 5. Project Folder Structure

```text
Insurance-Claim-Completeness-Checker/
│
├── app.py
├── requirements.txt
├── README.md
├── .env.example
├── .gitignore
│
├── data/
│   └── claims.csv
│
├── prompts/
│   ├── incident_summary.txt
│   ├── missing_documents.txt
│   └── inconsistency_check.txt
│
└── test-log.md
```

## 6. Dataset Information

The project uses a synthetic insurance claims dataset named `claims.csv`.

The dataset contains 90 sample records covering three insurance policy types:

- Motor Insurance – 30 records
- Health Insurance – 30 records
- Home Insurance – 30 records

### Dataset Columns

| Column | Description |
|---|---|
| claim_id | Unique claim identification number |
| policy_type | Type of insurance policy |
| claim_amount | Amount claimed |
| incident_date | Date of incident |
| filed_date | Date the claim was filed |
| documents | Submitted documents separated by semicolons |
| description | Description of the incident |

The dataset includes complete claims, incomplete claims, and examples with date inconsistencies for testing.

## 7. Mandatory Document Verification

The application uses a Python-based rule engine to compare submitted documents against mandatory document requirements.

### Motor Insurance
1. Driving License
2. Vehicle Registration Certificate
3. Repair Estimate
4. FIR

### Health Insurance
1. Hospital Bill
2. Discharge Summary
3. Doctor Prescription
4. Medical Reports

### Home Insurance
1. Property Ownership Proof
2. Repair Estimate
3. Incident Photos
4. Fire Department Report

The system identifies:

- Complete claims
- Incomplete claims
- Exact missing documents
- Claims requiring human attention

**Note:** Missing-document identification is performed exclusively through Python rules. The Groq AI model does not determine document completeness.

## 8. Generative AI Features

The application integrates the Groq API to provide three AI-powered features.

### A. Incident Summary

Generates a concise two-line summary of the claimant's incident description.

### B. Missing Document Request

Generates a polite and professional message requesting the exact missing documents identified by the Python rule engine.

### C. Date and Description Inconsistency Detection

Examines the incident description, incident date, and filing date to identify possible inconsistencies.

The findings are presented as questions for human review rather than accusations.

### AI Model

**Model:** Llama 3.3 70B Versatile  
**Provider:** Groq API

### Prompt Management

All AI prompts are maintained separately inside the `prompts/` directory:

- `incident_summary.txt`
- `missing_documents.txt`
- `inconsistency_check.txt`

This makes prompt management and improvement easier.

## 9. Application Features

### Dashboard
- Total claims overview
- Complete and incomplete claim statistics
- Claims

## 10. Live Application
Insurance Claim Completeness Checker is deployed and accessiable online
https://myaiportfolio44111118-j4fnuso3tnfehmeqgvc5ac.streamlit.app/ 
