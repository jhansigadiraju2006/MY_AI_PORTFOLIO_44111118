# 07-12-2026 MINI PROJECT

**PROJECT TITLE:**

Insurance Claim Completeness Checker

**PROBLEM STATEMENT:**

Insurance companies receive a large number of claims with different supporting documents, making manual verification time-consuming and prone to errors. Missing documents and inconsistencies in claim details can delay the verification process. The Insurance Claim Completeness Checker aims to automate document verification for Motor, Health, and Home insurance claims using Python-based rule logic and Generative AI. The system identifies missing mandatory documents, generates incident summaries, prepares document request messages, and highlights possible inconsistencies, helping human reviewers perform claim verification more efficiently.

**WORKING FLOW:**

1. **Upload Claim Data:** The user uploads an insurance claim CSV file containing claim details and supporting document information.
2. **Data Validation:** The system checks whether the uploaded file contains the required columns and valid data.
3. **Claim Selection:** The user selects a claim to verify from the dashboard.
4. **Document Verification:** Python-based rules compare the submitted documents with the mandatory documents required for Motor, Health, or Home insurance.
5. **Missing Document Detection:** The system identifies missing documents and displays the claim's completeness status.
6. **AI-Powered Analysis:** The Groq API generates incident summaries, prepares messages requesting missing documents, and helps identify possible inconsistencies in claim details.
7. **Dashboard and Analytics:** Streamlit displays claim status, missing documents, and statistical insights using Pandas.
8. **Export Results:** Users can download the verified claim details and analysis reports as CSV files.

**PROMPT:**

Develop a professional web application called Insurance Claim Completeness Checker using Python, Streamlit, Pandas, Groq API, and dotenv. The application should verify Motor, Health, and Home insurance claims by allowing users to upload CSV files containing claim details and supporting documents. It should validate uploaded data, identify missing mandatory documents using Python-based rule logic, and display each claim's completeness status. Integrate the Groq API to generate incident summaries, prepare messages requesting missing documents, and answer questions about possible date and description inconsistencies. Create a modern dashboard displaying total claims, complete and incomplete claims, policy-wise statistics, charts, and verification results. Use Pandas for data analysis and provide CSV export functionality for reports. Include proper error handling, secure API key management through a `.env` file, and privacy protection for claim information. Use a `claims.csv` dataset containing at least 80 sample records with all required columns, and test the application with at least 10 different claim scenarios. The final application should be user-friendly, accurate, responsive, and suitable for an academic major project.

**STREAMLIT APPLICATION OUTPUT:**

![image.png](13ee2e4b-39b1-4a6a-8bcf-eeea17c294ac.png)

![image.png](9ae7dfe5-2d4f-4311-b626-422de71d9ddf.png)

![image.png](47a328bf-f361-442f-a573-083a8b92991d.png)

![image.png](b0748d3d-5ad2-4d7e-bb63-14d8a683a1ce.png)

**FUTURE ENHANCEMENT**

In the future, the Insurance Claim Completeness Checker can be enhanced with real-time integration with insurance company databases, automatic document upload and verification using OCR technology, and advanced AI models for detecting fraudulent claims. The system can also include user authentication, role-based access for customers and insurance officers, email and SMS notifications for missing documents, and multilingual support. Further enhancements may include cloud deployment, mobile application support, advanced analytics, and automated claim status tracking to make the system more efficient, secure, and scalable.

**FINAL CONCLUSION**

The Insurance Claim Completeness Checker provides an efficient solution for automating the initial verification of Motor, Health, and Home insurance claims. By combining Python-based document verification, AI-powered analysis using the Groq API, and interactive Streamlit dashboards, the system helps identify missing documents, highlight possible inconsistencies, and generate incident summaries and document request messages. It reduces manual verification effort, improves the organization of claim information, and supports faster review by insurance officers. Overall, the project demonstrates how Python and Generative AI can be used to make the insurance claim verification process more accurate, user-friendly, and efficient while keeping final claim approval under human supervision.