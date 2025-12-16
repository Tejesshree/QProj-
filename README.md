# QML_Simulator
Quantum-Aware Machine Learning Simulator tailored for enterprise users

To run the code:
1. Start the MongoDB
- net start MongoDB or Get-Service MongoDB -ErrorAction SilentlyContinue | Select-Object Status, Name
2. Run the backend
- cd dev/qml-backend
- python3 -m venv venv or python -m venv venv
- source venv/bin/activate or .\venv\Scripts\activate    
- pip install psutil pandas scipy scikit-learn qiskit seaborn python-multipart 
- pip install -r requirements.txt
- pip install email-validator
- uvicorn app.main:app --reload

3. Run the frontend
- cd dev/qml-frontend
- npm install
- npm run dev

Verify MongoDB is running
- mongosh
- use qml_simulator
- db.jobs.find().pretty()
- db.training_results.find().pretty()
