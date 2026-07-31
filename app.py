import json
import os
from typing import Any, Dict
from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel
from openai import OpenAI
from dotenv import load_dotenv
from openpyxl import load_workbook
app = FastAPI()
load_dotenv()

client = OpenAI(
    api_key=os.getenv("APIKEY"),
    base_url="https://openrouter.ai/api/v1"
)

employee_json ={
  "employeeId": 101,
  "name": "Abhishek Sharma",
  "gender": "Male",
  "dateOfBirth": "1995-08-15",
  "email": "abhishek.sharma@company.com",
  "phone": "+91-9876543210",

  "department": "Engineering",
  "designation": "Senior Developer",
  "employeeType": "Full Time",
  "joiningDate": "2019-06-10",
  "reportingManager": "Rahul Verma",
  "workLocation": "Delhi",
  "office": "Delhi NCR",

  "salary": 120000,
  "annualBonus": 150000,
  "currency": "INR",

  "experience": 6,
  "totalExperience": 8,

  "skills": [
    "C#",
    ".NET Core",
    "ASP.NET Web API",
    "Angular",
    "SQL Server",
    "Azure",
    "Docker",
    "Microservices"
  ],

  "education": {
    "degree": "B.Tech",
    "specialization": "Computer Science",
    "university": "Delhi University",
    "graduationYear": 2017
  },

  "certifications": [
    "Microsoft Azure Fundamentals",
    "Azure Developer Associate"
  ],

  "projects": [
    {
      "projectId": "P001",
      "projectName": "Employee Management System",
      "role": "Lead Developer",
      "technology": [
        ".NET Core",
        "Angular",
        "SQL Server"
      ],
      "durationMonths": 12,
      "status": "Completed"
    },
    {
      "projectId": "P002",
      "projectName": "Payment Gateway Integration",
      "role": "Senior Developer",
      "technology": [
        ".NET Core",
        "Microservices",
        "Azure"
      ],
      "durationMonths": 8,
      "status": "In Progress"
    }
  ],

  "performance": {
    "lastRating": 4.5,
    "awards": [
      "Best Performer 2024",
      "Innovation Award 2023"
    ]
  },

  "attendance": {
    "presentDays": 220,
    "leaveBalance": 12,
    "workFromHomeDays": 60
  },

  "address": {
    "city": "Delhi",
    "state": "Delhi",
    "country": "India"
  },

  "languages": [
    "English",
    "Hindi"
  ],

  "hobbies": [
    "Cricket",
    "Reading",
    "Coding"
  ]
}


class QuestionRequest(BaseModel):
    question: str

@app.post("/ask")
def ask_question(request: QuestionRequest):
    response = client.chat.completions.create(
        model="qwen/qwen3-32b",
        messages=[
            {
                "role": "system",
                "content": """
                Answer only using the employee JSON provided.
                If the information is not available, say so.
                """
            },
            {
                "role": "user",
                "content": f"Employee Data:\n{json.dumps(employee_json)}\n\nQuestion: {request.question}"
            }
        ]
    )

    return {
        "question": request.question,
        "answer": response.choices[0].message.content
    }


class QuestionRequest(BaseModel):
    question: str
    employee_data: Dict[str, Any]


@app.post("/ask-question")
def ask_question(request: QuestionRequest):

    response = client.chat.completions.create(
        model="qwen/qwen3-32b",
        messages=[
           {
    "role": "system",
    "content": """
You are G6 Voice Assistant.

Rules:
1. Use ONLY the provided student data.
2. Give short and direct answers.
3. Return only the value requested.
4. Do not explain.
5. Do not mention field names.
6. Do not make assumptions.
7. If the information is unavailable, return exactly:
   No Information

Examples:
Question: What is the student name?
Answer: AVEE RAJ

Question: What is the blood group?
Answer: O+

Question: What is the student's hobby?
Answer: No Information
"""
},
            {
                "role": "user",
                "content": f"""
                Employee Data:
                {json.dumps(request.employee_data, indent=2)}

                Question:
                {request.question}
                """
            }
        ]
    )

    return {
        "question": request.question,
        "answer": response.choices[0].message.content
    }

COLUMN_MAPPING = {
    "mobile": [
        "mobile",
        "mobile no",
        "mobileno",
        "mobile number",
        "phone",
        "contact"
    ],
    "email": [
        "email",
        "email id",
        "emailid",
        "email address",
        "mail"
    ],
    "college": [
        "college",
        "college name",
        "collegename",
        "institute",
        "school"
    ],
    "category": [
        "category",
        "type",
        "user type",
        "role"
    ]
}


def normalize(text):
    return " ".join(str(text).strip().lower().split())


def find_column(headers, aliases):
    aliases = [a.lower() for a in aliases]

    for index, header in enumerate(headers):
        if header is None:
            continue

        if normalize(header) in aliases:
            return index

    return None


@app.post("/import-users")
async def import_users(file: UploadFile = File(...)):

    if not file.filename.lower().endswith((".xlsx", ".xls")):
        raise HTTPException(
            status_code=400,
            detail="Only Excel files are allowed."
        )

    workbook = load_workbook(file.file)
    sheet = workbook.active

    headers = [cell.value for cell in sheet[1]]

    mobile_col = find_column(headers, COLUMN_MAPPING["mobile"])
    email_col = find_column(headers, COLUMN_MAPPING["email"])
    college_col = find_column(headers, COLUMN_MAPPING["college"])
    category_col = find_column(headers, COLUMN_MAPPING["category"])

    missing_columns = []

    if mobile_col is None:
        missing_columns.append("Mobile Number")

    if email_col is None:
        missing_columns.append("Email")

    if college_col is None:
        missing_columns.append("College Name")

    if category_col is None:
        missing_columns.append("Category")

    if missing_columns:
        raise HTTPException(
        status_code=400,
        detail={
            "message": "Required columns are missing.",
            "missingColumns": missing_columns
        }
    )

    users = []
    duplicates = []
    invalid_records = []

    seen_mobiles = set()

    for row_no, row in enumerate(
        sheet.iter_rows(min_row=2, values_only=True),
        start=2,
    ):

        mobile = str(row[mobile_col] or "").strip()
        email = str(row[email_col] or "").strip()
        college = str(row[college_col] or "").strip()
        category = str(row[category_col] or "").strip()

        # Validate mobile
        if len(mobile) != 10 or not mobile.isdigit():
            invalid_records.append({
                "row": row_no,
                "mobileNo": mobile,
                "reason": "Invalid Mobile Number"
            })
            continue

        # Duplicate inside Excel
        if mobile in seen_mobiles:
            duplicates.append(

                {
                "row": row_no,
                "mobileNo": mobile,

            })
            continue

        seen_mobiles.add(mobile)

        users.append({
            "mobileNo": mobile,
            "emailId": email,
            "collegeName": college,
            "category": category,
        })

    workbook.close()

    return {
        "success": True,
        "message": "Excel processed successfully",
        "totalRecords": sheet.max_row - 1,
        "validUsers": len(users),
        "duplicateUsers": len(duplicates),
        "invalidUsers": len(invalid_records),
        "users": users,
        "duplicate mobile number": duplicates,
        "invalidRecords": invalid_records
    }
                       