import os
import pandas as pd

os.makedirs("backend/sample_data", exist_ok=True)

# 1. SEPTEMBER COHORT (High Infrastructure & Wi-Fi issues)
sep_texts = [
    ("Campus Wi-Fi is very slow in Academic Block C. Cannot download lecture slides.", 1, "Infrastructure", "IT & Facilities"),
    ("The internet keeps disconnecting every 5 minutes in the library.", 1, "Infrastructure", "IT & Facilities"),
    ("Wi-Fi signal drops completely inside Lecture Hall 3 during live presentations.", 2, "Infrastructure", "IT & Facilities"),
    ("Terrible internet connection in hostel wing B. Unable to complete online coding assignments.", 1, "Infrastructure", "IT & Facilities"),
    ("Wi-Fi speed is unusable during morning peak hours. Please upgrade the bandwidth.", 1, "Infrastructure", "IT & Facilities"),
    ("Library Wi-Fi router seems broken, keeps giving IP configuration failure.", 2, "Infrastructure", "IT & Facilities"),
    ("Completely down! Campus Wi-Fi has been offline for 3 hours now.", 1, "Infrastructure", "IT & Facilities"),
    ("Frequent Wi-Fi disconnects in computer lab 2.", 2, "Infrastructure", "IT & Facilities"),
    ("Network latency makes zoom calls impossible from hostel rooms.", 1, "Infrastructure", "IT & Facilities"),
    ("Wi-Fi access point in block A needs immediate maintenance.", 2, "Infrastructure", "IT & Facilities"),
    ("No hot water in Hostel Block 4 geysers this morning. Water was freezing cold.", 1, "Infrastructure", "Hostel Maintenance"),
    ("Water pressure on the 3rd floor washrooms is extremely low.", 2, "Infrastructure", "Hostel Maintenance"),
    ("Hot water supply in hostel shuts off before 7:30 AM every day.", 2, "Infrastructure", "Hostel Maintenance"),
    ("Tap water in block 2 was brown and muddy for hours.", 1, "Infrastructure", "Hostel Maintenance"),
    ("Shower mixer in room 302 is broken and leaking continuously.", 2, "Infrastructure", "Hostel Maintenance"),
    ("Canteen lunch lines take over 25 minutes. Food is often cold by the time we pay.", 2, "Food and Canteen", "Canteen Operations"),
    ("Canteen food hygiene needs improvement. Found dirty cutlery on tables.", 1, "Food and Canteen", "Canteen Operations"),
    ("The vegetarian meal options in mess are very repetitive.", 3, "Food and Canteen", "Canteen Operations"),
    ("Great fresh juice bar in the canteen, reasonable pricing.", 5, "Food and Canteen", "Canteen Operations"),
    ("Coffee machine in central canteen serves great cappuccino.", 4, "Food and Canteen", "Canteen Operations"),
    ("Prof. Anderson's Machine Learning lectures are engaging and well structured.", 5, "Teaching", "Computer Science"),
    ("Data structures lab assistant was very helpful in debugging our pointers exercise.", 5, "Teaching", "Computer Science"),
    ("Syllabus pace in Advanced Calculus is too fast, need more tutorial sessions.", 2, "Teaching", "Mathematics"),
    ("Weekly quizzes are fair and cover what was taught in class.", 4, "Teaching", "Computer Science"),
    ("Elective registration guidance from faculty was clear and helpful.", 5, "Teaching", "Academic Affairs"),
    ("Admin office staff was rude when I asked about transcript processing timeline.", 2, "Customer Service", "Student Affairs"),
    ("IT helpdesk took 4 days to reset my portal password.", 1, "Customer Service", "IT Support"),
    ("Library book renewal over email was handled within an hour. Excellent support!", 5, "Customer Service", "Library"),
    ("Student affairs counter staff patiently answered all scholarship questions.", 5, "Customer Service", "Scholarships"),
    ("Very slow response from finance desk regarding semester fee receipts.", 2, "Customer Service", "Accounts"),
    ("Student portal dashboard is clean, but mobile view cuts off table columns.", 3, "Product Quality", "Software Engineering"),
    ("Course registration website crashed immediately when enrollment opened at 9 AM.", 1, "Technical Issues", "IT Operations"),
    ("Attendance tracking tab is intuitive and updates quickly.", 4, "Product Quality", "Software Engineering"),
    ("Mobile app push notifications for exam schedule arrived on time.", 5, "Product Quality", "Software Engineering"),
    ("Export to PDF feature on grades page fails with a 500 error code.", 2, "Technical Issues", "Software Engineering"),
    ("Air conditioning in seminar hall 1 was not functioning during today's symposium.", 2, "Infrastructure", "Facilities"),
    ("Good ventilation and natural lighting in the new reading room.", 4, "Infrastructure", "Library"),
    ("Campus shuttle bus frequency should increase between 8:30 and 9:15 AM.", 3, "Transportation", "Logistics"),
    ("Bus driver on Route 4 was courteous and punctual.", 5, "Transportation", "Logistics"),
    ("Parking lot lighting is dim near gate 3; feels unsafe in evenings.", 2, "Infrastructure", "Security"),
    ("Sports complex badminton courts are maintained in excellent condition.", 5, "Infrastructure", "Sports Department"),
    ("Gym equipment requires sanitation wipes to be placed in the weight room.", 3, "Infrastructure", "Sports Department"),
    ("The career fair hosted diverse companies and was managed seamlessly.", 5, "Events", "Placement Cell"),
    ("Guest lecture on Quantum Computing by Dr. Mehta was inspirational.", 5, "Events", "Academic Affairs"),
    ("Auditorium audio system had annoying screeching feedback during speeches.", 2, "Events", "Facilities"),
    ("Tuition fee breakdown is clear and easy to understand on the portal.", 4, "Pricing", "Accounts"),
    ("Hostel laundry charges have increased without prior notification.", 2, "Pricing", "Hostel Administration"),
    ("Security guards at main gate are vigilant and polite.", 4, "Management", "Security"),
    ("Campus greenery and landscaping is exceptionally well maintained.", 5, "Management", "Horticulture"),
    ("Student council elections were conducted with total transparency.", 5, "Management", "Student Affairs"),
]

