from auth.auth import login
from services.ml_service import run_ai_screening

# Doctor login
role = login("drsmith", "1234")
print("Logged in as:", role)

result = run_ai_screening(
    staff_role=role,
    doctor_id=3,
    patient_id=1,
    image_path="test_eye.jpg"   # use a real eye image
)

print(result)
