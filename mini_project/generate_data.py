"""Builds the sample dataset for AI-52 (Insurance Claim Completeness Checker).

Source: synthetic data supplied with the T.I.M.E. AI-52 assignment (07-12-2026 "JSON formatting" sheet).
It deliberately contains messy / edge-case rows (mixed-case document names, different separators,
names / policy numbers / phone numbers inside descriptions, filed-before-incident dates,
null values, an unknown policy type and a duplicate claim_id) so the app can be tested properly.
NO real personal data is used - every name, policy number and phone number is fictional.

Run:  python generate_data.py
Output: data/claims.json (strict JSON) and data/claims.csv (same rows)
"""
import json
import os

import pandas as pd

# (claim_id, policy_type, claim_amount, incident_date, filed_date, documents, description)
ROWS = [
("CLM-1001","Motor",147000,"2026-05-22","2026-05-24","Damage Photos; claim form; policy copy; RC BOOK; Driving License; FIR; Repair Estimate","A two-wheeler skidded on a wet road on 22 May 2026 and the front fork and headlight were broken."),
("CLM-1002","Health",591000,"2026-07-17","2026-07-20","Policy Copy; Claim Form; doctor prescription; id proof; Discharge Summary; Hospital Bills","Planned knee arthroscopy done on 17 July 2026; hospitalised for 2 days and advised physiotherapy."),
("CLM-1003","Home",256500,"2026-03-09","2026-04-03","Damage Photos;Repair Estimate;FIR;Ownership Proof;Claim Form;Policy Copy","Heavy rain on 09/03/2026 flooded the ground floor and damaged furniture and electronics. My name is Deepa Raj and my policy number is POL-2023-880478."),
("CLM-1004","Motor",197000,"2026-10-02","2026-11-01","Driving License; RC Book; FIR; damage photos; Claim Form; Policy Copy; Repair Estimate","While parked outside the office on 02/10/2026, another vehicle scraped the left door and mirror."),
("CLM-1005","Health",211500,"2026-03-24","2026-03-27","Hospital Bills; Claim Form; Discharge Summary; ID Proof; policy copy; Doctor Prescription","Fractured wrist after a fall at home on 24/03/2026; surgery and a one-day stay were needed. My name is Ravi Iyer and my policy number is POL-2022-892713."),
("CLM-1006","Home",614500,"2026-04-29","2026-05-26","Policy Copy; Repair Estimate; Damage Photos; FIR; CLAIM FORM; ownership proof","Burglary reported a few days ago; the back window was broken and a television was taken. My name is Vikram Menon and my policy number is POL-2025-817339."),
("CLM-1007","Motor",125000,"2026-08-24","2026-08-31","DRIVING LICENSE; FIR; Policy Copy; damage photos; RC Book; Repair Estimate; Claim Form","A two-wheeler skidded on a wet road a few days ago and the front fork and headlight were broken. Contact Mr. Menon on 9825666637."),
("CLM-1008","Health",28500,"2026-06-03","2026-06-20","DOCTOR PRESCRIPTION; Hospital Bills; Policy Copy; Claim Form; DISCHARGE SUMMARY; ID Proof","I was admitted to hospital a few days ago with severe abdominal pain and had an appendectomy. My name is Kavya Krishnan and my policy number is POL-2023-378498."),
("CLM-1009","Home",734000,"2026-07-31","2026-08-15","Repair Estimate; Policy Copy; FIR; Claim Form; Damage Photos; Ownership Proof","A water pipe burst in the bathroom on 31/07/2026, damaging the ceiling and wall below."),
("CLM-1010","Motor",149500,"2026-03-26","2026-04-16","Driving License; Policy Copy; REPAIR ESTIMATE; Claim Form; RC Book; damage photos; FIR","A tree branch fell on the car during heavy rain on 26 March 2026; the windshield cracked and the roof dented. My name is Harish Iyer and my policy number is POL-2024-307443."),
("CLM-1011","Health",351000,"2026-04-06","2026-04-26","Discharge Summary;Hospital Bills;Doctor Prescription;ID Proof;Claim Form;POLICY COPY","I was admitted to hospital on 06/04/2026 with severe abdominal pain and had an appendectomy. Vehicle registration TN78AB1599."),
("CLM-1012","Home",366500,"2026-02-28","2026-03-20","FIR; Policy Copy; Damage Photos; Claim Form; Ownership Proof; repair estimate","A water pipe burst in the bathroom on 28/02/2026, damaging the ceiling and wall below. Vehicle registration TN49AB3009."),
("CLM-1013","Motor",69000,"2026-01-10","2026-01-12","Driving License; Policy Copy; Repair Estimate; Claim Form; Damage Photos; RC Book; fir","A tree branch fell on the car during heavy rain on 10/01/2026; the windshield cracked and the roof dented. My name is Kavya Krishnan and my policy number is POL-2025-977043."),
("CLM-1014","Health",343000,"2026-07-23","2026-08-09","Hospital Bills;ID Proof;Doctor Prescription;Policy Copy;discharge summary;Claim Form","Fractured wrist after a fall at home on 23 July 2026; surgery and a one-day stay were needed."),
("CLM-1015","Home",138000,"2026-02-01","2026-02-18","FIR; Damage Photos; Policy Copy; Repair Estimate; Ownership Proof; Claim Form","Heavy rain on 01 February 2026 flooded the ground floor and damaged furniture and electronics."),
("CLM-1016","Motor",156500,"2026-04-01","2026-04-12","Policy Copy; Driving License; Repair Estimate; CLAIM FORM; RC Book; Damage Photos; FIR","A two-wheeler skidded on a wet road a few days ago and the front fork and headlight were broken."),
("CLM-1017","Health",95500,"2026-09-30","2026-10-10","Doctor Prescription; Hospital Bills; Discharge Summary; Claim Form; ID Proof; Policy Copy","Fractured wrist after a fall at home on 30/09/2026; surgery and a one-day stay were needed."),
("CLM-1018","Home",404500,"2026-06-06","2026-06-20","fir; Claim Form; Ownership Proof; Policy Copy; Damage Photos; Repair Estimate","Heavy rain on 06/06/2026 flooded the ground floor and damaged furniture and electronics."),
("CLM-1019","Motor",128500,"2026-04-20","2026-05-08","Claim Form; RC Book; Damage Photos; FIR; Repair Estimate; Policy Copy; Driving License","My car was hit from behind at a signal on on 20/04/2026. The rear bumper and boot are damaged."),
("CLM-1020","Health",294500,"2026-07-17","2026-07-27","Policy Copy; Discharge Summary; Doctor Prescription; ID Proof; Hospital Bills; Claim Form","I was admitted to hospital on 17/07/2026 with severe abdominal pain and had an appendectomy."),
("CLM-1021","Home",675500,"2026-03-11","2026-04-10","Claim Form; ownership proof; fir; Damage Photos; Repair Estimate; policy copy","A short circuit caused a small fire in the kitchen a few days ago; cabinets and wiring were damaged. Contact Mr. Sharma on 9867993684."),
("CLM-1022","Motor",9000,"2026-03-10","2026-04-08","Driving License; Damage Photos; repair estimate; RC Book; Policy Copy; Claim Form; FIR","A tree branch fell on the car during heavy rain on 10/03/2026; the windshield cracked and the roof dented. Contact Mr. Menon on 9882740963."),
("CLM-1023","Health",531000,"2026-08-23","2026-08-31","ID Proof;Policy Copy;Hospital Bills;Doctor Prescription;Discharge Summary;Claim Form","Fractured wrist after a fall at home on 23/08/2026; surgery and a one-day stay were needed. Vehicle registration TN98AB9457."),
("CLM-1024","Home",53500,"2026-07-03","2026-07-19","Damage Photos; Claim Form; Ownership Proof; FIR; Repair Estimate; Policy Copy","Heavy rain a few days ago flooded the ground floor and damaged furniture and electronics. Contact Mr. Raj on 9879625066."),
("CLM-1025","Motor",47500,"2026-04-24","2026-05-18","Policy Copy;Damage Photos;Repair Estimate;Claim Form;FIR;Driving License;RC Book","A tree branch fell on the car during heavy rain a few days ago; the windshield cracked and the roof dented. My name is Kavya Reddy and my policy number is POL-2024-967533."),
("CLM-1026","Health",178500,"2026-07-04","2026-07-14","Doctor Prescription; Discharge Summary; Hospital Bills; ID Proof; Claim Form; POLICY COPY","I was admitted to hospital on 04 July 2026 with severe abdominal pain and had an appendectomy."),
("CLM-1027","Home",169000,"2026-05-06","2026-05-29","Claim Form; Ownership Proof; Damage Photos; Policy Copy; FIR; Repair Estimate","Burglary reported on 06/05/2026; the back window was broken and a television was taken. Contact Mr. Raj on 9823549367."),
("CLM-1028","Motor",129500,"2026-09-05","2026-10-03","Repair Estimate; RC Book; FIR; Claim Form; Policy Copy; Driving License; Damage Photos","While parked outside the office on 05/09/2026, another vehicle scraped the left door and mirror. My name is Meena Reddy and my policy number is POL-2023-347348."),
("CLM-1029","Motor",40000,"2026-08-31","2026-09-20","Damage Photos; FIR; CLAIM FORM; RC Book; Repair Estimate","While parked outside the office a few days ago, another vehicle scraped the left door and mirror."),
("CLM-1030","Health",186500,"2026-06-30","2026-07-19","POLICY COPY;claim form;Discharge Summary;DOCTOR PRESCRIPTION","Admitted a few days ago for dengue fever; treated for 4 days in the general ward and discharged. My name is Manoj Krishnan and my policy number is POL-2025-257116."),
("CLM-1031","Home",792500,"2026-02-23","2026-02-25","Claim Form;Ownership Proof;FIR","Burglary reported on 23/02/2026; the back window was broken and a television was taken."),
("CLM-1032","Motor",17000,"2026-01-13","2026-01-15","Claim Form;RC BOOK;Policy Copy;Damage Photos;FIR;Driving License","My car was hit from behind at a signal on on 13 January 2026. The rear bumper and boot are damaged."),
("CLM-1033","Health",253000,"2026-02-09","2026-02-22","Policy Copy;discharge summary;Doctor Prescription","Admitted on 09/02/2026 for dengue fever; treated for 4 days in the general ward and discharged."),
("CLM-1034","Home",660500,"2026-01-19","2026-02-18","Repair Estimate; FIR; Claim Form; Ownership Proof","A short circuit caused a small fire in the kitchen a few days ago; cabinets and wiring were damaged."),
("CLM-1035","Motor",106500,"2026-03-26","2026-04-23","FIR; Driving License; claim form; repair estimate; RC Book","While parked outside the office a few days ago, another vehicle scraped the left door and mirror. My name is Meena Menon and my policy number is POL-2024-113584."),
("CLM-1036","Health",187500,"2026-03-07","2026-03-16","ID Proof; Policy Copy; doctor prescription; Claim Form; discharge summary","Fractured wrist after a fall at home a few days ago; surgery and a one-day stay were needed."),
("CLM-1037","Home",254000,"2026-01-24","2026-02-22","CLAIM FORM; Policy Copy; REPAIR ESTIMATE","Heavy rain on 24 January 2026 flooded the ground floor and damaged furniture and electronics. Vehicle registration TN44AB3439."),
("CLM-1038","Motor",34000,"2026-07-14","2026-08-04","Driving License; Damage Photos; Policy Copy; Repair Estimate; RC Book; FIR","While parked outside the office on 14/07/2026, another vehicle scraped the left door and mirror. Contact Mr. Nair on 9837129488."),
("CLM-1039","Health",577000,"2026-09-04","2026-09-06","Claim Form; Doctor Prescription; Hospital Bills","Planned knee arthroscopy done a few days ago; hospitalised for 2 days and advised physiotherapy. Vehicle registration TN44AB5733."),
("CLM-1040","Home",643500,"2026-07-30","2026-08-15","FIR;Repair Estimate;damage photos;Ownership Proof;Policy Copy","A water pipe burst in the bathroom on 30/07/2026, damaging the ceiling and wall below. My name is Ravi Iyer and my policy number is POL-2023-405945."),
("CLM-1041","Motor",66500,"2026-07-19","2026-07-23","Claim Form; FIR; RC BOOK; Policy Copy; Damage Photos; Driving License","While parked outside the office on 19/07/2026, another vehicle scraped the left door and mirror. Contact Mr. Iyer on 9837080380."),
("CLM-1042","Health",156000,"2026-08-31","2026-09-22","CLAIM FORM;ID PROOF;Doctor Prescription;Policy Copy","Fractured wrist after a fall at home on 31 August 2026; surgery and a one-day stay were needed. Vehicle registration TN48AB7684."),
("CLM-1043","Home",742500,"2026-07-03","2026-07-31","FIR;Ownership Proof;Policy Copy;Repair Estimate;CLAIM FORM","Heavy rain on 03/07/2026 flooded the ground floor and damaged furniture and electronics. Contact Mr. Raj on 9881037143."),
("CLM-1044","Motor",242500,"2026-09-14","2026-10-07","RC Book;Claim Form;REPAIR ESTIMATE;Damage Photos","A two-wheeler skidded on a wet road on 14/09/2026 and the front fork and headlight were broken. My name is Arun Krishnan and my policy number is POL-2024-554614."),
("CLM-1045","Health",256500,"2026-07-05","2026-08-02","POLICY COPY; Doctor Prescription; Claim Form","Planned knee arthroscopy done a few days ago; hospitalised for 2 days and advised physiotherapy."),
("CLM-1046","Home",347000,"2026-02-06","2026-02-18","FIR; Ownership Proof; damage photos; Policy Copy","A short circuit caused a small fire in the kitchen a few days ago; cabinets and wiring were damaged. My name is Arun Menon and my policy number is POL-2025-642234."),
("CLM-1047","Motor",12000,"2026-08-19","2026-09-16","RC Book; Policy Copy; damage photos; FIR; Claim Form","While parked outside the office on 19/08/2026, another vehicle scraped the left door and mirror."),
("CLM-1048","Health",410000,"2026-03-25","2026-04-24","ID Proof;DOCTOR PRESCRIPTION;Claim Form;Policy Copy","Fractured wrist after a fall at home a few days ago; surgery and a one-day stay were needed."),
("CLM-1049","Home",212500,"2026-04-22","2026-04-26","Policy Copy;FIR;Repair Estimate;damage photos;claim form","Burglary reported on 22/04/2026; the back window was broken and a television was taken. Contact Mr. Nair on 9813297728."),
("CLM-1050","Motor",91500,"2026-08-23","2026-09-02","Policy Copy; Driving License; Repair Estimate; rc book; DAMAGE PHOTOS","A tree branch fell on the car during heavy rain on 23 August 2026; the windshield cracked and the roof dented. My name is Divya Menon and my policy number is POL-2023-183990."),
("CLM-1051","Health",235500,"2026-04-27","2026-05-06","discharge summary; Doctor Prescription; Hospital Bills; Policy Copy; CLAIM FORM","Fractured wrist after a fall at home on 27/04/2026; surgery and a one-day stay were needed."),
("CLM-1052","Home",111500,"2026-06-04","2026-06-25","OWNERSHIP PROOF; POLICY COPY; CLAIM FORM; Damage Photos; FIR","A short circuit caused a small fire in the kitchen on 04 June 2026; cabinets and wiring were damaged."),
("CLM-1053","Motor",210000,"2026-04-21","2026-04-26","Repair Estimate; Claim Form; FIR; policy copy; Damage Photos; RC Book","A tree branch fell on the car during heavy rain a few days ago; the windshield cracked and the roof dented."),
("CLM-1054","Health",405500,"2026-06-18","2026-06-27","ID Proof;Policy Copy;Discharge Summary;Hospital Bills","I was admitted to hospital a few days ago with severe abdominal pain and had an appendectomy."),
("CLM-1055","Home",687500,"2026-02-13","2026-02-19","REPAIR ESTIMATE; FIR; Damage Photos","A water pipe burst in the bathroom a few days ago, damaging the ceiling and wall below. Contact Mr. Das on 9877037968."),
("CLM-1056","Motor",100000,"2026-05-25","2026-06-23","Policy Copy; FIR; Repair Estimate; Damage Photos; RC Book","A tree branch fell on the car during heavy rain on 25/05/2026; the windshield cracked and the roof dented."),
("CLM-1057","Health",535000,"2026-08-15","2026-09-04","Hospital Bills; CLAIM FORM; Doctor Prescription; Policy Copy","Admitted a few days ago for dengue fever; treated for 4 days in the general ward and discharged. Vehicle registration TN26AB9862."),
("CLM-1058","Home",770000,"2026-06-16","2026-07-11","FIR; Repair Estimate; Policy Copy; Damage Photos","A short circuit caused a small fire in the kitchen on 16 June 2026; cabinets and wiring were damaged. Vehicle registration TN19AB9237."),
("CLM-1059","Motor",64000,"2026-09-30","2026-10-05","Policy Copy;fir;rc book;REPAIR ESTIMATE;Claim Form;DRIVING LICENSE","A two-wheeler skidded on a wet road a few days ago and the front fork and headlight were broken."),
("CLM-1060","Health",178500,"2026-09-24","2026-10-08","ID Proof; Hospital Bills; discharge summary","Admitted on 24/09/2026 for dengue fever; treated for 4 days in the general ward and discharged. My name is Sneha Menon and my policy number is POL-2023-319495."),
("CLM-1061","Home",506500,"2026-06-16","2026-06-25","policy copy;Claim Form;Repair Estimate","Burglary reported on 16/06/2026; the back window was broken and a television was taken. Contact Mr. Sharma on 9810275318."),
("CLM-1062","Motor",198000,"2026-05-30","2026-06-07","Damage Photos;Driving License;Claim Form;RC BOOK;POLICY COPY;FIR","My car was hit from behind at a signal on on 30 May 2026. The rear bumper and boot are damaged. My name is Deepa Pillai and my policy number is POL-2023-480740."),
("CLM-1063","Health",360000,"2026-06-03","2026-07-03","Claim Form; Doctor Prescription; Discharge Summary","Fractured wrist after a fall at home on 03 June 2026; surgery and a one-day stay were needed."),
("CLM-1064","Home",297000,"2026-06-08","2026-07-01","Policy Copy; Ownership Proof; FIR","A short circuit caused a small fire in the kitchen a few days ago; cabinets and wiring were damaged. My name is Vikram Das and my policy number is POL-2022-402648."),
("CLM-1065","Motor",58500,"2026-05-27","2026-06-10","Policy Copy; Damage Photos; Repair Estimate; FIR","A tree branch fell on the car during heavy rain on 27 May 2026; the windshield cracked and the roof dented. Contact Mr. Reddy on 9873659001."),
("CLM-1066","Health",23500,"2026-09-27","2026-10-10","Policy Copy;Hospital Bills;CLAIM FORM;Doctor Prescription;ID PROOF","Planned knee arthroscopy done on 27/09/2026; hospitalised for 2 days and advised physiotherapy."),
("CLM-1067","Home",242500,"2026-05-26","2026-06-10","FIR; Damage Photos; POLICY COPY","A short circuit caused a small fire in the kitchen on 26/05/2026; cabinets and wiring were damaged. Contact Mr. Raj on 9812302138."),
("CLM-1068","Motor",73000,"2026-01-28","2026-02-26","Policy Copy;RC Book;Driving License;Claim Form","A tree branch fell on the car during heavy rain on 28 January 2026; the windshield cracked and the roof dented."),
("CLM-1069","Health",427500,"2026-03-24","2026-04-08","HOSPITAL BILLS; DOCTOR PRESCRIPTION; Claim Form; ID Proof","Planned knee arthroscopy done on 24/03/2026; hospitalised for 2 days and advised physiotherapy."),
("CLM-1070","Home",549500,"2026-02-02","2026-02-04","Policy Copy; Repair Estimate; FIR; Ownership Proof","Burglary reported a few days ago; the back window was broken and a television was taken. Contact Mr. Kumar on 9852901005."),
("CLM-1071","Motor",143500,"2026-04-06","2026-04-19","Driving License; Claim Form; Policy Copy; Repair Estimate","My car was hit from behind at a signal on a few days ago. The rear bumper and boot are damaged. My name is Naveen Iyer and my policy number is POL-2025-646085."),
("CLM-1072","Health",212500,"2026-08-03","2026-08-18","Hospital Bills;Claim Form;Doctor Prescription;Discharge Summary;Policy Copy","Admitted on 03/08/2026 for dengue fever; treated for 4 days in the general ward and discharged. Vehicle registration TN14AB1406."),
("CLM-1073","Home",404500,"2026-03-24","2026-04-02","repair estimate; FIR; Damage Photos","A short circuit caused a small fire in the kitchen on 24 March 2026; cabinets and wiring were damaged."),
("CLM-1074","Motor",213500,"2026-07-29","2026-08-24","Driving License; Repair Estimate; Claim Form; FIR","A tree branch fell on the car during heavy rain on 29 July 2026; the windshield cracked and the roof dented. My name is Meena Krishnan and my policy number is POL-2023-810932."),
("CLM-1075","Health",357500,"2026-08-23","2026-09-20","policy copy; Claim Form; ID Proof; Doctor Prescription","Planned knee arthroscopy done a few days ago; hospitalised for 2 days and advised physiotherapy. My name is Karthik Reddy and my policy number is POL-2023-578444."),
("CLM-1076","Home",214000,"2026-09-19","2026-10-15","Ownership Proof; FIR; Claim Form","A short circuit caused a small fire in the kitchen on 19 September 2026; cabinets and wiring were damaged."),
("CLM-1077","Motor",123500,"2026-05-12","2026-05-06","RC Book; REPAIR ESTIMATE; Policy Copy; damage photos; claim form; FIR; Driving License","Car was damaged in a parking lot collision on the incident date given."),
("CLM-1078","Health",593000,"2026-01-29","2026-01-26","discharge summary;Doctor Prescription;Claim Form;Hospital Bills;ID Proof","Admitted for typhoid fever and treated for 3 days at a private hospital."),
("CLM-1079","Home",738000,"2026-08-08","2026-07-29","Claim Form; Ownership Proof; FIR; Repair Estimate; Policy Copy; Damage Photos","Water leakage from the upstairs flat damaged the living room ceiling."),
("CLM-1080","Motor",225000,"2026-02-03","2026-06-23","Claim Form;rc book;FIR;Driving License;repair estimate;Damage Photos","The accident happened yesterday and I am filing the claim immediately."),
("CLM-1081","Health",438500,"2026-09-04","2026-09-06","Discharge Summary; CLAIM FORM; Hospital Bills; Policy Copy; ID Proof; Doctor Prescription","I was hospitalised for 12 days last month after surgery."),
("CLM-1082","Home",634500,"2026-03-10","2026-07-08","OWNERSHIP PROOF; Claim Form; Damage Photos; policy copy","A fire broke out last night in the kitchen and the damage was assessed this morning."),
("CLM-1083","Motor",175500,"2026-03-01","2026-03-11","claim form ; POLICY ; RC ; driving licence; Police Report ; Repair Quotation; photos","A two-wheeler skidded on a wet road a few days ago and the front fork and headlight were broken. Vehicle registration TN29AB9444."),
("CLM-1084","Health",254000,"2026-06-14","2026-06-23",None,"Admitted a few days ago for dengue fever; treated for 4 days in the general ward and discharged. My name is Suresh Menon and my policy number is POL-2024-151531."),
("CLM-1085","Travel",20000,"2026-01-10","2026-01-13","Claim Form; Policy Copy","Baggage lost on a flight; airline issued a property irregularity report."),
("CLM-1086","Home",27500,"2026-08-02","2026-08-31","Ownership Proof;FIR;Claim Form;Repair Estimate;Policy Copy",None),
("CLM-1087","Motor",None,"2026-04-19","2026-05-01","DAMAGE PHOTOS; RC Book; FIR; CLAIM FORM; Driving License; Policy Copy; Repair Estimate","My car was hit from behind at a signal on a few days ago. The rear bumper and boot are damaged. Vehicle registration TN46AB6801."),
("CLM-1088","Health",0,"2026-08-31","2026-09-27","Policy Copy; Doctor Prescription; Hospital Bills; Claim Form","I was admitted to hospital on 31/08/2026 with severe abdominal pain and had an appendectomy."),
("CLM-1089","Motor",26500,"2026-02-14","2026-06-04","FIR;Damage Photos;RC Book;Driving License;POLICY COPY;Repair Estimate","My car was hit from behind at a signal on on 14/02/2026. The rear bumper and boot are damaged."),
("CLM-1090","Home",468000,"2026-03-20","2026-06-23","FIR;Claim Form;Policy Copy;Repair Estimate;Ownership Proof;Damage Photos","Burglary reported a few days ago; the back window was broken and a television was taken."),
("CLM-1001","Health",141500,"2026-01-28","2026-02-11","Hospital Bills; claim form; ID Proof; Policy Copy; Discharge Summary; Doctor Prescription","Admitted a few days ago for dengue fever; treated for 4 days in the general ward and discharged."),
]

COLUMNS = ["claim_id", "policy_type", "claim_amount", "incident_date", "filed_date", "documents", "description"]


def main() -> None:
    os.makedirs("data", exist_ok=True)
    records = [dict(zip(COLUMNS, row)) for row in ROWS]
    with open("data/claims.json", "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)
    _df = pd.DataFrame(records, columns=COLUMNS)
    _df["claim_amount"] = _df["claim_amount"].astype("Int64")
    _df.to_csv("data/claims.csv", index=False)
    print(f"Success! Created {len(records)} records in data/claims.json and data/claims.csv")


if __name__ == "__main__":
    main()