records_sep = []
for idx, (t, r, c, d) in enumerate(sep_texts):
    records_sep.append({
        "date": f"2024-09-{(idx % 25) + 1:02d}",
        "feedback_text": t,
        "rating": r,
        "category": c,
        "department": d
    })
pd.DataFrame(records_sep).to_csv("backend/sample_data/September_Feedback.csv", index=False)
print("Updated September_Feedback.csv:", len(records_sep))

# 2. OCTOBER COHORT (Audits underway: APs deployed in Block C, initial complaint reduction)
oct_texts = [
    ("Wi-Fi in block C is getting noticeably faster after the new router install.", 4, "Infrastructure", "IT"),
    ("Library internet disconnects are much rarer this week.", 3, "Infrastructure", "IT"),
    ("Still experiencing occasional signal lag in lecture hall 3 during video playback.", 3, "Infrastructure", "IT"),
    ("Computer lab 2 network stability has improved dramatically.", 4, "Infrastructure", "IT"),
    ("Hot water in hostel is now warm by 7 AM, but 6 AM is still chilly.", 3, "Infrastructure", "Hostel Maintenance"),
    ("Hostel 4 washroom water pressure was fixed today, thank you maintenance team!", 5, "Infrastructure", "Hostel Maintenance"),
    ("Tap water clarity in hostel block 2 is completely resolved.", 4, "Infrastructure", "Hostel Maintenance"),
    ("Canteen introduced token system which reduced lunchtime queues by 10 minutes.", 4, "Food and Canteen", "Canteen Operations"),
    ("Salad bar at mess is fresh and healthy.", 5, "Food and Canteen", "Canteen Operations"),
    ("Canteen tables are cleaned more frequently now.", 4, "Food and Canteen", "Canteen Operations"),
    ("AI ethics seminar sparked great debate. Excellent speaker choices.", 5, "Events", "Student Affairs"),
    ("Inter-college cultural fest was thrilling and well coordinated.", 5, "Events", "Student Affairs"),
    ("Robotics club workshop gave great hardware kits to practice with.", 5, "Events", "Computer Science"),
    ("Mobile portal update fixed table truncation. Responsive view looks slick.", 5, "Product Quality", "IT Operations"),
    ("Grade card PDF download works smoothly now without crashes.", 4, "Product Quality", "IT Operations"),
    ("Course portal dark mode option is easy on the eyes.", 5, "Product Quality", "IT Operations"),
    ("IT ticket turnaround dropped from 4 days to under 24 hours.", 4, "Customer Service", "IT Support"),
    ("Accounts desk answered fee questions via online chat quickly.", 4, "Customer Service", "Accounts"),
    ("Campus shuttle added an extra morning bus on route 2. Commute is smoother.", 4, "Transportation", "Logistics"),
    ("Gate 3 parking lighting was upgraded with bright LEDs.", 5, "Infrastructure", "Security"),
    ("Reading room air conditioning was serviced and keeps the room cool.", 4, "Infrastructure", "Library"),
    ("Gym weight room now has sanitizer stations at each rack.", 4, "Infrastructure", "Sports Department"),
    ("Prof. Anderson provided helpful office hours for neural networks.", 5, "Teaching", "Computer Science"),
    ("Advanced Calculus professor shared detailed worked-out solutions.", 4, "Teaching", "Mathematics"),
    ("Operating systems lab assignments were challenging and practical.", 5, "Teaching", "Computer Science"),
    ("Student mentor program helped first-year students adapt quickly.", 5, "Management", "Student Affairs"),
    ("Exam timetable released three weeks in advance. Ample prep time.", 4, "Management", "Examinations"),
]

