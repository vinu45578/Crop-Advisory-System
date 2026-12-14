# 🌱 Smart Crop Advisory System (SmartCrop AI)

An AI-powered agricultural decision support platform that helps farmers make smarter farming decisions through machine learning, soil analysis, weather intelligence, and personalized crop recommendations.

## 📌 Overview

Smart Crop Advisory System is a web-based application designed to support small and marginal farmers by recommending suitable crops based on soil nutrients, weather conditions, and geographical information.

The system uses a **Random Forest Machine Learning model** to analyze agricultural parameters and predict suitable crops. It also incorporates OCR-based soil report extraction, weather API integration, multilingual assistance, and a daily farming task planner.

The goal is to make agricultural decision-making more accessible, efficient, and data-driven.

## 🎯 Problem Statement

Farmers often depend on traditional knowledge and assumptions when selecting crops and planning agricultural activities.

This can lead to:
- Unsuitable crop selection.
- Inefficient fertilizer and water usage.
- Increased agricultural production costs.
- Difficulty accessing timely weather information.
- Limited access to modern agricultural technologies.

Smart Crop Advisory System addresses these challenges through an integrated AI-powered advisory platform.

## ✨ Key Features

### 1. AI-Based Crop Recommendation
- Uses a Random Forest classification model.
- Analyzes soil and environmental parameters.
- Recommends suitable crops based on input conditions.
- Provides multiple crop recommendations.

### 2. Soil Report Analysis (OCR)
- Upload soil health report images.
- Uses EasyOCR to extract soil information.
- Extracts relevant NPK and pH values.
- Reduces manual data entry.

### 3. Weather Integration
- Integrates OpenWeatherMap API.
- Retrieves temperature, humidity, and rainfall information.
- Incorporates weather conditions into agricultural recommendations.

### 4. Hybrid AI Fact-Checker
- Validates machine learning predictions against predefined agricultural rules.
- Uses a Karnataka Crop Rules CSV dataset.
- Filters unsuitable crop recommendations.
- Improves regional relevance of recommendations.

### 5. Smart Farming Planner
- Provides daily and weekly farming tasks.
- Irrigation recommendations.
- Fertilizer application guidance.
- Pest management assistance.

### 6. Multilingual AI Assistant
- Supports multilingual interaction.
- Speech-to-Text (STT).
- Text-to-Speech (TTS).
- Uses Google Generative AI for chatbot intelligence.

### 7. Interactive Dashboard
- Responsive web interface.
- Soil and climate parameter inputs.
- Crop recommendation results.
- Farming and weather information.

## 🧠 Machine Learning Approach

**Algorithm:** Random Forest Classifier (Multi-label classification)

The model analyzes agricultural features to identify suitable crop recommendations.

### Input Features

| Feature | Description |
|---|---|
| Nitrogen (N) | Soil nitrogen level |
| Phosphorus (P) | Soil phosphorus level |
| Potassium (K) | Soil potassium level |
| pH | Soil acidity or alkalinity |
| Temperature | Environmental temperature |
| Humidity | Atmospheric humidity |
| Rainfall | Rainfall measurements |

### Model Workflow

1. Collect agricultural data.
2. Clean and preprocess the dataset.
3. Extract relevant features.
4. Train the Random Forest model.
5. Generate crop predictions and probabilities.
6. Validate predictions using Karnataka agricultural rules.
7. Display suitable recommendations.

### Model Performance

| Metric | Result |
|---|---:|
| Training and testing data | Approximately 5,000 synthetic samples |
| Exact Match Accuracy | 98% |
| Model | Random Forest Multi-label Classifier |

**Note:** The reported 98% result is exact-match accuracy on the project's synthetic dataset. It should not be interpreted as independently validated real-world farming accuracy.

## 🏗️ System Architecture

```text
             Farmer / User
                   |
                   v
          Next.js Frontend
                   |
                REST API
                   |
                   v
            FastAPI Backend
                   |
        +----------+----------+
        |          |          |
        v          v          v
      Crop       Planner    Chatbot
 Recommendation  & Weather  & Feedback
        |
        v
   Random Forest
   Multi-label Model
        |
        v
   Hybrid AI Fact-Checker
        |
        v
  Karnataka Crop Rules CSV
        |
        v
 Validated Recommendations
        |
        v
    User Dashboard
```

## 🛠️ Technology Stack

### Frontend
- React.js
- Next.js
- JavaScript
- HTML5
- CSS3
- Tailwind CSS
- Axios
- Recharts
- Framer Motion

### Backend
- Python
- FastAPI
- Uvicorn
- Requests
- Python-dotenv

### Machine Learning & Data Processing
- Scikit-learn
- Pandas
- NumPy
- Joblib

### AI & OCR
- EasyOCR
- Pillow (PIL)
- Google Generative AI
- Deep Translator

### Database & External APIs
- SQLite
- OpenWeatherMap API
- Google Translate API
- Speech APIs

### Development Tools
- Visual Studio Code
- Git
- GitHub

## ⚙️ Installation and Setup

### Prerequisites

Install the following:

- Python 3.10 or compatible version for the project's dependencies.
- Node.js and npm.
- Git.
- Visual Studio Code.

### 1. Clone the Repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
```

```bash
cd <YOUR_PROJECT_FOLDER>
```

### 2. Backend Setup

Navigate to the backend directory:

```bash
cd backend
```

Create a virtual environment:

```bash
python -m venv venv
```

Activate the environment on Windows:

```bash
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Configure your environment variables in a `.env` file using the required API keys.

### 3. Start the Backend

```bash
uvicorn main:app --reload
```

The backend will generally be accessible at:

```text
http://127.0.0.1:8000
```

FastAPI documentation:

```text
http://127.0.0.1:8000/docs
```

### 4. Frontend Setup

Open another terminal and navigate to the frontend directory:

```bash
cd frontend
```

Install dependencies:

```bash
npm install
```

Start the development server:

```bash
npm run dev
```

The frontend will generally be accessible at:

```text
http://localhost:3000
```

**Note:** Update the directory names, entry-point filenames, environment variables, and commands according to the actual repository structure.

## 📂 Project Modules

| Module | Responsibility |
|---|---|
| Input Module | Collect soil, land, and location information |
| Data Processing | Clean and prepare agricultural data |
| Crop Prediction | Predict suitable crops using Random Forest |
| Fact-Checker | Validate predictions against Karnataka crop rules |
| Weather Module | Retrieve weather information |
| OCR Module | Extract soil information from images |
| Farming Planner | Generate agricultural task schedules |
| AI Chatbot | Provide conversational assistance |

## 🚀 Future Enhancements

- IoT-based real-time soil monitoring.
- Satellite imagery and remote sensing.
- Agricultural market price prediction.
- Deep learning-based crop disease detection.
- Advanced NLP-based agricultural chatbot.
- Dedicated Android and iOS applications.
- Cloud deployment and scalability.

## 🌍 Expected Impact

- Better crop selection decisions.
- Improved accessibility to agricultural information.
- Reduced manual soil report data entry.
- Better farming activity planning.
- Support for multilingual farmer interaction.
- Promotion of sustainable agricultural practices.

## 👨‍💻 Author

**H C Vinod Kumar**

B.Tech – Computer Science and Engineering (Data Analytics)  
Alliance University, Bangalore

**Project:** Smart Crop Advisory System (SmartCrop AI)

