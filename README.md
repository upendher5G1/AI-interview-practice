InterviewPro AI – AI-Powered Interview Preparation Platform

InterviewPro AI is a web-based interview preparation platform designed to help job seekers practice interviews through multiple structured rounds. It provides a guided interview experience covering resume-based, technical, coding, HR, and managerial assessments.

🚀 Live Demo

"Visit InterviewPro AI" (https://ai-interview-practice-aljw.onrender.com)

✨ Features

- User registration and login.
- Resume upload and resume-based interview questions.
- Technical interview practice.
- Coding interview challenges.
- HR interview preparation.
- Managerial interview preparation.
- Round-based interview progression.
- Pass/fail evaluation.
- Unlimited interview attempts.
- Interview progress tracking.

🎯 Interview Rounds

Round| Description
1. Resume Round| Questions based on the uploaded resume
2. Technical Round| Programming and technical knowledge
3. Coding Round| Problem-solving and coding challenges
4. HR Round| Communication and behavioral questions
5. Manager Round| Decision-making and managerial questions

Interview Rules

- Resume submission is required.
- Users progress through rounds based on passing criteria.
- Users can attempt interviews again without a fixed attempt limit.

🛠️ Technology Stack

Layer| Technology
Frontend| React.js
Backend| Python, Django
API| Django REST Framework
Database| PostgreSQL
Authentication| Token-based authentication
Deployment| Render

🏗️ Application Workflow

User Registration / Login
          |
          v
     Resume Upload
          |
          v
      Resume Round
          |
          v
     Technical Round
          |
          v
       Coding Round
          |
          v
         HR Round
          |
          v
     Manager Round
          |
          v
    Interview Result

⚙️ Local Setup

1. Clone the repository

git clone YOUR_GITHUB_REPOSITORY_URL
cd YOUR_PROJECT_FOLDER

2. Backend Setup

cd backend
python -m venv venv

Activate the virtual environment.

Windows:

venv\Scripts\activate

Linux/macOS:

source venv/bin/activate

Install dependencies:

pip install -r requirements.txt

Configure the environment variables and database connection.

Run migrations:

python manage.py migrate

Start the backend:

python manage.py runserver

3. Frontend Setup

cd frontend
npm install
npm run dev

Configure the frontend API URL to connect to the backend.

🔐 Environment Variables

Configure the required environment variables based on your project configuration:

- Django secret key
- Database URL
- Debug mode
- Allowed hosts
- CORS allowed origins
- Frontend API URL

Never commit secret keys, passwords, or ".env" files to GitHub.

🧪 Testing

Run backend tests:

python manage.py test

Run frontend tests using the test command defined in "package.json".

🔮 Future Improvements

- AI-powered interview feedback.
- Speech-based interview practice.
- Real-time communication analysis.
- Personalized learning recommendations.
- Detailed performance analytics.
- Interview question difficulty levels.

👨‍💻 Author

Upendher Chary

- GitHub: "upendher5G1" (https://github.com/upendher5G1)
- LinkedIn: "Upendher" (https://www.linkedin.com/in/upendher)

---

⭐ If you find this project useful, consider giving the repository a star.