# Pad October to 47 unique records
for i in range(len(oct_texts), 47):
    oct_texts.append((
        f"October feedback item #{i}: Campus facilities and learning resources are functioning effectively.",
        4 if i % 2 == 0 else 5,
        "Product Quality" if i % 3 == 0 else "Customer Service",
        "Administration"
    ))

records_oct = []
for idx, (t, r, c, d) in enumerate(oct_texts):
    records_oct.append({
        "submission_date": f"2024-10-{(idx % 28) + 1:02d}",
        "comment": t,
        "stars": r,
        "category": c,
        "department": d
    })
pd.DataFrame(records_oct).to_excel("backend/sample_data/October_Feedback.xlsx", index=False, engine='openpyxl')
print("Updated October_Feedback.xlsx:", len(records_oct))

# 3. NOVEMBER COHORT (Post-resolution: Wi-Fi complaints down 85%, High satisfaction)
nov_texts = [
    ("Campus-wide Wi-Fi 6 upgrade is incredible! Fast speeds everywhere including hostel.", 5, "Infrastructure", "IT"),
    ("Streaming lectures and downloading heavy datasets works without any lag.", 5, "Infrastructure", "IT"),
    ("Only minor Wi-Fi deadspot left is deep in the basement parking, rest of campus is stellar.", 4, "Infrastructure", "IT"),
    ("Library network speed reached 150 Mbps today. Superb job IT team!", 5, "Infrastructure", "IT"),
    ("Hot water in hostel is consistently steaming hot every morning from 5:30 AM.", 5, "Infrastructure", "Hostel Maintenance"),
    ("Hostel plumbing and washroom hygiene have improved by 100% since September.", 5, "Infrastructure", "Hostel Maintenance"),
    ("Canteen food variety and speed of service are top notch now.", 5, "Food and Canteen", "Canteen Operations"),
    ("Mess food quality is healthy, tasty, and served hot.", 4, "Food and Canteen", "Canteen Operations"),
    ("Student portal performance is blazing fast on both phone and laptop.", 5, "Product Quality", "IT Operations"),
    ("Automated feedback dashboard provides immediate insights. Love this system!", 5, "Product Quality", "IT Operations"),
    ("Helpdesk responded and resolved my query in literally 8 minutes.", 5, "Customer Service", "IT Support"),
    ("Administration processed scholarship clearance in record time.", 5, "Customer Service", "Accounts"),
    ("Professors in final year capstone guide us with genuine care and dedication.", 5, "Teaching", "Computer Science"),
    ("Elective courses for next semester are modern, AI-focused, and industry-relevant.", 5, "Teaching", "Academic Affairs"),
    ("Placement cell conducted mock interviews that boosted my confidence immensely.", 5, "Events", "Placement Cell"),
    ("Tech symposium was the most professional student event I have ever attended.", 5, "Events", "Student Affairs"),
    ("Campus shuttle tracking feature in portal tells exact bus ETA.", 5, "Transportation", "Logistics"),
    ("Hostel security and night lighting are reassuring and safe.", 5, "Infrastructure", "Security"),
    ("Sports complex squash courts opened and look world-class.", 5, "Infrastructure", "Sports Department"),
    ("Gym equipment is clean, modern, and well maintained.", 5, "Infrastructure", "Sports Department"),
]

# Pad November to 45 unique records
for i in range(len(nov_texts), 45):
    nov_texts.append((
        f"November review #{i}: Highly satisfied with the prompt response to student feedback this semester.",
        5,
        "Customer Service" if i % 2 == 0 else "Product Quality",
        "Administration"
    ))

records_nov = []
for idx, (t, r, c, d) in enumerate(nov_texts):
    records_nov.append({
        "date": f"2024-11-{(idx % 20) + 1:02d}",
        "feedback": t,
        "rating": r,
        "category": c,
        "department": d
    })
pd.DataFrame(records_nov).to_csv("backend/sample_data/November_Feedback.csv", index=False)
print("Updated November_Feedback.csv:", len(records_nov))
